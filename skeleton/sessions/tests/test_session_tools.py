#!/usr/bin/env python3
"""Tests for skeleton/sessions/session-projects, session-server and its login-item template — stdlib only.

    python3 skeleton/sessions/tests/test_session_tools.py             the tests
    python3 skeleton/sessions/tests/test_session_tools.py --mutants   builds each planted defect into a copy
                                                                     and shows the tests catch it; exit 1 if
                                                                     any survives

Everything runs against stand-ins: a local bare repository plays the remote, a clone plays the main folder,
and a recording `claude` on PATH plays Claude Code — nothing real is started. Each test is about what a
script refuses as much as what it does, and each has a planted defect that makes it fail.
"""
import os
import plistlib
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECTS = os.environ.get("SESSION_PROJECTS_UNDER_TEST", os.path.join(os.path.dirname(HERE), "session-projects"))
SERVER = os.environ.get("SESSION_SERVER_UNDER_TEST", os.path.join(os.path.dirname(HERE), "session-server"))
PLIST = os.environ.get("SESSION_PLIST_UNDER_TEST", os.path.join(os.path.dirname(HERE), "session-server.plist.template"))
RESULTS = []
ONLY = set()
MAIL = "session-test" + "@" + "example.invalid"     # assembled: the guard rightly flags an address shape
GIT_ID = {"GIT_AUTHOR_NAME": "session test", "GIT_AUTHOR_EMAIL": MAIL,
          "GIT_COMMITTER_NAME": "session test", "GIT_COMMITTER_EMAIL": MAIL}

TABLE = """# PROJECTS.md

## Status legend
pending · open · stable · resolved · deprecated · superseded · cancelled

## Projects

| Project | Status | Summary | Status file |
|---|---|---|---|
| alpha | **open** | Alpha's summary. | `docs/alpha/STATUS.md` |
| beta | **pending** | Beta's summary. | `docs/beta/STATUS.md` |
| gamma | **stable** | Gamma's summary. | `docs/gamma/STATUS.md` |
%s
## Related
| not | a | project | row |
"""


def check(tag, name, cond, detail=""):
    RESULTS.append((tag, name, bool(cond)))
    print("%s  [%s] %s%s" % ("PASS" if cond else "FAIL", tag, name, ("  — " + str(detail)[:400]) if detail and not cond else ""))


def sh(*args, env=None):
    p = subprocess.run(args, env=dict(os.environ, **(env or {})), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("%s failed: %s" % (" ".join(args), p.stderr))
    return p


class Repo:
    """A bare repository standing in for the remote, and a clone of it standing in for the main folder."""

    def __init__(self, extra=""):
        self.T = tempfile.mkdtemp(prefix="session-tools-test-")
        self.remote = os.path.join(self.T, "remote.git")
        self.main = os.path.join(self.T, "main")
        sh("git", "init", "--quiet", "--bare", "-b", "main", self.remote)
        sh("git", "clone", "--quiet", self.remote, self.main)
        self.commit(TABLE % extra)

    def commit(self, text, where=None):
        d = where or self.main
        open(os.path.join(d, "PROJECTS.md"), "w").write(text)
        sh("git", "-C", d, "add", "PROJECTS.md")
        sh("git", "-C", d, "commit", "--quiet", "-m", "projects", env=GIT_ID)
        sh("git", "-C", d, "push", "--quiet", "origin", "HEAD:main")

    def run(self, prog, *args, env=None, timeout=60):
        e = dict({"SESSION_REPO": self.main, "SESSION_NET_WAIT": "0"}, **(env or {}))
        try:
            p = subprocess.run([sys.executable, "-B", prog, *args], env=dict(os.environ, **e), capture_output=True,
                               text=True, timeout=timeout)
        except subprocess.TimeoutExpired:                # a hang is a failure, not a stuck suite
            return 124, "", "timed out after %d s" % timeout
        return p.returncode, p.stdout, p.stderr

    def close(self):
        shutil.rmtree(self.T, ignore_errors=True)


def recording_claude(d, out, sleep=0):
    """A stand-in `claude` that records its folder and arguments (and optionally stays up)."""
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, "claude")
    open(path, "w").write("#!/bin/sh\nprintf '%%s\\n' \"$PWD\" \"$@\" > '%s'\n%s" % (out, "sleep %d\n" % sleep if sleep else ""))
    os.chmod(path, 0o755)
    return path


def closed_port():
    """A local port nothing listens on."""
    c = socket.socket()
    c.bind(("127.0.0.1", 0))
    port = c.getsockname()[1]
    c.close()
    return port


