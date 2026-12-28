#!/usr/bin/env python3
"""Tests for skeleton/sessions/session-lock: stdlib and git only.

    python3 skeleton/sessions/tests/test_session_lock.py             the tests
    python3 skeleton/sessions/tests/test_session_lock.py --mutants   builds each planted defect into a copy and shows
                                                                    that a test catches it; exit 1 if one survives
    python3 skeleton/sessions/tests/test_session_lock.py --host URL  the races against YOUR git host, on the name `test`:
                                                                    pushes lock commits to that repo's main

A local bare repository plays the git host. It can't show how the real one handles two pushes that arrive together, its
sign-in or its speed, so run --host once, on a private repo of your own whose locks/README.md lists `test`.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from importlib.machinery import SourceFileLoader

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.environ.get("SESSION_LOCK_UNDER_TEST", os.path.join(os.path.dirname(HERE), "session-lock"))
STARTER = os.path.join(os.path.dirname(HERE), "locks-README.md.template")
HOST = ""                                        # --host: a real remote
WHO = {f"GIT_{a}_{b}": v for a in ("AUTHOR", "COMMITTER") for b, v in (("NAME", "lock test"), ("EMAIL", "test"))}
LISTED = "```lockable\nnas        # the storage\nserver\nrouter\ntest\n```\n\noperator: Alex\n"


def sh(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, env=dict(os.environ, **WHO), capture_output=True, text=True, check=True).stdout


class Lock(unittest.TestCase):
    def setUp(self):
        self.t = os.path.realpath(tempfile.mkdtemp(prefix="session-lock-test-"))
        self.addCleanup(shutil.rmtree, self.t, True)
        self.remote = os.path.join(self.t, "host.git")
        sh("git", "init", "--quiet", "--bare", "-b", "main", self.remote)
        self.repo = os.path.join(self.t, "repo")
        sh("git", "clone", "--quiet", self.remote, self.repo)
        sh("git", "symbolic-ref", "HEAD", "refs/heads/main", cwd=self.repo)
        self.land({"locks/README.md": LISTED, "docs/backup/PLAN.md": "x", "docs/network/PLAN.md": "x", "docs/media/PLAN.md": "x"}, "seed")

    # ── helpers ──
    def land(self, files, message):
        """Somebody else's commit on main."""
        sh("git", "pull", "--quiet", "origin", "main", cwd=self.repo) if message != "seed" else None
        for path, text in files.items():
            os.makedirs(os.path.dirname(os.path.join(self.repo, path)), exist_ok=True)
            with open(os.path.join(self.repo, path), "w") as fh:
                fh.write(text)
        sh("git", "add", "-A", cwd=self.repo)
        sh("git", "commit", "--quiet", "-m", message, cwd=self.repo)
        sh("git", "push", "--quiet", "origin", "main", cwd=self.repo)

    def program(self):
        """A program that runs, to stand for a session of its own."""
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"])
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        return p

    def start(self, *args, on="desk", cwd=None, session=None, **env):
        """session: (process, conversation ID); by default this test itself."""
        pid, sid = (session[0].pid, session[1]) if session else (os.getpid(), "abc")
        e = {**os.environ, **WHO, "SESSION_LOCK_CACHE": os.path.join(self.t, "cache-" + on, "repo.git"), "SESSION_LOCK_RUNS_ON": on,
             "CLAUDE_PID": str(pid), "CLAUDE_CODE_SESSION_ID": sid, "SESSION_LOCK_TIMEOUT": "60", **env}
        for k in ("SESSION_LOCK_REMOTE", "SESSION_REPO", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            if k not in env:
                e.pop(k, None)
        return subprocess.Popen([sys.executable, TOOL, *args], cwd=cwd or self.repo, env=e, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def run_tool(self, *args, **kw):
        p = self.start(*args, **kw)
        out = p.communicate(timeout=120)[0]
        return p.returncode, out

    def take(self, what, who, *more, **kw):
        return self.run_tool("take", what, "--holder", who, "--changing", "a change by " + who, *more, **kw)

    def files(self):
        names = sh("git", "--git-dir", self.remote, "ls-tree", "--name-only", "main", "locks/").split()
        return {n[6:-3]: sh("git", "--git-dir", self.remote, "show", "main:" + n) for n in names if n != "locks/README.md"}

    def field(self, lock, key):
        return re.search(rf"^{key}:\s*(.*)$", self.files()[lock], re.M).group(1)

    def subjects(self):
        return sh("git", "--git-dir", self.remote, "log", "--format=%s", "main").splitlines()

    def race(self, commands, one_by_one):
        """Each run reads main and builds its commit, then waits. They push together, or one after the other: the second
        then pushes a commit built on a main that has moved. Only that second way shows what a forced push would do."""
        gates = [tempfile.mkdtemp(dir=self.t) for _ in commands]
        runs = [self.start(*c, on=f"desk{i}", SESSION_LOCK_TEST_BARRIER=g) for i, (c, g) in enumerate(zip(commands, gates))]
        end = time.time() + 60
        while time.time() < end and not all(os.listdir(g) for g in gates) and all(p.poll() is None for p in runs):
            time.sleep(0.05)
        out = []
        if not one_by_one:
            for g in gates:
                open(os.path.join(g, "go"), "w").close()
        for p, g in zip(runs, gates):
            open(os.path.join(g, "go"), "w").close()
            text = p.communicate(timeout=120)[0]
            out.append((p.returncode, text))
        return out

    def refused(self, result, *words):
        rc, out = result
        self.assertEqual(rc, 1, out)
        for w in words:
            self.assertIn(w, out)

    def ok(self, result):
        self.assertEqual(result[0], 0, result[1])

    # ── the tests ──
    def test_take_and_release(self):
        self.ok(self.take("nas", "S1", "--expected-end", "18:00"))
        self.assertEqual(list(self.files()), ["nas--ALL"])
        for key, value in (("holder", "S1"), ("holder-project", "general"), ("runs-on", "desk"), ("session-id", "abc"),
                           ("changing", "a change by S1"), ("expected-end", "18:00"), ("permitted-by", "-")):
            self.assertEqual(self.field("nas--ALL", key), value)
        self.assertRegex(self.field("nas--ALL", "process"), rf"^{os.getpid()} started \S+.* UTC$")
        self.assertTrue(self.subjects()[0].startswith("lock: nas--ALL - S1 (desk): a change"))
        self.ok(self.take("nas", "S1"))
        self.assertEqual(len(self.subjects()), 2, "taking your own lock again changes nothing")
        self.refused(self.take("nas", "S2"), "already locked", "S1")
        self.refused(self.take("nas", "S1", on="laptop"), "already locked")
        self.ok(self.run_tool("release", "nas", "--holder", "S1"))
        self.assertEqual((self.files(), self.subjects()[0]), ({}, "unlock: nas--ALL - S1 (desk)"))
        self.refused(self.run_tool("release", "nas", "--holder", "S1"), "is not locked")

    def test_only_what_is_listed(self):
        self.refused(self.take("printer", "S1"), "not on the list", "nas, server")
        self.refused(self.take("nas", "S1", "--project", "nothing"), "no project folder docs/nothing/")
        self.assertEqual(self.files(), {})
        self.ok(self.take("nas", "S1", "--project", "backup"))
        self.assertEqual(list(self.files()), ["nas--backup"])
        self.assertEqual(self.run_tool("names")[1].split(), ["nas", "server", "router", "test"])

    def test_a_second_lock_needs_a_yes(self):
        for first, second in ((None, "backup"), ("backup", None), ("backup", "network")):
            with self.subTest(first=first, second=second):
                one = ["--project", first] if first else []
                two = ["--project", second] if second else []
                self.ok(self.take("nas", "S1", *one))
                self.refused(self.take("nas", "S2", *two), "needs a yes from S1 or from Alex")
                self.refused(self.take("nas", "S2", *two, "--permitted-by", "S3 10:00"), "needs a yes")
                self.refused(self.take("nas", "S2", *two, "--permitted-by", "S10, S1.2, x.S1 and Alexandra"), "needs a yes")
                self.ok(self.take("nas", "S2", *two, "--permitted-by", "S1 at 10:00"))
                self.assertEqual(self.field(f"nas--{second or 'ALL'}", "permitted-by"), "S1 at 10:00")
                self.refused(self.take("nas", "S3", "--project", "media", "--permitted-by", "S1 at 10:00"),
                             "needs a yes from S2 or from Alex")
                self.ok(self.run_tool("release", "nas", "--holder", "S2", *two))
                self.ok(self.take("nas", "S2", *two, "--permitted-by", "Alex 10:05"))
                self.ok(self.run_tool("release", "nas", "--holder", "S2", *two))
                self.ok(self.run_tool("release", "nas", "--holder", "S1", *one))

    def test_only_the_holder_releases(self):
        self.ok(self.take("nas", "S1"))
        self.refused(self.run_tool("release", "nas", "--holder", "S2"), "not yours")
        self.refused(self.run_tool("release", "nas", "--holder", "S1", on="laptop"), "not yours")
        self.assertEqual(list(self.files()), ["nas--ALL"])

    def test_two_takes_of_one_lock(self):
        for one_by_one in (False, True):
            with self.subTest(one_by_one=one_by_one):
                got = self.race([("take", "test", "--holder", s, "--changing", "a race") for s in ("S1", "S2")], one_by_one)
                self.assertEqual(sorted(rc for rc, _ in got), [0, 1], got)
                loser, winner = ("S1", "S2") if got[0][0] else ("S2", "S1")
                self.assertIn(f"held by {winner}", next(o for rc, o in got if rc), loser)
                self.assertEqual(self.field("test--ALL", "holder"), winner)
                self.ok(self.run_tool("release", "test", "--holder", winner, on=f"desk{int(winner[1]) - 1}"))

    def test_two_takeovers_of_one_lock(self):
        for one_by_one in (False, True):
            with self.subTest(one_by_one=one_by_one):
                self.ok(self.take("router", "gone", CLAUDE_PID=""))
                got = self.race([("takeover", "router", "--holder", s, "--from", "gone", "--reason", "not listed",
                                  "--changing", "finish it") for s in ("S1", "S2")], one_by_one)
                self.assertEqual(sorted(rc for rc, _ in got), [0, 1], got)
                winner = self.field("router--ALL", "holder")
                self.assertIn("no longer held by gone", next(o for rc, o in got if rc))
                self.ok(self.run_tool("release", "router", "--holder", winner, on=f"desk{int(winner[1]) - 1}"))

    def test_a_takeover_names_the_holder_and_says_why(self):
        args = ("--holder", "S2", "--reason", "not listed anywhere", "--changing", "finish the move")
        self.refused(self.run_tool("takeover", "nas", "--from", "S1", *args), "take it instead")
        old = self.program()
        self.ok(self.take("nas", "S1", "--project", "backup", session=(old, "one")))
        args = ("--project", "backup", *args)
        self.refused(self.run_tool("takeover", "nas", "--from", "S9", *args), "no longer held by S9")
        self.refused(self.run_tool("takeover", "nas", "--from", "S1", *args), "still runs on this computer")
        self.refused(self.run_tool("takeover", "nas", "--from", "S1", *args, "--permitted-by", "S2"), "still runs")
        old.kill()
        old.wait()
        sh("git", "pull", "--quiet", "origin", "main", cwd=self.repo)
        shutil.rmtree(os.path.join(self.repo, "docs", "backup"))
        self.land({"notes.txt": "the project is closed"}, "a project folder removed")
        self.ok(self.run_tool("takeover", "nas", "--from", "S1", *args, "--for", "network"))
        self.ok(self.run_tool("release", "nas", "--holder", "S2", "--project", "backup"))
        self.ok(self.take("nas", "S1", session=(self.program(), "two")))
        args = args[2:]
        self.ok(self.run_tool("takeover", "nas", "--from", "S1", *args, "--permitted-by", "alex 10:00"))
        self.assertEqual(self.field("nas--ALL", "holder"), "S2")
        self.assertRegex(self.field("nas--ALL", "took-over-from"), r"^S1 on desk \(taken .*a change by S1\): not listed anywhere \(yes from: alex 10:00\)$")

    def test_main_moving_for_another_reason_is_no_refusal(self):
        gate = tempfile.mkdtemp(dir=self.t)
        p = self.start("take", "nas", "--holder", "S1", "--changing", "x", SESSION_LOCK_TEST_BARRIER=gate)
        end = time.time() + 60
        while not os.listdir(gate) and time.time() < end:
            time.sleep(0.05)
        self.land({"notes.txt": "x"}, "unrelated")
        open(os.path.join(gate, "go"), "w").close()
        out = p.communicate(timeout=120)[0]
        self.assertEqual(p.returncode, 0, out)
        self.assertEqual([s.split(":")[0] for s in self.subjects()], ["lock", "unrelated", "seed"])

    def test_no_answer_is_never_no_lock(self):
        for args in (("list",), ("take", "nas", "--holder", "S1", "--changing", "x"), ("mine", "--holder", "S1")):
            rc, out = self.run_tool(*args, SESSION_LOCK_REMOTE=os.path.join(self.t, "nowhere.git"))
            self.assertEqual(rc, 3, out)
            self.assertIn("Don't count on a lock", out)
            self.assertNotIn("no locks", out)

    def test_a_host_that_hangs_is_given_up(self):
        slow = os.path.join(self.t, "bin")
        os.makedirs(slow)
        with open(os.path.join(slow, "git"), "w") as fh:
            fh.write(f'#!/bin/sh\ncase "$1" in fetch) exec sleep 30;; esac\nexec "{shutil.which("git")}" "$@"\n')
        os.chmod(os.path.join(slow, "git"), 0o755)
        begun = time.time()
        e = dict(os.environ, **WHO, HOME=self.t, SESSION_LOCK_TIMEOUT="2", PATH=slow + os.pathsep + os.environ["PATH"])
        r = subprocess.run([sys.executable, TOOL, "list"], cwd=self.repo, env=e, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("did not finish within 2 s", r.stderr)
        self.assertLess(time.time() - begun, 20)

    def test_several_are_all_or_none(self):
        self.ok(self.take("router", "S1"))
        rc, out = self.take("server,router,nas", "S2")
        self.assertEqual((rc, list(self.files())), (1, ["router--ALL"]), out)
        self.assertIn("nas is released again", out)
        self.assertEqual([s.split(" - ")[0] for s in reversed(self.subjects())][2:], ["lock: nas--ALL", "unlock: nas--ALL"],
                         "in alphabetical order, up to the one refused")
        self.ok(self.take("nas", "S2"))
        self.refused(self.take("nas,router,server", "S2"), "already locked")
        self.assertEqual(sorted(self.files()), ["nas--ALL", "router--ALL"], "what was yours before stays yours")
        self.ok(self.take("server,nas", "S2"))
        self.refused(self.run_tool("release", "nas,router,server,test", "--holder", "S2"), "router--ALL", "test--ALL is not locked")
        self.assertEqual(list(self.files()), ["router--ALL"], "each one that could be released is")

    def test_list_and_mine(self):
        self.assertIn("no locks", self.run_tool("list")[1])
        self.ok(self.take("nas", "S1"))
        self.ok(self.take("server", "S1", on="laptop"))
        rc, out = self.run_tool("list")
        self.assertIn("nas--ALL: held by S1 (general) on desk", out)
        self.assertIn("server--ALL: held by S1 (general) on laptop", out)
        self.assertEqual(out.count("its session runs"), 1, "only for a lock taken on this computer")
        self.refused(self.run_tool("list", "nsa"), "'nsa' is not on the list")
        out = self.run_tool("mine", "--holder", "S1")[1]
        self.assertIn("nas--ALL", out)
        self.assertNotIn("server--ALL", out)
        self.assertNotIn("nas--ALL", self.run_tool("list", "server")[1])
        self.assertIn("no locks held by S2", self.run_tool("mine", "--holder", "S2")[1])

    def test_a_process_that_is_gone_is_said(self):
        self.ok(self.take("nas", "S1"))
        self.assertIn("its session runs", self.run_tool("list", TZ="Asia/Tokyo", LC_ALL="fr_FR.UTF-8")[1], "in any language and time zone")
        now = re.sub(r"started .* UTC", "started Mon Jan 1 00:00:00 2001 UTC", self.files()["nas--ALL"])
        self.land({"locks/nas--ALL.md": now}, "another program has that number now")
        self.assertIn("the process that took it is GONE", self.run_tool("list")[1])
        self.ok(self.take("server", "S1", CLAUDE_PID=""))
        self.assertEqual(self.field("server--ALL", "process"), "-")
        self.assertNotRegex(self.run_tool("list", "server")[1], "GONE|runs", "what wasn't recorded isn't known")

    def test_two_sessions_with_one_name(self):
        first, second = (self.program(), "one"), (self.program(), "two")
        self.ok(self.take("nas", "S1", session=first))
        self.refused(self.take("nas", "S1", session=second), "already locked", "rename one of them")
        self.refused(self.run_tool("release", "nas", "--holder", "S1", session=second), "not yours", "rename one of them")
        self.ok(self.take("nas", "S1", session=first))
        first[0].kill()
        first[0].wait()
        self.assertIn("is GONE (its session may have been resumed)", self.run_tool("list")[1])
        self.refused(self.take("nas", "S1", session=second), "another conversation with your name", "take the lock over")
        again = (self.program(), "one")
        rc, out = self.take("nas", "S1", session=again)                              # the same conversation, resumed
        self.assertEqual((rc, "yours already" in out), (0, True), out)
        self.assertIn("its session runs", self.run_tool("list")[1], "the lock names the new process")
        self.assertEqual(self.field("nas--ALL", "changing"), "a change by S1")
        self.refused(self.take("nas", "S1", session=second), "rename one of them")
        self.refused(self.run_tool("takeover", "nas", "--holder", "S2", "--from", "S1", "--reason", "r", "--changing", "x"), "still runs")
        self.refused(self.take("nas,router", "S1", "--project", "nothing", session=again), "docs/nothing/")
        self.assertEqual(self.run_tool("release", "nas", "--holder", "S1", CLAUDE_PID="", CLAUDE_CODE_SESSION_ID="")[0], 1,
                         "by hand, while it runs")
        again[0].kill()
        again[0].wait()
        self.ok(self.run_tool("release", "nas", "--holder", "S1", CLAUDE_PID="", CLAUDE_CODE_SESSION_ID=""))      # by hand, after it

    def test_a_computer_that_wont_say_whats_running(self):
        self.ok(self.take("nas", "S1", session=(self.program(), "one")))
        folder = tempfile.mkdtemp(dir=self.t)
        for name in ("git", "python3"):
            os.symlink(shutil.which(name), os.path.join(folder, name))
        with open(os.path.join(self.t, "ps"), "w") as fh:
            fh.write("#!/bin/sh\necho 'not allowed' >&2\nexit 1\n")
        os.chmod(os.path.join(self.t, "ps"), 0o755)
        for path in (folder, self.t + os.pathsep + os.environ["PATH"]):         # no ps at all; one that refuses
            self.assertNotRegex(self.run_tool("list", PATH=path)[1], "GONE|runs")
            self.refused(self.run_tool("takeover", "nas", "--holder", "S2", "--from", "S1", "--reason", "r", "--changing", "x", PATH=path),
                         "can't tell")

    def broken_git(self, on_push):
        """PATH with a git whose push does something else."""
        folder = tempfile.mkdtemp(dir=self.t)
        real = shutil.which("git")
        with open(os.path.join(folder, "git"), "w") as fh:
            fh.write(f'#!/bin/sh\ncase "$1" in push) {on_push};; esac\nexec "{real}" "$@"\n')
        os.chmod(os.path.join(folder, "git"), 0o755)
        return folder + os.pathsep + os.environ["PATH"]

    def test_a_push_that_fails_takes_no_lock(self):
        for what, words in (("echo 'fatal: no route to host' >&2; exit 128", "no route to host"),
                            ("exec sleep 30", "may have gone in all the same"),
                            ("echo '! [rejected] (fetch first)'; exit 1", "5 times in a row")):
            with self.subTest(what=what):
                rc, out = self.take("nas", "S1", PATH=self.broken_git(what), SESSION_LOCK_TIMEOUT="5")
                self.assertEqual((rc, self.files()), (3, {}), out)
                self.assertIn(words, out)
                self.assertNotIn("locked    ", out)

    def test_the_hosts_own_reason_is_shown(self):
        hook = os.path.join(self.remote, "hooks", "pre-receive")
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, "w") as fh:
            fh.write("#!/bin/sh\necho 'this address is private' >&2\nexit 1\n")
        os.chmod(hook, 0o755)
        rc, out = self.take("nas", "S1")
        self.assertEqual(rc, 3, out)
        self.assertIn("this address is private", out)

    def test_a_commit_is_made_as_your_repo_says(self):
        bare = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", **{k: "" for k in WHO}}
        run = lambda: subprocess.run([sys.executable, TOOL, "take", "nas", "--holder", "S1", "--changing", "x"], cwd=self.repo,
                                     capture_output=True, text=True, env={k: v for k, v in dict(
                                         os.environ, **bare, SESSION_LOCK_CACHE=os.path.join(self.t, "own", "repo.git")).items() if v})
        p = run()
        self.assertEqual((p.returncode, self.files()), (1, {}), p.stderr)
        self.assertIn("git doesn't know who you are", p.stderr)
        sh("git", "config", "user.name", "An Alias", cwd=self.repo)
        sh("git", "config", "user.email", "alias", cwd=self.repo)
        sh("git", "config", "core.sshCommand", f"touch {self.t}/asked; false", cwd=self.repo)
        self.assertEqual(self.run_tool("list", SESSION_LOCK_REMOTE="ssh://nowhere.example/x.git")[0], 3)
        self.assertTrue(os.path.exists(os.path.join(self.t, "asked")), "looking uses the repo's ssh command too")
        self.assertEqual(run().returncode, 0)
        self.assertEqual(sh("git", "--git-dir", self.remote, "log", "-1", "--format=%an %ae %cn %ce", "main").strip(), "An Alias alias An Alias alias")

    def test_one_run_at_a_time_on_one_copy(self):
        gate = tempfile.mkdtemp(dir=self.t)
        first = self.start("take", "nas", "--holder", "S1", "--changing", "x", SESSION_LOCK_TEST_BARRIER=gate)
        end = time.time() + 60
        while not os.listdir(gate) and time.time() < end:
            time.sleep(0.05)
        second = self.start("list")
        time.sleep(1.5)
        self.assertIsNone(second.poll(), "it waits for the first")
        open(os.path.join(gate, "go"), "w").close()
        self.assertEqual(first.wait(timeout=60), 0)
        self.assertIn("nas--ALL: held by S1", second.communicate(timeout=60)[0])
        first.stdout.close()

    def test_a_run_that_was_cut_off_blocks_nothing(self):
        copy = os.path.join(self.t, "cache-desk", "repo.git")
        os.makedirs(copy)                                       # cut off before the copy was made
        self.ok(self.run_tool("list"))
        os.makedirs(os.path.join(copy, "refs", "session-lock"), exist_ok=True)
        for left in ("refs/session-lock/main.lock", "config.lock"):                     # cut off while git wrote
            open(os.path.join(copy, left), "w").close()
        self.land({"notes.txt": "x"}, "so there is something to fetch")
        self.ok(self.take("nas", "S1"))

    def test_the_tools_own_check(self):
        spec = importlib.util.spec_from_loader("sl", SourceFileLoader("sl", TOOL))
        sl = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sl)
        sl.CACHE = self.remote
        lock = {"locks/nas--ALL.md": "x"}
        base = sh("git", "rev-parse", "HEAD", cwd=self.repo).strip()
        self.land(lock, "one lock")
        good = sh("git", "rev-parse", "HEAD", cwd=self.repo).strip()
        sl.own_check(base, good, "locks/nas--ALL.md", False)
        self.land({"docs/x.md": "x"}, "one file, but no lock")
        other = sh("git", "rev-parse", "HEAD", cwd=self.repo).strip()
        for parent, commit, path in ((good, other, "docs/x.md"), (base, other, "locks/nas--ALL.md"), (good, other, "locks/nas--ALL.md")):
            with self.assertRaises(sl.SelfCheck):
                sl.own_check(parent, commit, path, False)
        self.land({"docs/x.md": "y"}, "between")
        sh("git", "rm", "--quiet", "docs/x.md", cwd=self.repo)
        self.land(dict(lock, **{"locks/nas--ALL.md": "y"}), "the lock, on another parent")
        far = sh("git", "rev-parse", "HEAD", cwd=self.repo).strip()
        self.assertEqual(sh("git", "diff-tree", "--name-only", "-r", good, far, cwd=self.repo).split(), ["locks/nas--ALL.md"])
        with self.assertRaises(sl.SelfCheck):
            sl.own_check(good, far, "locks/nas--ALL.md", False)

    def test_a_file_nobody_can_read_is_still_a_lock(self):
        self.land({"locks/nas--ALL.md": "somebody typed here\n"}, "by hand")
        self.refused(self.take("nas", "S1"), "already locked")
        self.refused(self.run_tool("release", "nas", "--holder", "S1"), "not yours")
        self.refused(self.take("nas", "S1", "--project", "backup", "--permitted-by", "nobody"), "needs a yes")
        with open(os.path.join(self.repo, "locks", "nas--ALL.md"), "wb") as fh:
            fh.write(b"holder: S\xff\n")
        self.land({"locks/nas.md": "x"}, "a byte that is no text, and a file that is no lock")
        rc, out = self.run_tool("list")
        self.assertEqual(rc, 0, out)
        self.assertIn("nas--ALL: held by S", out)
        self.assertIn("locks/nas.md is there too, and is no lock", out)
        self.refused(self.take("nas", "S1"), "already locked")

    def copy(self, folder, recorded=None):
        top = os.path.join(self.repo, ".claude", "worktrees", folder) if folder else self.repo
        os.makedirs(os.path.join(top, ".claude"), exist_ok=True)
        os.makedirs(os.path.join(top, "sub"), exist_ok=True)
        if recorded is not None:
            with open(os.path.join(top, ".claude", "session-project"), "w") as fh:
                fh.write(recorded + "\n")
        return os.path.join(top, "sub")

    def test_a_lock_records_the_holders_own_project(self):
        good = [("backup", None, "backup"), ("server-abc", "network", "network"), ("server-def", "general", "general"),
                ("network", "network", "network"), (None, "backup", "general")]
        for folder, recorded, want in good:
            with self.subTest(folder=folder, recorded=recorded):
                self.ok(self.take("nas", "S1", cwd=self.copy(folder, recorded)))
                self.assertEqual(self.field("nas--ALL", "holder-project"), want)
                self.ok(self.run_tool("release", "nas", "--holder", "S1"))
        self.ok(self.take("nas", "S1", "--for", "backup", cwd=self.copy("server-xyz")))
        self.assertEqual(self.field("nas--ALL", "holder-project"), "backup")
        self.ok(self.run_tool("release", "nas", "--holder", "S1"))
        bad = [("server-1", None, "names no project"), ("server-2", "nothing", "docs/nothing/"), ("server-3", "a bad name!", "no project's name"),
               ("backup", "network", "/project recorded 'network'")]
        for folder, recorded, words in bad:
            with self.subTest(folder=folder, recorded=recorded):
                self.refused(self.take("nas", "S1", cwd=self.copy(folder, recorded)), words)
        self.refused(self.take("nas", "S1", "--for", "nothing"), "docs/nothing/")
        elsewhere = os.path.join(self.t, "elsewhere")
        sh("git", "worktree", "add", "--quiet", elsewhere, "HEAD", cwd=self.repo)
        self.refused(self.take("nas", "S1", cwd=elsewhere), "names no project")
        self.assertEqual(self.files(), {})

    def test_it_changes_nothing_else(self):
        self.ok(self.take("nas", "S1"))
        self.ok(self.run_tool("release", "nas", "--holder", "S1"))
        g = ("git", "--git-dir", self.remote)
        for c in sh(*g, "log", "--format=%H", "main").split()[:2]:
            self.assertEqual(sh(*g, "diff-tree", "--no-commit-id", "--name-only", "-r", c).split(), ["locks/nas--ALL.md"])
        self.assertEqual(sh("git", "status", "--porcelain", cwd=self.repo), "", "your own folder is never touched")

    def test_its_own_check_stops_a_commit_with_a_second_file(self):
        with open(TOOL) as fh:
            src = fh.read()
        broken = os.path.join(self.t, "broken")
        with open(broken, "w") as fh:
            fh.write(plant(src, *SECOND_FILE))
        p = subprocess.run([sys.executable, broken, "take", "nas", "--holder", "S1", "--changing", "x"], cwd=self.repo,
                           env=dict(os.environ, **WHO, HOME=self.t), capture_output=True, text=True)
        self.assertEqual((p.returncode, self.files(), len(self.subjects())), (4, {}, 1), p.stderr)
        self.assertIn("Nothing was pushed", p.stderr)

    def test_usage(self):
        for args in (("take", "nas", "--holder", "S1"), ("take", "nas", "--holder", " ", "--changing", "x"),
                     ("take", "nas", "--holder", "S1", "--changing", " "),
                     ("take", "nas", "--holder", "S 1", "--changing", "x"), ("take", ",", "--holder", "S1", "--changing", "x"),
                     ("takeover", "nas,server", "--holder", "S2", "--from", "S1", "--reason", "r", "--changing", "x"), ()):
            self.assertEqual(self.run_tool(*args)[0], 2, args)
        self.refused(self.run_tool("list", cwd=self.t), "no repo with an origin here")
        self.ok(self.run_tool("list", cwd=self.t, SESSION_REPO=self.repo))
        self.ok(self.take("nas", "S1", "--expected-end", "one\nholder: S9"))
        self.assertEqual(self.field("nas--ALL", "holder"), "S1", "a value can't add a line of its own")

    def test_the_starter_page_works(self):
        with open(STARTER) as fh:
            text = fh.read()
        self.land({"locks/README.md": text}, "the starter page")
        self.ok(self.take("test", "S1"))
        self.refused(self.take("test", "S2", "--project", "backup"), "from S1 or from owner")
        self.land({"locks/README.md": "no list here\n"}, "a page without the list")
        self.refused(self.take("test", "S3"), "no ```lockable block")
        self.land({"locks/README.md": "```lockable\nHome_Server\n```\n"}, "a name it can't use")
        self.refused(self.run_tool("names"), "lowercase")


SECOND_FILE = ('        tree = git("write-tree", env=env).stdout.strip()\n',
               '        blob = git("hash-object", "-w", "--stdin", stdin="x").stdout.strip()\n'
               '        git("update-index", "--add", "--cacheinfo", f"100644,{blob},planted.txt", env=env)\n'
               '        tree = git("write-tree", env=env).stdout.strip()\n')
FORCE = ('git("push", "--porcelain", REMOTE,', 'git("push", "--porcelain", "--force", REMOTE,')
MUTANTS = [
    ("the list of names not checked", "test_only_what_is_listed", "    if resource not in names or", "    if False and"),
    ("a project that isn't there accepted", "test_only_what_is_listed", '    if project != "ALL" and not is_project(head, project):', "    if False:"),
    ("a second lock without a yes", "test_a_second_lock_needs_a_yes", "        if asked and not names_someone(a.permitted_by, boss):", "        if False:"),
    ("a yes from any one holder enough", "test_a_second_lock_needs_a_yes",
     "        asked = [f", "        asked = [] if any(names_someone(a.permitted_by, f.get('holder')) for f in others.values()) else [f"),
    ("a name found inside a longer one", "test_a_second_lock_needs_a_yes", r'rf"(?<![\w-])(?<!\w\.){re.escape(who)}(?![\w-]|\.\w)"', "re.escape(who)"),
    ("somebody else's lock released", "test_only_the_holder_releases",
     '        if not yours(a, f):\n            raise Refused("not yours', '        if False:\n            raise Refused("not yours'),
    ("the same name on another computer taken for the holder", "test_only_the_holder_releases",
     '    if (f.get("holder"), f.get("runs-on")) != (a.holder, host()):\n        return False\n', '    if f.get("holder") != a.holder:\n        return False\n'),
    ("two sessions with one name sharing a lock", "test_two_sessions_with_one_name", "    return not (any(me.values()) and any(it.values())) and not still_runs(f)", "    return True"),
    ("a resumed session left with its old process", "test_two_sessions_with_one_name", "                return None if same == render(now[name]) else (", "                return None if True else ("),
    ("no answer from ps taken for gone", "test_a_computer_that_wont_say_whats_running", "    return None if began is None else began == m.group(2)", "    return began == m.group(2)"),
    ("looking without the repo's ssh command", "test_a_commit_is_made_as_your_repo_says", "    if not commits:\n        return out\n", "    if not commits:\n        return {}\n"),
    ("a push that got no answer taken for a yes", "test_a_push_that_fails_takes_no_lock",
     '        raise NoAnswer(f"{e}. The change may have gone in all the same")', '        return ""'),
    ("a push that failed taken for a yes", "test_a_push_that_fails_takes_no_lock",
     '    raise NoAnswer(f"the push failed (exit', '    return ""\n    raise NoAnswer(f"the push failed (exit'),
    ("giving up taken for a yes", "test_a_push_that_fails_takes_no_lock",
     '    raise NoAnswer(f"the remote refused the push', '    return head\n    raise NoAnswer(f"the remote refused the push'),
    ("the host's reason not shown", "test_the_hosts_own_reason_is_shown", "It said last:\\n{said}", "It said nothing"),
    ("your repo's own name and address ignored", "test_a_commit_is_made_as_your_repo_says",
     '        AS_YOU.update(as_you(commits=a.cmd in ("take", "release", "takeover")))\n', ""),
    ("two runs at once on one copy", "test_one_run_at_a_time_on_one_copy", "            fcntl.flock(fh, fcntl.LOCK_EX)", "            fcntl.flock(fh, fcntl.LOCK_SH)"),
    ("a file git left behind blocks every run", "test_a_run_that_was_cut_off_blocks_nothing", "        if os.path.exists(os.path.join(CACHE, left)):", "        if False:"),
    ("its own check without the folder", "test_the_tools_own_check", ' or not re.match(r"^locks/[^/]+--[^/]+\\.md$", path)', ""),
    ("its own check without the parent", "test_the_tools_own_check", "    if line != [commit, parent] or changed", "    if changed"),
    ("a running session's lock taken over without a yes", "test_a_takeover_names_the_holder_and_says_why", "        if here and still_runs(old) is not False and", "        if False and"),
    ("the yes to a takeover not recorded", "test_a_takeover_names_the_holder_and_says_why", '(f" (yes from: {a.permitted_by})" if a.permitted_by else "")', '""'),
    ("what was yours before released with the rest", "test_several_are_all_or_none", "            if take(a, r):\n                done.append(r)", "            take(a, r)\n            done.append(r)"),
    ("the rest kept when one can't be released", "test_several_are_all_or_none", "        except Refused as e:\n            no.append(str(e))", "        except Refused as e:\n            raise"),
    ("the time read in the computer's language", "test_a_process_that_is_gone_is_said", 'env=dict(os.environ, LC_ALL="C", TZ="UTC")', "env=dict(os.environ)"),
    ("a shell that ends at once taken for the session", "test_a_process_that_is_gone_is_said", 'os.environ.get("CLAUDE_PID", "")', 'os.environ.get("CLAUDE_PID", "") or str(os.getppid())'),
    ("a copy outside .claude/worktrees called general", "test_a_lock_records_the_holders_own_project", "if p.returncode == 0 and len(said) == 3 and said[0] != said[1] else", "if False else"),
    ("a forced push: both take the lock", "test_two_takes_of_one_lock", *FORCE),
    ("a forced push: both take it over", "test_two_takeovers_of_one_lock", *FORCE),
    ("a takeover from somebody who no longer holds it", "test_a_takeover_names_the_holder_and_says_why",
     '        if old.get("holder") != a.from_holder:', "        if False:"),
    ("a refused push not tried again", "test_main_moving_for_another_reason_is_no_refusal", '("[rejected]", "[remote rejected]", "fetch first", "non-fast-forward")', "()"),
    ("no answer read as no locks", "test_no_answer_is_never_no_lock",
     '    git("fetch", "--quiet", "--no-tags", REMOTE, f"+refs/heads/{BRANCH}:{TRACK}")\n    return git("rev-parse", TRACK).stdout.strip()',
     '    if git("fetch", "--quiet", "--no-tags", REMOTE, f"+refs/heads/{BRANCH}:{TRACK}", check=False).returncode:\n'
     '        print("no locks")\n        sys.exit(0)\n    return git("rev-parse", TRACK).stdout.strip()'),
    ("no time limit", "test_a_host_that_hangs_is_given_up", " env=full,\n                           timeout=TIMEOUT)", " env=full)"),
    ("some of several kept when one is refused", "test_several_are_all_or_none", "        for r in reversed(done):", "        for r in ():"),
    # dict.fromkeys keeps the order given. A set's order is random from run to run, and now and then it is the sorted one.
    ("several taken in the order given", "test_several_are_all_or_none",
     'sorted({r.strip() for r in resource_list.split(",") if r.strip()})', 'list(dict.fromkeys(r.strip() for r in resource_list.split(",") if r.strip()))'),
    ("a process number that belongs to another program", "test_a_process_that_is_gone_is_said", "    return None if began is None else began == m.group(2)", "    return None if began is None else bool(began)"),
    ("a file nobody can read taken for no lock", "test_a_file_nobody_can_read_is_still_a_lock",
     'if n.endswith(".md") and "--" in n}', 'if n.endswith(".md") and "--" in n and parse(show(commit, f"locks/{n}"))}'),
    ("the recorded project ignored", "test_a_lock_records_the_holders_own_project", "        elif recorded:", "        elif False:"),
    ("a folder and a record that disagree", "test_a_lock_records_the_holders_own_project", "            if recorded and recorded != folder:", "            if False:"),
    ("a bad name in the record", "test_a_lock_records_the_holders_own_project", "    if not PROJECT_RE.match(name):", "    if False:"),
    ("a copy without a project called general", "test_a_lock_records_the_holders_own_project",
     '        else:\n            raise Refused(f"this working copy', '        elif False:\n            raise Refused(f"this working copy'),
    ("a value that adds a line of its own", "test_usage", '            setattr(a, k, " ".join(v.split()))', "            setattr(a, k, v)"),
    ("a second file in the commit, unchecked", "test_it_changes_nothing_else", *SECOND_FILE),
]


def plant(src, old, new):
    assert src.count(old) == 1, f"the text to break is there {src.count(old)} times, not once: {old[:70]!r}"
    return src.replace(old, new)


def mutants():
    with open(TOOL) as fh:
        src = fh.read()
    folder, survived = tempfile.mkdtemp(prefix="session-lock-mutants-"), []
    try:
        for i, (what, test, old, new) in enumerate(MUTANTS):
            text = plant(src, old, new)
            if "unchecked" in what:
                text = plant(text, "    own_check(parent, commit, path, content is None)\n", "")
            broken = os.path.join(folder, f"session-lock-{i}")
            with open(broken, "w") as fh:
                fh.write(text)
            r = subprocess.run([sys.executable, os.path.abspath(__file__), "Lock." + test], stdin=subprocess.DEVNULL, capture_output=True,
                               text=True, timeout=600, env=dict(os.environ, SESSION_LOCK_UNDER_TEST=broken, PYTHONDONTWRITEBYTECODE="1"))
            caught = r.returncode and re.search(r"^FAILED \(failures=\d+", r.stderr, re.M)    # a crash is no catch
            print(f"  {'caught    ' if caught else '✗ CRASHED ' if r.returncode else '✗ SURVIVED'}  {what}  ({test})")
            if not caught:
                survived.append(what)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print(f"\n{len(MUTANTS)} planted defects, {len(survived)} survived" + (": " + "; ".join(survived) if survived else ""))
    return 1 if survived else 0


class RealHost(Lock):
    """The races again, against the remote given with --host."""
    def setUp(self):
        self.t = os.path.realpath(tempfile.mkdtemp(prefix="session-lock-host-"))
        self.addCleanup(shutil.rmtree, self.t, True)
        self.remote, self.repo = os.path.join(self.t, "host.git"), os.path.join(self.t, "repo")
        sh("git", "clone", "--quiet", "--bare", "--depth", "1", HOST, self.remote)      # to read from
        sh("git", "init", "--quiet", self.repo)
        sh("git", "remote", "add", "origin", HOST, cwd=self.repo)

    def files(self):
        sh("git", "--git-dir", self.remote, "fetch", "--quiet", "--depth", "1", HOST, "+main:main")
        return super().files()


if __name__ == "__main__":
    if "--mutants" in sys.argv:
        sys.exit(mutants())
    if "--host" in sys.argv:
        HOST = sys.argv[sys.argv.index("--host") + 1]
        names = ["test_two_takes_of_one_lock"]
        done = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(RealHost(n) for n in names))
        sys.exit(0 if done.wasSuccessful() else 1)
    del RealHost                                 # only with --host
    unittest.main(verbosity=2)