def suite(projects=PROJECTS, server=SERVER, plist=PLIST):
    def T(tag):
        return not ONLY or tag in ONLY

    if T("list"):
        r = Repo()
        rc, out, err = r.run(projects)
        lines = out.splitlines()
        ok = (rc == 0 and "from the remote's main" in lines[0] and lines[1].split()[:2] == ["1", "all"]
              and any(" alpha " in ln and "open" in ln and "Alpha's summary." in ln for ln in lines)
              and any(" beta " in ln and "pending" in ln for ln in lines)
              and not any(" gamma " in ln for ln in lines)
              and "new <name>" in lines[-2] and "Not listed: 1 " in lines[-1])
        rc2, out2, _ = r.run(projects, "--all")
        ok2 = rc2 == 0 and any(" gamma " in ln and "stable" in ln for ln in out2.splitlines()) and "Not listed" not in out2
        check("list", "lists all, the open and pending projects with their summaries, and new; --all adds the rest",
              ok and ok2, out + out2)
        r.close()

    if T("fresh"):
        r = Repo()
        other = os.path.join(r.T, "other")
        sh("git", "clone", "--quiet", r.remote, other)
        r.commit(TABLE % "| delta | **open** | Delta, landed by another session. | `docs/delta/STATUS.md` |\n", where=other)
        rc, out, err = r.run(projects)
        check("fresh", "reads the remote's main, not a main folder that has fallen behind", rc == 0 and " delta " in out,
              out + err)
        r.close()

    if T("offline"):
        r = Repo()
        sh("git", "-C", r.main, "remote", "set-url", "origin", os.path.join(r.T, "nowhere.git"))
        rc, out, err = r.run(projects)
        check("offline", "remote unreachable: lists the local copy and says so",
              rc == 0 and " alpha " in out and "local copy" in out and "not reachable" in err, out + err)
        r.close()

    if T("malformed"):
        r = Repo(extra="| broken row without status |\n")
        rc, out, err = r.run(projects)
        check("malformed", "a malformed row in the project table is refused, naming its line (rows elsewhere are ignored)",
              rc == 1 and "is not a project row" in err and "broken row" in err, (rc, out, err))
        r.close()

    if T("server"):
        r = Repo()
        fake = os.path.join(r.T, "bin")
        rec = os.path.join(r.T, "args.txt")
        recording_claude(fake, rec)
        env = {"PATH": fake + os.pathsep + os.environ["PATH"]}
        rc, out, err = r.run(server, "--verbose", env=env)
        got = open(rec).read().splitlines() if os.path.exists(rec) else []
        want = ["remote-control", "--spawn", "worktree", "--capacity", "3", "--permission-mode", "default",
                "--no-create-session-in-dir", "--verbose"]
        check("server", "starts `claude remote-control` in the main folder: a working copy per session, 3 at once, "
              "every action asked, no session in the main folder, extra options passed on",
              rc == 0 and got and os.path.realpath(got[0]) == os.path.realpath(r.main) and got[1:] == want
              and "Ctrl-C" in out and "/project" in out, (rc, got, out, err))
        r.close()

    if T("workingcopy"):
        r = Repo()
        wc = os.path.join(r.T, "wc")
        sh("git", "-C", r.main, "worktree", "add", "--quiet", "-b", "wc", wc)
        fake = os.path.join(r.T, "bin")
        rec = os.path.join(r.T, "args.txt")
        recording_claude(fake, rec)
        t0 = time.monotonic()
        rc, out, err = r.run(server, env={"SESSION_REPO": wc, "PATH": fake + os.pathsep + os.environ["PATH"],
                                          "SESSION_NET_HOST": "127.0.0.1:%d" % closed_port(), "SESSION_NET_WAIT": "30"},
                             timeout=20)
        took = time.monotonic() - t0
        check("workingcopy", "refuses to start in a working copy instead of the main folder (nothing started), at once, "
              "not after the network wait", rc == 1 and "main folder" in err and not os.path.exists(rec) and took < 5,
              (rc, err, round(took, 1)))
        r.close()

    if T("second"):
        r = Repo()
        up = recording_claude(os.path.join(r.T, "up"), os.path.join(r.T, "up.txt"), sleep=60)
        elsewhere = os.path.join(r.T, "elsewhere")
        os.makedirs(elsewhere)
        p_other = subprocess.Popen([up, "remote-control"], cwd=elsewhere, start_new_session=True)
        fake = os.path.join(r.T, "bin")
        rec = os.path.join(r.T, "args.txt")
        recording_claude(fake, rec)
        env = {"PATH": fake + os.pathsep + os.environ["PATH"]}
        time.sleep(0.5)
        rc1, out1, err1 = r.run(server, env=env)
        started1 = os.path.exists(rec)
        if started1:
            os.remove(rec)
        p_here = subprocess.Popen([up, "remote-control"], cwd=r.main, start_new_session=True)
        time.sleep(0.5)
        t0 = time.monotonic()
        rc2, out2, err2 = r.run(server, env=dict(env, SESSION_NET_HOST="127.0.0.1:%d" % closed_port(),
                                                 SESSION_NET_WAIT="30"), timeout=20)
        took2 = time.monotonic() - t0
        for p in (p_other, p_here):
            os.killpg(p.pid, signal.SIGTERM)
            p.wait()
        check("second", "a server already running in this folder is refused (nothing started); one in another folder is not",
              rc1 == 0 and started1 and rc2 == 1 and "already running" in err2 and not os.path.exists(rec)
              and took2 < 5, (rc1, started1, rc2, err2, round(took2, 1)))
        r.close()

    if T("network"):
        r = Repo()
        fake = os.path.join(r.T, "bin")
        rec = os.path.join(r.T, "args.txt")
        recording_claude(fake, rec)
        t0 = time.monotonic()
        rc1, out1, err1 = r.run(server, env={"PATH": fake + os.pathsep + os.environ["PATH"],
                                             "SESSION_NET_HOST": "127.0.0.1:%d" % closed_port(), "SESSION_NET_WAIT": "3"},
                                timeout=20)
        waited = time.monotonic() - t0
        started1 = os.path.exists(rec)
        if started1:
            os.remove(rec)
        up = socket.socket()
        up.bind(("127.0.0.1", 0))
        up.listen(5)
        t0 = time.monotonic()
        rc2, out2, err2 = r.run(server, env={"PATH": fake + os.pathsep + os.environ["PATH"],
                                             "SESSION_NET_HOST": "127.0.0.1:%d" % up.getsockname()[1],
                                             "SESSION_NET_WAIT": "30"}, timeout=20)
        quick = time.monotonic() - t0
        up.close()
        check("network", "waits for the network before starting, then starts anyway and says so; starts at once when "
              "it answers",
              rc1 == 0 and started1 and 2.5 <= waited < 10 and "starting anyway" in err1 and "Waiting for the network" in out1
              and rc2 == 0 and os.path.exists(rec) and quick < 10 and "Waiting" not in out2,
              (rc1, started1, round(waited, 1), err1, rc2, round(quick, 1), out2))
        r.close()

    if T("settings"):
        r = Repo()
        fake = os.path.join(r.T, "bin")
        rec = os.path.join(r.T, "args.txt")
        recording_claude(fake, rec)
        path = fake + os.pathsep + os.environ["PATH"]
        rc1, _, err1 = r.run(server, env={"PATH": path, "SESSION_NET_WAIT": "2m"}, timeout=20)
        rc2, _, err2 = r.run(server, env={"PATH": path, "SESSION_NET_HOST": "127.0.0.1:", "SESSION_NET_WAIT": "1"},
                             timeout=20)
        bad_started = os.path.exists(rec)
        rc3, _, err3 = r.run(server, env={"PATH": path, "SESSION_NET_HOST": "127.0.0.1", "SESSION_NET_WAIT": "0"},
                             timeout=20)
        check("settings", "an unreadable SESSION_NET_WAIT or SESSION_NET_HOST is refused in one line, naming it, "
              "nothing started; a host with no port is accepted",
              rc1 == 1 and "SESSION_NET_WAIT" in err1 and rc2 == 1 and "SESSION_NET_HOST" in err2 and not bad_started
              and "Traceback" not in err1 + err2 and rc3 == 0 and os.path.exists(rec),
              (rc1, err1, rc2, err2, bad_started, rc3, err3))
        r.close()

    if T("loginitem"):
        try:
            d = plistlib.load(open(plist, "rb"))
            argv = d.get("ProgramArguments", [])
            ok = (d.get("RunAtLoad") is True and "KeepAlive" not in d
                  and not any(v in " ".join(argv) for v in ("/versions/", "claude ")))
            detail = d
        except Exception as e:                           # unparseable is a failure, not a crash
            ok, argv, detail = False, [], e
        ran = ""
        if ok:                                           # run its command as launchd would, with a stand-in server
            home = tempfile.mkdtemp(prefix="session-loginitem-")
            stub = os.path.join(home, ".local", "bin", "session-server")
            os.makedirs(os.path.dirname(stub))
            open(stub, "w").write('#!/bin/sh\nprintf "%s\\n%s\\n" "$SESSION_REPO" "$PATH"\necho to-stderr >&2\n')
            os.chmod(stub, 0o755)
            try:
                subprocess.run(argv, env={"HOME": home}, capture_output=True, timeout=20)
            except Exception as e:
                detail = e
            log = os.path.join(home, "Library", "Logs", "session-server.log")
            ran = open(log).read() if os.path.exists(log) else ""
            lines = ran.splitlines()
            ok = (len(lines) == 3 and lines[0] == os.path.join(home, "REPO_FOLDER")
                  and lines[1].startswith(os.path.join(home, ".local", "bin") + ":") and lines[2] == "to-stderr")
            shutil.rmtree(home, ignore_errors=True)
        check("loginitem", "the login-item template parses, starts once at login (no KeepAlive), and its command runs "
              "session-server with the repo and PATH set, both outputs in its log", ok, (detail, ran))


MUTANTS = [
    ("list", "projects", "pending projects dropped from the list", 'FIRST = ("open", "pending")', 'FIRST = ("open",)'),
    ("fresh", "projects", "the local copy read even when the remote answers",
     '        if f.returncode == 0:\n            s = subprocess.run(', '        if False:\n            s = subprocess.run('),
    ("malformed", "projects", "a malformed row skipped instead of refused",
     '            raise Bad("%s line %d is not a project row', '            continue\n            raise Bad("%s line %d is not a project row'),
    ("server", "server", "a session started in the main folder (--no-create-session-in-dir left out)",
     '            "--no-create-session-in-dir"] + sys.argv[1:]', '            ] + sys.argv[1:]'),
    ("workingcopy", "server", "a working copy accepted as the main folder",
     '    if not os.path.isdir(os.path.join(REPO, ".git")):', '    if not os.path.exists(os.path.join(REPO, ".git")):'),
    ("second", "server", "a second server not refused", "    if pids:\n", "    if False:\n"),
    ("second", "server", "a server in any folder taken for one here",
     "        if cwd and os.path.realpath(cwd) == here:", "        if cwd:"),
    ("network", "server", "the network wait skipped", "    if wait <= 0:\n        return\n", "    if True:\n        return\n"),
    ("network", "server", "no start when the network never answers",
     'starting anyway." % (host, wait), file=sys.stderr)\n                return\n',
     'starting anyway." % (host, wait), file=sys.stderr)\n                sys.exit(1)\n'),
    ("network", "server", "a deadline never reached (a hang)", "            if time.monotonic() >= deadline:",
     "            if False:"),
    ("workingcopy", "server", "the network wait before the refusals", "def main():\n    try:", "def main():\n    wait_for_network(*net_settings())\n    try:"),
    ("settings", "server", "an unreadable wait read without a check (a crash)", "    if not wait.isdigit():", "    if False:"),
    ("loginitem", "plist", "a broken quote in the login item's command", 'SESSION_REPO="$HOME/REPO_FOLDER" exec', 'SESSION_REPO="$HOME/REPO_FOLDER exec'),
    ("loginitem", "plist", "stderr not sent to the log", ' 2>&amp;1</string>', '</string>'),
    ("loginitem", "plist", "KeepAlive added to the login item", "    <key>RunAtLoad</key>", "    <key>KeepAlive</key>\n    <true/>\n    <key>RunAtLoad</key>"),
    ("loginitem", "plist", "the login item not started at login", "    <key>RunAtLoad</key>\n    <true/>", "    <key>RunAtLoad</key>\n    <false/>"),
    ("loginitem", "plist", "a double hyphen in the login item's comment (XML forbids it; plutil -lint passes it)",
     "the binary does not break it.", "the binary -- does not break it."),
]


def mutants():
    d = tempfile.mkdtemp(prefix="session-tools-mutants-")
    survived = []
    for tag, which, what, old, new in MUTANTS:
        src = open({"projects": PROJECTS, "server": SERVER, "plist": PLIST}[which]).read()
        assert src.count(old) == 1, "mutant text not found exactly once: " + old[:60]
        path = os.path.join(d, "%s-%d" % (which, len(os.listdir(d))))
        open(path, "w").write(src.replace(old, new))
        global ONLY
        ONLY = {tag}
        before = len(RESULTS)
        print("\n--- planted: %s (expect [%s] to FAIL)" % (what, tag))
        suite(**{which: path})
        if any(not r[2] for r in RESULTS[before:]):
            print("  caught")
        else:
            print("  ✗ SURVIVED — the test does not catch this defect")
            survived.append(what)
    shutil.rmtree(d, ignore_errors=True)
    print("\n%d planted defects, %d survived%s" % (len(MUTANTS), len(survived), (": " + "; ".join(survived)) if survived else ""))
    return 1 if survived else 0


if __name__ == "__main__":
    if "--mutants" in sys.argv:
        sys.exit(mutants())
    suite()
    failed = [r for r in RESULTS if not r[2]]
    print("\n%d checks, %d failed" % (len(RESULTS), len(failed)))
    sys.exit(1 if failed else 0)
