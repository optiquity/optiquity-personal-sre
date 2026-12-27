#!/usr/bin/env python3
"""Tests for the skeleton monitoring tools — stdlib only.

    python3 skeleton/monitoring/tests/test_tools.py        (or: python3 -m unittest discover skeleton/monitoring/tests)
    python3 skeleton/monitoring/tests/test_tools.py --mutants   builds each planted defect into a copy of its
                                                                tool and checks the tests catch it

The rule these tests exist for: **exercise the send path, not just --dry-run.** A --dry-run
never reaches the code that emails, and for four weeks an undefined name there crashed every
real alert while every documented check passed (guide § 17, "Syntax-checked is not correct").

So every tool runs as a real subprocess, in a throwaway $HOME, with $FLEET_MAILER pointing at a
FAKE mailer. The fake calls the REAL fleet-mail with --dry-run, so each subject a tool produces
is built and validated by the real code — then records what it was asked to send, and can be
told to fail (FAKE_MAIL_RC) to prove a failed send is retried rather than forgotten.
"""
import base64, contextlib, datetime, fcntl, importlib.util, io, json, os, re, shutil, signal, subprocess, sys, tarfile, tempfile, textwrap, time, types, unittest, urllib.error, urllib.request
from unittest import mock
from importlib.machinery import SourceFileLoader

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
FLEET_MAIL = os.path.join(TOOLS, "fleet-mail")


def load(path, name):
    """Import an extension-less script as a module (exec_module — load_module is deprecated)."""
    spec = importlib.util.spec_from_loader(name, SourceFileLoader(name, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


def read_json(path):
    with open(path) as f:
        return json.load(f)


class Sandbox(unittest.TestCase):
    """A throwaway $HOME, a fake mailer, and helpers to run a tool and read what it mailed."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fleet-tools-test-")
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.log = os.path.join(self.tmp, "mail.jsonl")
        self.fake = os.path.join(self.tmp, "fake-mail")
        with open(self.fake, "w") as f:
            f.write(textwrap.dedent(f"""\
                #!{sys.executable}
                import json, os, subprocess, sys
                r = subprocess.run([sys.executable, {FLEET_MAIL!r}, "--dry-run", *sys.argv[1:]],
                                   capture_output=True, text=True)
                subject = r.stdout.splitlines()[0] if r.returncode == 0 and r.stdout else None
                with open({self.log!r}, "a") as fh:
                    fh.write(json.dumps({{"argv": sys.argv[1:], "rc": r.returncode, "subject": subject,
                                          "stderr": r.stderr}}) + "\\n")
                fail_on = os.environ.get("FAKE_MAIL_FAIL_ON")
                if fail_on and any(fail_on in a for a in sys.argv[1:]):
                    sys.exit(1)
                sys.exit(int(os.environ.get("FAKE_MAIL_RC", "0")) or r.returncode)
                """))
        os.chmod(self.fake, 0o755)
        self.env = dict(os.environ, HOME=self.home, FLEET_MAILER=self.fake, PYTHONDONTWRITEBYTECODE="1")
        for k in ("FLEET_SUBJECT_TAG", "FLEET_SUBJECT_PREFIX", "FLEET_MAIL_ENV", "FAKE_MAIL_RC"):
            self.env.pop(k, None)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_tool(self, name, *args, **env):
        e = dict(self.env, **env)
        # stdin=DEVNULL: fleet-mail reads a body from stdin when none is given, and an inherited,
        # never-closing stdin would hang the run
        return subprocess.run([sys.executable, os.path.join(TOOLS, name), *args], stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, env=e, timeout=120)

    def mails(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            return [json.loads(l) for l in f]


class FleetMail(Sandbox):
    def fm(self, *args, **env):
        return self.run_tool("fleet-mail", *args, **env)

    def test_parts_build_the_subject(self):
        r = self.fm("--dry-run", "--kind", "Alert", "--source", "Health", "--text", "1 failing — backup")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[0], "[Fleet/Alert/Health] 1 failing — backup")

    def test_tag_from_environment(self):
        r = self.fm("--dry-run", "--kind", "Report", "--source", "Test", "--text", "hi", FLEET_SUBJECT_TAG="MyFleet")
        self.assertEqual(r.stdout.splitlines()[0], "[MyFleet/Report/Test] hi")

    def test_legacy_prefix_variable_still_works(self):
        r = self.fm("--dry-run", "--kind", "Report", "--source", "Test", "--text", "hi", FLEET_SUBJECT_PREFIX="[Old")
        self.assertEqual(r.stdout.splitlines()[0], "[Old/Report/Test] hi")

    def test_tag_from_env_file(self):
        envf = os.path.join(self.tmp, "mail.env")
        write(envf, "SUBJECT_TAG=FileTag\n")
        r = self.fm("--dry-run", "--env", envf, "--kind", "Digest", "--source", "Updates", "--text", "weekly")
        self.assertEqual(r.stdout.splitlines()[0], "[FileTag/Digest/Updates] weekly")

    def test_prebuilt_subject_in_format_is_accepted(self):
        r = self.fm("--dry-run", "--subject", "[Fleet/Report/Backup] done")
        self.assertEqual((r.returncode, r.stdout.splitlines()[0]), (0, "[Fleet/Report/Backup] done"))

    def test_free_form_subject_is_refused(self):
        r = self.fm("--dry-run", "--subject", "nightly job output")
        self.assertEqual(r.returncode, 2)
        self.assertIn("REFUSING", r.stderr)

    def test_subject_with_another_tag_is_refused(self):
        r = self.fm("--dry-run", "--subject", "[Other/Alert/Health] x")
        self.assertEqual(r.returncode, 2)

    def test_usage_errors_exit_2(self):
        cases = [("--dry-run", "--subject", "[Fleet/Alert/X] y", "--kind", "Alert", "--source", "X", "--text", "y"),
                 ("--dry-run", "--kind", "Alert", "--source", "Health"),                    # no --text
                 ("--dry-run", "--kind", "Alert", "--source", "a/b", "--text", "x"),        # / in a segment
                 ("--kind", "Alert", "--source", "Health", "--text", "x")]                  # real send, no env file
        for args in cases:
            with self.subTest(args=args):
                self.assertEqual(self.fm(*args).returncode, 2)
        self.assertEqual(self.fm("--dry-run", "--kind", "Alert", "--source", "H", "--text", "x",
                                 FLEET_SUBJECT_TAG="My/Fleet").returncode, 2)

    def test_real_send_path_builds_and_sends(self):
        """In-process, with smtplib replaced: proves the path --dry-run never reaches."""
        fm = load(FLEET_MAIL, "fleet_mail_under_test")
        sent = []

        class FakeSMTP:
            def __init__(self, *a, **k): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def ehlo(self): pass
            def starttls(self, **k): pass
            def login(self, u, p): pass
            def send_message(self, msg): sent.append(msg)

        envf = os.path.join(self.tmp, "mail.env")
        # a fake credential, assembled so it does not look like a real assignment to the leak guard
        write(envf, "\n".join(["SMTP_USERNAME=u", "SMTP_PASSWORD=" + "p", "MAIL_TO=ops"]) + "\n")
        fm.smtplib.SMTP = FakeSMTP
        rc = fm.main(["--env", envf, "--kind", "Alert", "--source", "Backup", "--text", "failed", "--body", "b"])
        self.assertEqual(rc, 0)
        self.assertEqual(sent[0]["Subject"], "[Fleet/Alert/Backup] failed")

        class BrokenSMTP(FakeSMTP):
            def login(self, u, p): raise OSError("connection refused")
        fm.smtplib.SMTP = BrokenSMTP
        self.assertEqual(fm.main(["--env", envf, "--kind", "Alert", "--source", "B", "--text", "x", "--body", "b"]), 1)


class LocalCheckBase(Sandbox):
    """Setup shared by the local-check tests (holds no tests itself)."""

    def setUp(self):
        super().setUp()
        self.flag = os.path.join(self.tmp, "beta-ok")
        self.conf = os.path.join(self.tmp, "local-checks.conf")
        self.state = os.path.join(self.tmp, "local-check.state")
        self.write_conf(["command | alpha | true", f"command | beta | test -f {self.flag}"])

    def write_conf(self, lines):
        write(self.conf, "\n".join(lines) + "\n")

    def check(self, *args, **env):
        # LOCAL_CHECK, not the name: --mutants points it at a broken copy, and these tests must then fail
        return self.run_tool(LOCAL_CHECK, "--config", self.conf, *args,
                             FLEET_LOCAL_CHECK_STATE=self.state, **env)


class LocalCheck(LocalCheckBase):
    def test_first_run_failure_mails_and_saves_state(self):
        r = self.check()
        self.assertEqual(r.returncode, 1, r.stderr)
        m = self.mails()
        self.assertEqual(len(m), 1)
        self.assertEqual(m[0]["subject"], "[Fleet/Alert/Health] 1 failing — beta")
        self.assertEqual(read_json(self.state)["states"], {"alpha": True, "beta": False})

    def test_steady_state_is_silent_and_recovery_reports(self):
        self.check()
        self.check()                                        # unchanged: no second mail
        self.assertEqual(len(self.mails()), 1)
        write(self.flag, "")                        # beta recovers
        r = self.check()
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.mails()[-1]["subject"], "[Fleet/Report/Health] all checks recovered")

    def test_failed_send_is_retried_not_forgotten(self):
        write(self.flag, "")
        self.check()                                        # all ok, no mail, state saved
        os.remove(self.flag)                                # beta breaks …
        r = self.check(FAKE_MAIL_RC="1")                    # … and the mailer is down
        self.assertEqual(r.returncode, 3)
        self.assertEqual(read_json(self.state)["states"]["beta"], True, "state must not record an unsent alert")
        r = self.check()                                    # mailer back: the alert goes out now
        self.assertEqual(self.mails()[-1]["subject"], "[Fleet/Alert/Health] 1 failing — beta")
        self.assertEqual(read_json(self.state)["states"]["beta"], False)

    def test_new_failing_check_mails_even_with_existing_state(self):
        write(self.flag, "")
        self.check()
        self.write_conf(["command | alpha | true", f"command | beta | test -f {self.flag}", "command | gamma | false"])
        self.check()
        self.assertEqual(self.mails()[-1]["subject"], "[Fleet/Alert/Health] 1 failing — gamma")

    def test_subject_names_a_new_failure_first(self):
        """The subject is cut at 60 characters: listed in config order, a new failure behind older
        ones was cut off — invisible to anyone triaging by subject."""
        olds = [f"command | old check number {i} | false" for i in range(3)]
        self.write_conf(olds + [f"command | beta | test -f {self.flag}"])
        write(self.flag, "")
        self.check()                                        # three old failures; beta ok
        os.remove(self.flag)                                # beta breaks: new, and LAST in config order
        self.check()
        self.assertIn("4 failing — beta, ", self.mails()[-1]["subject"])

    def test_solo_row_mails_alone_and_does_not_trigger_the_digest(self):
        self.write_conf(["command | alpha | true", f"command | beta | test -f {self.flag}", "solo | beta"])
        self.check()                                        # beta fails on its first run
        m = self.mails()
        self.assertEqual(len(m), 1, "one event, one mail")
        self.assertTrue(m[0]["subject"].startswith("[Fleet/Alert/Health] beta: "), m[0]["subject"])
        write(self.flag, "")
        self.check()                                        # beta recovers
        self.assertEqual(self.mails()[-1]["subject"], "[Fleet/Report/Health] beta recovered")
        self.assertEqual(len(self.mails()), 2)

    def test_a_directive_naming_no_check_is_reported(self):
        self.write_conf(["command | alpha | true", "solo | nonesuch"])
        r = self.check("--dry-run")
        self.assertIn("names no check", r.stdout)
        self.assertEqual(r.returncode, 1)

    def test_an_away_target_never_escalates(self):
        """A laptop asleep is not an outage: its unknowns carry the last state forward, however long."""
        flag = os.path.join(self.tmp, "awake")
        write(flag, "")
        self.write_conf(["command | alpha | true", f"command | laptop | test -f {flag} || exit 3", "away | laptop"])
        self.check()                                        # all ok, state saved
        os.remove(flag)                                     # the laptop goes away
        for _ in range(UNKNOWN_RUNS):
            r = self.check()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.mails(), [])
        self.assertIs(read_json(self.state)["states"]["laptop"], True)

    def test_a_failed_email_keeps_only_its_own_checks_back(self):
        """Per check: the digest went out, the solo mail did not — only the solo row is retried."""
        self.write_conf(["command | gamma | false", f"command | beta | test -f {self.flag}", "solo | beta"])
        r = self.check(FAKE_MAIL_FAIL_ON="This check mails on its own")   # only the solo mail says this
        self.assertEqual(r.returncode, 3)
        states = read_json(self.state)["states"]
        self.assertNotIn("beta", states, "an unsent alert must not be recorded as seen")
        self.assertIs(states["gamma"], False, "a sent alert is recorded")
        before = len(self.mails())
        self.check()                                        # mailer back
        again = [x["subject"] for x in self.mails()[before:]]
        self.assertEqual(len(again), 1, again)
        self.assertTrue(again[0].startswith("[Fleet/Alert/Health] beta: "), again)

    def body(self):
        return self.mails()[-1]["argv"][self.mails()[-1]["argv"].index("--body") + 1]

    def test_the_digest_body_names_a_check_failing_from_its_first_run(self):
        write(self.flag, "")
        self.check()
        self.write_conf(["command | alpha | true", f"command | beta | test -f {self.flag}", "command | gamma | false"])
        self.check()
        self.assertIn("  [FAIL] gamma (no earlier result: a new check, or the state was lost): ", self.body())

    def test_the_digest_body_lists_its_failures_first(self):
        """A long digest in config order hid its red rows among the green ones: they come first now,
        the new one ahead of the old and marked, and the full list stays below, unchanged."""
        olds = [f"command | old check number {i} | false" for i in range(3)]
        self.write_conf(olds + ["command | alpha | true", f"command | beta | test -f {self.flag}"])
        write(self.flag, "")
        self.check()                                        # three old failures; beta ok
        os.remove(self.flag)                                # beta breaks: new, and LAST in config order
        self.check()
        lines = self.body().splitlines()
        self.assertEqual(lines[0], f"Local health checks on {os.uname().nodename}: 4 failing, 1 OK.")
        top = lines.index("FAILING (4)")
        self.assertTrue(lines[top + 1].startswith("  [FAIL] beta (new): "), lines[top + 1])
        self.assertEqual([l.split("]")[1].split(":")[0].strip() for l in lines[top + 2:top + 5]],
                         [f"old check number {i}" for i in range(3)])
        self.assertFalse([l for l in lines if l.startswith("RECOVERED")], "a check that just broke is not a recovery")
        full = lines.index("ALL CHECKS (5), in config order")
        self.assertGreater(full, top + 4)
        self.assertEqual([re.sub(r"^  \[....\] ([^:]*):.*", r"\1", l) for l in lines[full + 1:]],
                         [f"old check number {i}" for i in range(3)] + ["alpha", "beta"], "every row, in config order")

    def test_the_digest_body_says_what_recovered_and_that_nothing_fails(self):
        self.check()                                        # beta fails
        write(self.flag, "")
        self.check()                                        # beta recovers
        lines = self.body().splitlines()
        self.assertEqual(lines[0], f"Local health checks on {os.uname().nodename}: 0 failing, 2 OK.")
        self.assertIn("FAILING: nothing.", lines)
        self.assertIn("RECOVERED THIS RUN: beta", lines)
        self.assertLess(lines.index("RECOVERED THIS RUN: beta"), lines.index("ALL CHECKS (2), in config order"))

    def test_the_digest_body_lists_what_could_not_be_checked(self):
        gamma_ok = os.path.join(self.tmp, "gamma-ok")
        write(gamma_ok, "")
        self.write_conf(["command | alpha | true", f"command | beta | test -f {self.flag}",
                         f"command | gamma | test -f {gamma_ok} || exit 3"])
        write(self.flag, "")
        self.check()                                        # all ok
        os.remove(gamma_ok)                                 # gamma cannot answer (carried as OK) …
        os.remove(self.flag)                                # … while beta breaks, which sends the digest
        self.check()
        lines = self.body().splitlines()
        self.assertEqual(lines[0], f"Local health checks on {os.uname().nodename}: "
                                   "1 failing, 1 could not be checked (not failing before), 1 OK.")
        i = lines.index("COULD NOT BE CHECKED, NOT FAILING BEFORE (1): not an alert")
        self.assertTrue(lines[i + 1].startswith("  [????] gamma: unknown (1/"), lines[i + 1])

    def test_a_failing_check_that_cannot_answer_stays_under_failing(self):
        """The subject counts it as failing, so the body must too: never "FAILING: nothing" under an alert."""
        gamma_ok = os.path.join(self.tmp, "gamma-ok")
        self.write_conf(["command | alpha | true", f"command | beta | test -f {self.flag}",
                         f"command | gamma | test -f {gamma_ok} && exit 1 || exit 3"])
        write(gamma_ok, "")
        write(self.flag, "")
        self.check()                                        # gamma fails; beta ok
        os.remove(gamma_ok)                                 # gamma cannot answer, still failing as last seen
        os.remove(self.flag)                                # beta breaks, which sends the digest
        self.check()
        self.assertEqual(self.mails()[-1]["subject"], "[Fleet/Alert/Health] 2 failing — beta, gamma")
        lines = self.body().splitlines()
        self.assertEqual(lines[0], f"Local health checks on {os.uname().nodename}: 2 failing, 1 OK.")
        top = lines.index("FAILING (2)")
        self.assertTrue(lines[top + 2].startswith(
            "  [????] gamma (could not be checked this run; failing when last seen): "), lines[top + 2])
        self.assertNotIn("FAILING: nothing.", lines)

    def test_an_email_sent_with_no_checks_says_so(self):
        self.write_conf([])
        self.check("--always")
        lines = self.body().splitlines()
        self.assertEqual(lines[0], f"Local health checks on {os.uname().nodename}: 0 failing, 0 OK.")
        self.assertEqual(lines[-2:], ["ALL CHECKS (0), in config order", "  (no checks configured)"])

    def test_dry_run_neither_mails_nor_saves(self):
        self.check("--dry-run")
        self.assertEqual(self.mails(), [])
        self.assertFalse(os.path.exists(self.state))


class LocalCheckStates(LocalCheckBase):
    """Three states, the unknown streak, state migration, config errors, and the new check types."""

    def dry(self):
        return self.check("--dry-run").stdout

    def test_unknown_carries_state_then_escalates(self):
        write(self.flag, "")                                           # beta ok
        gamma_ok = os.path.join(self.tmp, "gamma-ok")
        write(gamma_ok, "")
        gamma = f"command | gamma | test -f {gamma_ok} || exit 3"      # exit 3 = UNKNOWN
        self.write_conf(["command | alpha | true", f"command | beta | test -f {self.flag}", gamma])
        self.check()                                                    # all OK, state saved, no mail
        os.remove(gamma_ok)                                             # gamma now answers UNKNOWN
        for n in (1, 2, 3):
            r = self.check()
            self.assertEqual(r.returncode, 0, f"unknown run {n} must not fail")
            self.assertIs(read_json(self.state)["states"]["gamma"], True, "unknown carries the previous state")
            self.assertEqual(read_json(self.state)["unknown_streaks"]["gamma"], n)
        self.assertEqual(self.mails(), [], "no mail while merely unknown")
        r = self.check()                                                # 4th consecutive unknown
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.mails()[-1]["subject"], "[Fleet/Alert/Health] 1 failing — gamma")
        self.assertIn("could not determine state for 4 consecutive runs", self.mails()[-1]["argv"][-1])

    def test_unknown_on_first_run_is_not_an_alert(self):
        self.write_conf(["command | alpha | true", "command | delta | exit 3"])
        r = self.check()
        self.assertEqual((r.returncode, self.mails()), (0, []))
        self.assertIn("[????] delta", self.dry())

    def test_old_flat_state_is_migrated(self):
        write(self.state, json.dumps({"alpha": True, "beta": False}))   # the pre-2026-09 format
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.mails(), [], "beta was already failing: no transition, no mail")
        self.assertEqual(read_json(self.state), {"states": {"alpha": True, "beta": False}, "unknown_streaks": {}})

    def test_malformed_line_is_reported_not_skipped(self):
        self.write_conf(["command | alpha | true", "bogus | x | y", "command | half-a-line"])
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.mails()[0]["subject"], "[Fleet/Alert/Health] 2 failing — config line 2, config line 3")

    def test_hash_check(self):
        ref, inst = os.path.join(self.tmp, "ref"), os.path.join(self.tmp, "inst")
        write(ref, "v1\n")
        cases = [("v1\n", "[OK  ] h: matches its reference"), ("v0\n", "[FAIL] h: " + inst + " differs from"),
                 (None, "[FAIL] h: " + inst + " is NOT installed")]
        for content, want in cases:
            with self.subTest(content=content):
                if content is None:
                    os.remove(inst)
                else:
                    write(inst, content)
                self.write_conf([f"hash | h | {inst} | {ref}"])
                self.assertIn(want, self.dry())
        os.remove(ref)
        write(inst, "v1\n")
        self.assertIn("[FAIL] h: reference copy missing", self.dry(), "a missing reference must FAIL, not pass")

    def test_hash_check_remote(self):
        """host:path — the installed copy lives on a node the config manager doesn't manage. A fake
        `ssh` runs the tool's real remote script locally, so its quoting and branches are exercised."""
        bin_dir = os.path.join(self.tmp, "bin")
        os.makedirs(bin_dir)
        write(os.path.join(bin_dir, "ssh"), textwrap.dedent("""\
            #!/bin/sh
            [ -n "$FAKE_SSH_RC" ] && { echo "ssh: connect to host gw: Connection refused" >&2; exit "$FAKE_SSH_RC"; }
            for last; do :; done
            exec sh -c "$last"
            """))
        os.chmod(os.path.join(bin_dir, "ssh"), 0o755)
        path = bin_dir + os.pathsep + self.env["PATH"]
        ref, inst = os.path.join(self.tmp, "ref"), os.path.join(self.tmp, "in st", "relay")
        os.makedirs(os.path.dirname(inst))
        write(ref, "v1\n")
        self.write_conf([f"hash | h | gw:{inst} | {ref}"])
        dry = lambda **e: self.check("--dry-run", PATH=path, **e).stdout
        write(inst, "v1\n")
        self.assertIn("[OK  ] h: matches its reference", dry(), "a path with a space must survive the SSH quoting")
        write(inst, "v0\n")
        self.assertIn(f"[FAIL] h: gw:{inst} differs from", dry())
        out = dry(FAKE_SSH_RC="255")
        self.assertIn("[????] h:", out, "an unreachable node is UNKNOWN — never a pass, never a stale-file alarm")
        self.assertIn("could not reach gw", out)
        os.chmod(inst, 0)
        try:
            if not os.access(inst, os.R_OK):          # root reads anything; the branch only exists for others
                out = dry()
                self.assertIn("[????] h:", out)
                self.assertIn("cannot read it on gw", out)
        finally:
            os.chmod(inst, 0o644)
        os.remove(inst)
        self.assertIn(f"[FAIL] h: gw:{inst} is NOT installed", dry())
        write(os.path.join(self.home, "relay"), "v1\n")
        self.write_conf([f"hash | h | gw:~/relay | {ref}"])
        self.assertIn("[OK  ] h: matches its reference", dry(), "~/ resolves in the REMOTE home")

    def test_synclag_check(self):
        repo = os.path.join(self.tmp, "src")
        os.makedirs(os.path.join(repo, ".git"))
        self.write_conf([f"synclag | sync | {repo} | 3"])
        self.assertIn("[????] sync", self.dry(), "never fetched: UNKNOWN, not OK and not FAIL")
        fh = os.path.join(repo, ".git", "FETCH_HEAD")
        write(fh, "")
        self.assertIn("[OK  ] sync", self.dry())
        old = time.time() - 5 * 3600
        os.utime(fh, (old, old))
        self.assertIn("[FAIL] sync: last successful fetch 5.0 h ago (limit 3 h)", self.dry())


# The privacy service's log, in its real format (`log show --style compact`), with generic process numbers,
# message IDs and programs. 100 is the system-wide service, 200 the per-user one. One request is
# indirect (iCloud Drive), one is a package-manager Python prompting, one is answered in milliseconds.
TCC_LINES = """2030-01-15 10:12:25.296 Df tccd[200:1a2b3c] [com.apple.TCC:access] REQUEST: tccd_uid=501, sender_pid=50, sender_uid=0, sender_auid=-1, function=TCCAccessRequestIndirect, msgID=50.1001
2030-01-15 10:12:30.231 Df tccd[100:1a2b3d] [com.apple.TCC:access] REQUEST: tccd_uid=0, sender_pid=50, sender_uid=0, sender_auid=-1, function=TCCAccessRequest, msgID=50.1002
2030-01-15 10:12:30.232 Df tccd[100:1a2b3d] [com.apple.TCC:access] AUTHREQ_CTX: msgID=50.1002, function=TCCAccessRequest, service=kTCCServiceSystemPolicyAllFiles, preflight=yes, query=1
2030-01-15 10:12:30.241 Df tccd[100:1a2b3d] [com.apple.TCC:access] AUTHREQ_SUBJECT: msgID=50.1002, subject=/usr/libexec/some-helper,
2030-01-15 10:12:30.253 Df tccd[100:1a2b3d] [com.apple.TCC:access] REPLY: (0) function=TCCAccessRequest, msgID=50.1002
2030-01-15 10:26:27.129 Df tccd[200:1a2b3e] [com.apple.TCC:access] REQUEST: tccd_uid=501, sender_pid=50, sender_uid=0, sender_auid=-1, function=TCCAccessRequest, msgID=50.1003
2030-01-15 10:26:27.130 Df tccd[200:1a2b3e] [com.apple.TCC:access] AUTHREQ_CTX: msgID=50.1003, function=TCCAccessRequest, service=kTCCServiceSystemPolicyNetworkVolumes, preflight=no, query=1
2030-01-15 10:26:27.156 Df tccd[200:1a2b3e] [com.apple.TCC:access] AUTHREQ_PROMPTING: msgID=50.1003, service=kTCCServiceSystemPolicyNetworkVolumes, subject=Sub:{/opt/homebrew/Cellar/python@3.13/3.13.1/bin/python3.13}
2030-01-15 10:26:27.156 Df tccd[200:1a2b3e] [com.apple.TCC:access] AUTHREQ_SUBJECT: msgID=50.1003, subject=/opt/homebrew/Cellar/python@3.13/3.13.1/bin/python3.13,
2030-01-15 12:03:14.012 Df tccd[200:1a2b3e] [com.apple.TCC:access] REPLY: (501) function=TCCAccessRequest, msgID=50.1003
2030-01-15 12:03:15.995 Df tccd[200:1a2b3c] [com.apple.TCC:access] REPLY: (501) function=TCCAccessRequestIndirect, msgID=50.1001"""
SYS_UNANSWERED = ("2030-01-15 11:25:24.758 Df tccd[100:1a2b3f] [com.apple.TCC:access] REQUEST: tccd_uid=0, "
                  "sender_pid=51, sender_uid=88, sender_auid=-1, function=TCCAccessRequest, msgID=51.2001")


class PromptCheck(unittest.TestCase):
    """macOS privacy prompts nobody answers (guide 17c) — scanned from a recorded log, in-process.
    ⚠ The live path (a real prompt on a real screen) is NOT reached by these tests: prove it once on your
    own Mac with a throwaway program, as guide 17c describes."""

    def setUp(self):
        self.lc = load(os.path.join(TOOLS, "fleet-local-check"), "fleet_local_check_prompts")
        self.tmp = tempfile.mkdtemp(prefix="prompts-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.lc.PROMPT_STATE = os.path.join(self.tmp, "prompts.state")
        self.at = lambda hm: datetime.datetime.strptime("2030-01-15 " + hm, "%Y-%m-%d %H:%M")
        self.before = "\n".join(l for l in TCC_LINES.splitlines() if " 12:03:" not in l)

    def test_unanswered_requests_older_than_the_limit_are_prompts(self):
        lc = self.lc
        o, req, rep = lc.prompt_scan(self.before, {}, {"100", "200"})
        waiting = lc.prompt_waiting(o, self.at("11:00"))
        self.assertEqual(len(waiting), 2, waiting)
        self.assertIn("indirect request", waiting[0])
        self.assertIn("since 10:12", waiting[0])
        self.assertIn("python3.13 (Homebrew python@3.13 3.13.1)", waiting[1])
        self.assertIn("SystemPolicyNetworkVolumes", waiting[1])
        self.assertEqual((req, rep), (3, 1), "the request answered in milliseconds is never reported")

    def test_answered_and_young_requests_are_not_prompts(self):
        lc = self.lc
        o, _, _ = lc.prompt_scan(TCC_LINES, {}, {"100", "200"})
        self.assertEqual(lc.prompt_waiting(o, self.at("12:10")), [])
        o, _, _ = lc.prompt_scan(self.before, {}, {"100", "200"})
        young = [w for w in lc.prompt_waiting(o, self.at("10:30")) if "python" in w]
        self.assertEqual(young, [], "4 minutes old is not yet a prompt")

    def test_the_system_wide_service_is_not_tracked_by_request(self):
        lc = self.lc
        o, _, _ = lc.prompt_scan(SYS_UNANSWERED, {}, {"100", "200"})
        self.assertEqual(lc.prompt_waiting(o, self.at("11:40")), [], "it logs some requests it never answers")
        o, _, _ = lc.prompt_scan(SYS_UNANSWERED.replace("tccd_uid=0,", "tccd_uid=501,"), {}, {"100", "200"})
        self.assertEqual(len(lc.prompt_waiting(o, self.at("11:40"))), 1, "the same line per-user IS a prompt")

    def test_a_prompting_line_on_either_service_is_tracked(self):
        lc = self.lc
        line = SYS_UNANSWERED.replace("REQUEST: tccd_uid=0, sender_pid=51, sender_uid=88, sender_auid=-1, "
                                      "function=TCCAccessRequest, msgID=51.2001",
                                      "AUTHREQ_PROMPTING: msgID=51.2001, service=kTCCServiceScreenCapture, "
                                      "subject=Sub:{/Applications/Some.app}")
        o, _, _ = lc.prompt_scan(line, {}, {"100", "200"})
        self.assertEqual(len(lc.prompt_waiting(o, self.at("11:40"))), 1)

    def test_a_restarted_service_drops_its_old_requests(self):
        lc = self.lc
        o, _, _ = lc.prompt_scan(self.before, {}, {"100", "201"})         # the per-user service restarted
        self.assertEqual(lc.prompt_waiting(o, self.at("11:00")), [])

    def test_a_request_that_never_showed_a_dialog_stops_counting_after_a_day(self):
        lc = self.lc
        o, _, _ = lc.prompt_scan(self.before, {}, {"100", "200"})
        next_day = datetime.datetime(2030, 1, 16, 17, 30)                  # 31 h after both were asked
        waiting = lc.prompt_waiting(o, next_day)
        self.assertEqual(len(waiting), 1, waiting)
        self.assertIn("python3.13", waiting[0], "a request that showed a dialog counts at any age")
        stale = lc.prompt_waiting(o, next_day, stale=True)
        self.assertEqual(len(stale), 1, stale)
        self.assertIn("indirect request", stale[0])
        self.assertIn("since 2030-01-15 10:12", stale[0], "an old one shows its date")
        self.assertEqual(len(lc.prompt_waiting(o, datetime.datetime(2030, 1, 16, 9, 30))), 2, "23 h: still counted")
        lc.PROMPT_STALE_H = 10 ** 6                                          # planted: no limit
        self.assertEqual(len(lc.prompt_waiting(o, next_day)), 2, "the limit is what sets it aside")

    def test_the_row_is_ok_and_names_what_it_did_not_count(self):
        only_indirect = "\n".join(l for l in TCC_LINES.splitlines() if " 12:03:15" not in l)
        r = self.run_check(only_indirect + "\n#TCCD 0\n100\n200\n", now=datetime.datetime(2030, 1, 16, 17, 30))
        self.assertIs(r[1], True, r)
        self.assertIn("not counted: 1 request(s) over 24 h old that never showed a dialog", r[2])

    def test_a_failed_log_read_does_not_move_the_scan_position(self):
        # a window that was never read must be read next time, or a prompt raised in it is never seen
        self.run_check(self.before + "\n#TCCD 0\n100\n200\n", now=self.at("10:15"))
        r = self.run_check("log: cannot read the log store\n#TCCD 1\n100\n200\n", now=self.at("10:30"))
        self.assertIsNone(r[1], r)
        self.assertIn("cannot read the log store", r[2])
        with open(self.lc.PROMPT_STATE) as f:
            self.assertEqual(json.load(f)["prompts"]["scanned"], "2030-01-15 10:15:00")

    def run_check(self, out, rc=0, dry=False, arg="local", now=None):
        lc = self.lc
        lc.IS_MAC, lc.DRY_RUN = True, dry
        lc.sh = lambda *a, **k: (rc, out, "")
        return lc.chk_prompts("prompts", arg, now=now or self.at("11:00"))

    def test_the_check_alerts_and_keeps_its_scan_position(self):
        r = self.run_check(self.before + "\n#TCCD 0\n100\n200\n")
        self.assertIs(r[1], False, r)
        self.assertIn("2 permission prompt(s) waiting", r[2])
        with open(self.lc.PROMPT_STATE) as f:
            self.assertEqual(json.load(f)["prompts"]["scanned"], "2030-01-15 11:00:00")

    def test_a_silent_log_is_unknown_not_clean(self):
        r = self.run_check("#TCCD 0\n100\n200\n")
        self.assertIsNone(r[1], r)

    def test_an_unreachable_mac_is_unknown(self):
        r = self.run_check("", rc=255, arg="laptop")
        self.assertIsNone(r[1], r)

    def test_a_dry_run_does_not_advance_the_scan_position(self):
        self.run_check(TCC_LINES + "\n#TCCD 0\n100\n200\n", dry=True)
        self.assertFalse(os.path.exists(self.lc.PROMPT_STATE))

    def test_it_refuses_to_read_a_log_this_node_does_not_have(self):
        lc = self.lc
        lc.IS_MAC = False
        r = lc.chk_prompts("prompts", "local")
        self.assertIs(r[1], False)
        self.assertIn("not macOS", r[2])


class SettingsRegistry(unittest.TestCase):
    """The settings registry (guide § 17, "Settings the platform owns") — in-process, transport replaced."""

    def setUp(self):
        self.lc = load(os.path.join(TOOLS, "fleet-local-check"), "fleet_local_check_settings")
        self.tmp = tempfile.mkdtemp(prefix="settings-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.reg = os.path.join(self.tmp, "settings.conf")
        self.calls = []

    def registry(self, *lines):
        write(self.reg, "\n".join(lines) + "\n")

    def answer(self, by_node):
        """Transport stub: by_node[node] is a list of (output, rc) per row, emitted in the POSIX batch format,
        or a raw string (Windows output, or "" for a node that does not answer)."""
        def transport(node, command, timeout=25):
            self.calls.append((node, command))
            reply = by_node.get(node, "")
            if isinstance(reply, str):
                return (0 if reply else 255), reply, ("" if reply else "ssh: connect timed out")
            out = "".join(f"@@B {i}\n{o}\n@@E {i} {rc}\n" for i, (o, rc) in enumerate(reply))
            return 0, out, ""
        self.lc._settings_transport = transport

    def rows(self):
        return {r[0]: r for r in self.lc.chk_settings("managed settings", self.reg)}

    def test_one_round_trip_per_node_and_one_result_per_row(self):
        self.registry("local | telemetry | json-key /etc/app.json telemetry | false | 2030-01 | chosen",
                      "local | mode | ini-key /etc/app.ini mode | strict | 2030-01 | chosen",
                      "gw | ip forwarding | proc /proc/sys/net/ipv4/ip_forward | 1 | 2030-01 | gateway role")
        self.answer({"local": [('{"telemetry": false}', 0), ("mode = strict", 0)], "gw": [("1", 0)]})
        r = self.rows()
        self.assertEqual(sorted(n for n, *_ in self.calls), ["gw", "local"], "one round trip per node")
        self.assertIs(r["setting: local telemetry"][1], True)
        self.assertIs(r["setting: local mode"][1], True)
        self.assertIs(r["setting: gw ip forwarding"][1], True)
        self.assertIn("3 match, 0 differ", r["managed settings"][2])

    def test_a_value_that_is_not_there_is_drift(self):
        self.registry("local | a pref | plist-key com.example.app SomeKey | 1 | 2030-01 | chosen",
                      "local | a file | file-mode /etc/app.secret | 600 root:wheel | 2030-01 | secret",
                      "local | old pref | plist-key com.example.gone Key | 1 | 2030-01 | chosen")
        self.answer({"local": [("Error: Could not find key 'SomeKey' in domain 'com.example.app'.", 1),
                               ("stat: /etc/app.secret: stat: No such file or directory", 1),
                               ("Error: Domain 'com.example.gone' not found.", 1)]})
        r = self.rows()
        for name in ("setting: local a pref", "setting: local a file", "setting: local old pref"):
            self.assertIs(r[name][1], False, r[name])
            self.assertIn("found absent", r[name][2])

    def test_a_read_that_cannot_answer_is_unknown_not_drift(self):
        self.registry("local | bad json | json-key /etc/app.json telemetry | false | 2030-01 | chosen",
                      "local | not an object | json-key /etc/list.json telemetry | false | 2030-01 | chosen",
                      "local | unreadable | ini-key /etc/app.ini mode | strict | 2030-01 | chosen",
                      "away | anything | proc /proc/sys/net/ipv4/ip_forward | 1 | 2030-01 | chosen")
        self.answer({"local": [("not json", 0), ("[1, 2]", 0), ("cat: /etc/app.ini: Permission denied", 1)],
                     "away": ""})
        r = self.rows()
        self.assertIsNone(r["setting: local bad json"][1])
        self.assertIsNone(r["setting: local not an object"][1])
        self.assertIsNone(r["setting: local unreadable"][1])
        self.assertIsNone(r["setting: away anything"][1], "a node that does not answer is UNKNOWN")

    def test_a_key_or_file_removed_is_drift(self):
        # the template's promise: "a value that is not there at all is DRIFT" — an app update that deletes
        # the key you set puts the app back on its default, which is what the row exists to catch
        self.registry("local | telemetry | json-key /etc/app.json telemetry | false | 2030-01 | chosen",
                      "local | mode | ini-key /etc/app.ini mode | strict | 2030-01 | chosen",
                      "local | gone | json-key /etc/gone.json telemetry | false | 2030-01 | chosen",
                      "local | gone ini | ini-key /etc/gone.ini mode | strict | 2030-01 | chosen",
                      "local | operator | tailscale-pref OperatorUser | admin | 2030-01 | chosen")
        # Tailscale leaves a pref out when it is unset (8 are `omitempty` in 1.106's ipn/prefs.go): a cleared
        # one disappears, and that is drift too
        self.answer({"local": [('{"other": 1}', 0), ("other = x", 0),
                               ("cat: /etc/gone.json: No such file or directory", 1),
                               ("cat: /etc/gone.ini: No such file or directory", 1),
                               ('{"WantRunning": true}', 0)]})
        r = self.rows()
        for name in ("telemetry", "mode", "gone", "gone ini", "operator"):
            self.assertIs(r["setting: local " + name][1], False, r["setting: local " + name])
            self.assertIn("found absent", r["setting: local " + name][2])

    def test_a_registry_value_never_reaches_a_shell_unchecked(self):
        self.registry("local | inject 1 | unit-enabled foo;rm | x | 2030-01 | t",
                      "local | inject 2 | json-key /etc/a.json $(id) | x | 2030-01 | t",
                      "local | relative | json-key app.json key | x | 2030-01 | t",
                      "local | escape | file-mode /etc/../etc/shadow | x | 2030-01 | t",
                      "bad;host | via node | proc /proc/sys/x | 1 | 2030-01 | t",
                      "local | unknown | rm-rf / | x | 2030-01 | t")
        self.answer({"local": []})
        r = self.rows()
        for name in ("setting: local inject 1", "setting: local inject 2", "setting: local relative",
                     "setting: local escape", "setting: bad;host via node", "setting: local unknown"):
            self.assertIs(r[name][1], False, r[name])
        self.assertEqual(self.calls, [], "no row was valid, so nothing may have run")

    def test_malformed_lines_are_reported(self):
        self.registry("local | too few | proc /proc/sys/x")
        r = self.rows()
        self.assertIs(r["setting: registry line 1"][1], False)
        self.assertIs(r["managed settings"][1], False, "a registry with no valid rows checks nothing — say so")

    def test_windows_rows_go_in_one_powershell_batch(self):
        self.registry("win | update service | service-start wuauserv | 4 | 2030-01 | updates off",
                      "win | update policy | reg-value HKLM:\\SOFTWARE\\Policies\\Example NoAutoUpdate | 1 | 2030-01 | t",
                      "win | broken | service-start NoSuchService | 4 | 2030-01 | t")
        self.answer({"win": "@@0=4\r\n@@1=@ABSENT\r\n@@2!Cannot find path\r\n"})
        r = self.rows()
        self.assertEqual(len(self.calls), 1)
        node, cmd = self.calls[0]
        self.assertTrue(cmd.startswith("powershell -NoProfile -NonInteractive -EncodedCommand "), cmd[:60])
        script = base64.b64decode(cmd.split()[-1]).decode("utf-16-le")
        self.assertIn("fsSvc 'wuauserv'", script)
        self.assertNotRegex(script, r"function [A-Za-z]{1,2}\(", "short helper names collide with PowerShell aliases")
        self.assertIs(r["setting: win update service"][1], True)
        self.assertIs(r["setting: win update policy"][1], False)
        self.assertIsNone(r["setting: win broken"][1])

    def test_a_windows_batch_too_long_for_one_command_line_is_unknown(self):
        self.registry(*[f"win | s{i} | service-start Service{i} | 4 | 2030-01 | t" for i in range(200)])
        self.answer({"win": "@@0=4\r\n"})
        r = self.rows()
        self.assertIsNone(r["setting: win s0"][1])
        self.assertIn("split the registry", r["setting: win s0"][2])
        self.assertEqual(self.calls, [])

    def test_a_node_mixing_windows_and_posix_readers_is_refused(self):
        self.registry("mixed | a | service-start wuauserv | 4 | 2030-01 | t",
                      "mixed | b | proc /proc/sys/x | 1 | 2030-01 | t")
        self.answer({})
        r = self.rows()
        self.assertIs(r["setting: mixed a"][1], False)
        self.assertIn("mixes", r["setting: mixed a"][2])


class SettingsRegistryLive(LocalCheckBase):
    def test_the_posix_batch_reads_real_files_through_a_real_shell(self):
        app = os.path.join(self.tmp, "app.json")
        write(app, '{"telemetry": false}')
        os.chmod(app, 0o600)
        import grp, pwd
        st = os.stat(app)        # the file's REAL owner:group — on macOS a new file takes its folder's group
        owner = f"{pwd.getpwuid(st.st_uid).pw_name}:{grp.getgrgid(st.st_gid).gr_name}"
        reg = os.path.join(self.tmp, "settings.conf")
        write(reg, f"local | telemetry | json-key {app} telemetry | false | 2030-01 | chosen\n"
                   f"local | secret mode | file-mode {app} | 600 {owner} | 2030-01 | secret\n")
        self.write_conf([f"settings | managed settings | {reg}"])
        out = self.check("--dry-run").stdout
        self.assertIn("[OK  ] setting: local telemetry: false", out)
        self.assertIn("[OK  ] setting: local secret mode: 600", out)


UNKNOWN_RUNS = 6     # past the escalation streak (4), so an away target's never-escalating is real


class LocalCheckProbes(unittest.TestCase):
    """The probes' three-way classification, in-process with the system calls replaced."""

    def setUp(self):
        self.lc = load(os.path.join(TOOLS, "fleet-local-check"), "fleet_local_check_under_test")
        self.lc.RETRY_PAUSE = 0
        self.real_sh = self.lc.sh

    def test_mount(self):
        lc = self.lc
        lc._ismount = lambda p: True
        lc.sh = lambda *a, **k: (124, "", "timed out")
        self.assertIsNone(lc.chk_mount("m", "/mnt/x")[1], "an unreadable table is UNKNOWN, never an unmount")
        lc.sh = lambda *a, **k: (0, "server:/share on /mnt/x (nfs)", "")
        self.assertIs(lc.chk_mount("m", "/mnt/x")[1], True)
        calls = []
        lc._ismount = lambda p: calls.append(p) or False
        r = lc.chk_mount("m", "/mnt/x")
        self.assertIs(r[1], False)
        self.assertEqual(len(calls), lc.MOUNT_RETRIES, "an unmount is confirmed over several attempts")
        lc._ismount = lambda p: None
        self.assertIsNone(lc.chk_mount("m", "/mnt/x")[1], "a mount point that did not answer is UNKNOWN")

    def test_a_mount_point_matches_whole_with_or_without_a_trailing_slash(self):
        lc = self.lc
        lc._ismount = lambda p: True
        table = "server:/share on /mnt/x (nfs, nodev)\n/dev/sda1 on / type ext4 (rw)\n"
        lc.sh = lambda *a, **k: (0, table, "")
        self.assertIs(lc.chk_mount("m", "/mnt/x/")[1], True, "a trailing slash is the same mount point")
        self.assertIs(lc.chk_mount("m", "/")[1], True, "the Linux table format")
        lc.sh = lambda *a, **k: (0, "server:/share on /mnt/x2 (nfs)\n", "")
        self.assertIs(lc.chk_mount("m", "/mnt/x")[1], False, "only the whole mount point matches")
        calls = []
        lc.sh = lambda args, **k: calls.append(args) or (0, "/mnt/x\n", "")
        with mock.patch("shutil.which", lambda name: None):               # no `mount`: findmnt's table
            self.assertIs(lc.chk_mount("m", "/mnt/x/")[1], True)
        self.assertEqual(calls[0][0], "findmnt", calls)

    def test_mount_point_is_probed_in_a_child_with_a_time_limit(self):
        """os.path.ismount() stats the mount point; on a dead network server that blocks. In-process it
        would freeze every later check, so it runs in a child process that the time limit can kill."""
        lc = self.lc
        seen = []
        lc.sh = lambda args, *a, **k: seen.append((args, k)) or (124, "", "timed out")
        self.assertIsNone(lc._ismount("/mnt/x"))
        self.assertEqual(seen[0][0][0], sys.executable, "a child process, not this one")
        self.assertIn("timeout", seen[0][1])
        lc.sh = self.real_sh
        self.assertIs(lc._ismount("/"), True)
        self.assertIs(lc._ismount(os.path.join(tempfile.gettempdir(), "no-such-mount-point")), False)

    def test_a_check_may_return_several_rows(self):
        lc = self.lc
        lc.DISPATCH["registry"] = lambda name, arg: [(f"{name}: a", True, "ok"), (f"{name}: b", False, "drifted")]
        results, origin = lc.collect([("registry", "settings", "x"), ("command", "plain", "true")])
        self.assertEqual([r[0] for r in results], ["settings: a", "settings: b", "plain"])
        self.assertEqual(origin["settings: b"], "settings", "each row knows the check it came from")

    def test_synclag_on_another_node(self):
        """Read over SSH by that node's own clock; a node that cannot be reached is UNKNOWN."""
        lc = self.lc
        now = 1_800_000_000
        cases = [
            ((0, f"#MTIME {now - 3600}\n#NOW {now}\n", ""), "", 2, True),
            ((0, f"#MTIME {now - 3 * 3600}\n#NOW {now}\n", ""), "", 2, False),
            ((0, f"#MTIME \n#NOW {now}\n", ""), "", 2, None),                       # never fetched
            ((255, "", "ssh: connect to host lap: Operation timed out"), "", 2, None),
            ((0, f"#MTIME {now - 60}\n#NOW {now}\n#LAUNCHD\n\tlast exit code = 0\n", ""), "sync", 2, True),
            ((0, f"#MTIME {now - 60}\n#NOW {now}\n#LAUNCHD\n\tlast exit code = 1\n", ""), "sync", 2, False),
            ((113, f"#MTIME {now - 60}\n#NOW {now}\n#LAUNCHD\nCould not find service \"sync\"\n", ""), "sync", 2, False),
            ((0, f"#MTIME {now - 60}\n#NOW {now}\n#SYSTEMD\nLoadState=loaded\nResult=success\nExecMainStatus=0\n", ""), "sync.service", 2, True),
            ((0, f"#MTIME {now - 60}\n#NOW {now}\n#SYSTEMD\nLoadState=not-found\nResult=success\nExecMainStatus=0\n", ""), "sync.service", 2, False),
        ]
        for ret, job, hours, want in cases:
            with self.subTest(out=ret[1][:60], job=job):
                seen = []
                lc.sh = lambda args, *a, ret=ret, **k: seen.append(args) or ret
                arg = f"lap:~/repo | {hours}" + (f" | {job}" if job else "")
                self.assertIs(lc.chk_synclag("sync", arg)[1], want)
                self.assertEqual(seen[0][0], "ssh")

    def test_synclag_job(self):
        """A fresh fetch is not an applied sync: the named job's last run must have succeeded.
        Outputs are the real formats (launchctl print on macOS; systemctl show, systemd 257)."""
        lc = self.lc
        tmp = tempfile.mkdtemp(prefix="synclag-")
        self.addCleanup(shutil.rmtree, tmp, True)
        os.makedirs(os.path.join(tmp, ".git"))
        write(os.path.join(tmp, ".git", "FETCH_HEAD"), "")
        lc.IS_MAC = True
        for rc, out, err, want in [
                (0, "\tstate = not running\n\texit timeout = 5\n\tlast exit code = 0\n", "", True),
                (0, "\texit timeout = 5\n\tlast exit code = 1\n", "", False),
                (0, "\tlast exit code = (never exited)\n", "", True),
                (113, "", 'Could not find service "sync" in domain for user gui: 501', False),
                (124, "", "timed out", None),
                (0, "\texit timeout = 5\n", "", None)]:        # no last-exit line: can't tell
            with self.subTest(mac=out or err):
                lc.sh = lambda *a, rc=rc, out=out, err=err, **k: (rc, out, err)
                self.assertIs(lc.chk_synclag("s", f"{tmp} | 3 | sync")[1], want)
        lc.sh = lambda *a, **k: (0, "\tlast exit code = 1\n", "")
        self.assertIn("a fresh fetch does not mean it applied", lc.chk_synclag("s", f"{tmp} | 3 | sync")[2])
        lc.IS_MAC = False
        for out, want in [("LoadState=loaded\nResult=success\nExecMainStatus=0", True),
                          ("LoadState=loaded\nResult=exit-code\nExecMainStatus=1", False),
                          ("LoadState=not-found\nResult=success\nExecMainStatus=0", False),  # measured trap
                          ("LoadState=loaded\nResult=timeout\nExecMainStatus=0", False),
                          # SuccessExitStatus=1 declared: systemd's verdict wins over the raw code
                          ("LoadState=loaded\nResult=success\nExecMainStatus=1", True)]:
            with self.subTest(linux=out):
                lc.sh = lambda *a, out=out, **k: (0, out, "")
                self.assertIs(lc.chk_synclag("s", f"{tmp} | 3 | sync.service")[1], want)
        lc.sh = lambda *a, **k: (124, "", "timed out")
        self.assertIsNone(lc.chk_synclag("s", f"{tmp} | 3 | sync.service")[1])
        calls = []
        lc.sh = lambda *a, **k: calls.append(a) or (0, "LoadState=loaded\nResult=success\nExecMainStatus=0", "")
        self.assertIs(lc.chk_synclag("s", f"{tmp} | 3")[1], True)
        self.assertEqual(calls, [], "without a job named, synclag reads only the fetch")
        old = time.time() - 5 * 3600
        os.utime(os.path.join(tmp, ".git", "FETCH_HEAD"), (old, old))
        self.assertIs(lc.chk_synclag("s", f"{tmp} | 3 | sync.service")[1], False, "a stale fetch fails even if the job is fine")
        lc.sh = lambda *a, **k: (0, "LoadState=loaded\nResult=exit-code\nExecMainStatus=1", "")
        self.assertIs(lc.chk_synclag("s", f"{tmp}/nope | 3 | sync.service")[1], False,
                      "an unreadable fetch plus a failed job is a failure, not unknown")

    def test_hash_remote_form(self):
        lc = self.lc
        for arg, remote in [("gw:/usr/local/lib/x", True), ("user@gw:~/x", True), ("gw.lan:/x", True),
                            ("C:/tools/x", False), ("/usr/local/lib/x", False), ("~/x", False),
                            ("gw:relative", False)]:
            with self.subTest(arg=arg):
                self.assertIs(bool(lc.REMOTE_PATH.match(arg)), remote)

    def test_http(self):
        lc = self.lc
        for rc, out, want in [(0, "200", True), (0, "503", False), (7, "000", False), (28, "000", None), (124, "", None)]:
            with self.subTest(rc=rc, out=out):
                lc.sh = lambda *a, rc=rc, out=out, **k: (rc, out, "")
                self.assertIs(lc.chk_http("h", "https://example.invalid/")[1], want)

    def test_service(self):
        lc = self.lc
        lc.IS_MAC = True
        for rc, out, err, want in [(0, "state = running", "", True), (0, "state = waiting", "", False),
                                   (113, "", "Could not find service", False), (124, "", "timed out", None),
                                   (1, "", "", None)]:
            with self.subTest(rc=rc, err=err):
                lc.sh = lambda *a, rc=rc, out=out, err=err, **k: (rc, out, err)
                self.assertIs(lc.chk_service("s", "com.example.x")[1], want)
        lc.IS_MAC = False
        for rc, out, want in [(0, "active", True), (3, "inactive", False), (124, "", None)]:
            with self.subTest(linux=out):
                lc.sh = lambda *a, rc=rc, out=out, **k: (rc, out, "")
                self.assertIs(lc.chk_service("s", "x.service")[1], want)


class InstallAudit(Sandbox):
    def audit(self, *args, **env):
        conf = os.path.join(self.tmp, "fleet-nodes.conf")
        write(conf, "# no nodes\n")
        state = os.path.join(self.tmp, "install-audit.state")
        return self.run_tool("fleet-install-audit", "--config", conf, *args,
                             FLEET_INSTALL_AUDIT_STATE=state, **env), state

    def test_send_path_uses_parts(self):
        r, state = self.audit("--always")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.mails()[0]["subject"], "[Fleet/Report/Installs] audit all clear")
        self.assertTrue(os.path.exists(state))

    def test_failed_send_keeps_no_state(self):
        r, state = self.audit("--always", FAKE_MAIL_RC="1")
        self.assertEqual(r.returncode, 3)
        self.assertFalse(os.path.exists(state))

    def test_malformed_node_line_is_reported_not_skipped(self):
        conf = os.path.join(self.tmp, "fleet-nodes.conf")
        write(conf, "# nodes\nbox | local\n | local | macos\n")
        state = os.path.join(self.tmp, "install-audit.state")
        r = self.run_tool("fleet-install-audit", "--config", conf, "--always",
                          FLEET_INSTALL_AUDIT_STATE=state)
        self.assertEqual(r.returncode, 1, r.stderr)
        m = self.mails()[0]
        self.assertTrue(m["subject"].startswith("[Fleet/Alert/Installs] "), m["subject"])
        body = m["argv"][m["argv"].index("--body") + 1]
        self.assertIn("line 2: 'box | local'", body)          # too few fields
        self.assertIn("line 3: '| local | macos'", body)      # a blank field

    def fake_ssh(self, script):
        """A fake `ssh` first on PATH: `script` is the shell body; "$cmd" is the remote command."""
        fakebin = os.path.join(self.tmp, "fakebin")
        os.makedirs(fakebin, exist_ok=True)
        write(os.path.join(fakebin, "ssh"), "#!/bin/sh\nfor a; do cmd=$a; done\n" + script + "\n")
        os.chmod(os.path.join(fakebin, "ssh"), 0o755)
        return fakebin + os.pathsep + self.env["PATH"]

    def test_remote_and_local_nodes_are_audited_in_a_login_shell(self):
        # sshd's bare PATH (/usr/bin:/bin:/usr/sbin:/sbin) holds only system folders, so a shadow — two
        # USER methods — could never be seen; and `sh -lc` on a Mac never reads the file that puts
        # Homebrew on the PATH
        fia = load(os.path.join(TOOLS, "fleet-install-audit"), "fleet_install_audit_shell")
        calls = []
        fia.subprocess = mock.Mock(run=lambda argv, **kw: calls.append(argv) or subprocess.CompletedProcess(
            argv, 0, '{"path_dups": [], "shadows": []}', ""))
        for target, os_ in (("mac-host", "macos"), ("pi-host", "linux"), ("local", "macos")):
            self.assertNotIn("error", fia.audit_node({"name": "n", "target": target, "os": os_}))
        self.assertEqual(calls[0], fia.SSH + ["mac-host", "zsh -lc 'python3 -'"])
        self.assertEqual(calls[1], fia.SSH + ["pi-host", "bash -lc 'python3 -'"])
        self.assertEqual(calls[2], ["zsh", "-lc", "python3 -"])

    def test_a_windows_node_is_not_supported_rather_than_unreachable(self):
        conf = os.path.join(self.tmp, "fleet-nodes.conf")
        write(conf, "pc | pc-host | windows | winget\n")
        called = os.path.join(self.tmp, "ssh-called")
        path = self.fake_ssh('echo "$cmd" >> "%s"; exit 255' % called)
        r = self.run_tool("fleet-install-audit", "--config", conf, "--dry-run", PATH=path,
                          FLEET_INSTALL_AUDIT_STATE=os.path.join(self.tmp, "s.state"))
        self.assertIn("not supported", r.stdout)
        self.assertNotIn("unreachable", r.stdout)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(os.path.exists(called), "a Windows node is not even contacted")

    def test_a_node_whose_probe_hangs_is_unreachable_not_a_crash(self):
        fia = load(os.path.join(TOOLS, "fleet-install-audit"), "fleet_install_audit_hang")

        def hang(argv, **kw):
            raise subprocess.TimeoutExpired(argv, kw.get("timeout"))
        with mock.patch.object(fia.subprocess, "run", hang):
            self.assertFalse(fia.reachable({"name": "n", "target": "lap-host", "os": "macos"}))

    def test_an_unreachable_node_keeps_its_conflicts_and_nothing_is_mailed(self):
        conf = os.path.join(self.tmp, "fleet-nodes.conf")
        write(conf, "laptop | lap-host | macos | brew\n")
        state = os.path.join(self.tmp, "install-audit.state")
        write(state, '["laptop:git"]')
        path = self.fake_ssh("exit 255")                              # asleep
        r = self.run_tool("fleet-install-audit", "--config", conf, PATH=path, FLEET_INSTALL_AUDIT_STATE=state)
        self.assertEqual(self.mails(), [], "an asleep laptop is not 'audit all clear'")
        self.assertEqual(read_json(state), ["laptop:git"], "its conflict is not forgotten")
        self.assertEqual(r.returncode, 1, r.stderr)
        r = self.run_tool("fleet-install-audit", "--config", conf, "--dry-run", PATH=path,
                          FLEET_INSTALL_AUDIT_STATE=state)
        self.assertIn("carried over", r.stdout)
        self.assertIn("laptop:git", r.stdout)

    def test_the_node_audit_never_lets_homebrew_refresh(self):
        # Homebrew's own source (7.0, Library/Homebrew/brew.rb and api.rb): every Ruby command downloads its
        # package data first when the copy is over 7 days old, unless HOMEBREW_NO_AUTO_UPDATE is set
        fia = load(os.path.join(TOOLS, "fleet-install-audit"), "fleet_install_audit_brew")
        empty = os.path.join(self.tmp, "empty-path")
        os.makedirs(empty)
        real_exists, seen = os.path.exists, []

        def fake_run(argv, **kw):
            seen.append((argv[1], (kw.get("env") or os.environ).get("HOMEBREW_NO_AUTO_UPDATE")))
            return subprocess.CompletedProcess(argv, 0, "some-cask\n" if argv[1] == "list" else "", "")

        with mock.patch.dict(os.environ, {"PATH": empty}), mock.patch("subprocess.run", fake_run), \
                mock.patch("os.path.exists", lambda p: p == "/opt/homebrew/bin/brew" or real_exists(p)), \
                contextlib.redirect_stdout(io.StringIO()):
            os.environ.pop("HOMEBREW_NO_AUTO_UPDATE", None)
            exec(fia.NODE_AUDIT, {"__name__": "node_audit"})
        self.assertEqual(sorted({c for c, _ in seen}), ["doctor", "info", "list"], seen)
        self.assertEqual({v for _, v in seen}, {"1"}, seen)


class BootstrapMonitoring(Sandbox):
    """bootstrap-monitoring.sh --with-timer, run whole in a throwaway $HOME with a fake launchctl (and a fake
    uname, so the macOS branch runs on any CI)."""

    def bootstrap(self, launchctl, option="--with-timer"):
        fakebin = os.path.join(self.tmp, "fakebin")
        os.makedirs(fakebin, exist_ok=True)
        write(os.path.join(fakebin, "uname"), "#!/bin/sh\necho Darwin\n")
        write(os.path.join(fakebin, "launchctl"), "#!/bin/sh\n" + launchctl + "\n")
        for f in ("uname", "launchctl"):
            os.chmod(os.path.join(fakebin, f), 0o755)
        env = dict(self.env, PATH=fakebin + os.pathsep + self.env["PATH"])
        p = subprocess.run(["bash", os.path.join(TOOLS, "bootstrap-monitoring.sh"), *([option] if option else [])],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, timeout=60)
        return p.returncode, p.stdout + p.stderr

    def test_a_failed_load_is_reported_not_called_already_loaded(self):
        rc, out = self.bootstrap('case "$1" in print) exit 113 ;; bootstrap) '
                                 'echo "Bootstrap failed: 5: Input/output error" >&2; exit 5 ;; esac')
        self.assertEqual(out.count("NOT loaded"), 4, out)
        self.assertIn("Input/output error", out)
        self.assertNotIn("already loaded", out)
        self.assertNotEqual(rc, 0, "a job that did not load must not end in success")

    def test_a_loaded_job_is_already_loaded_and_a_new_one_loads(self):
        rc, out = self.bootstrap('[ "$1" = print ] && exit 0; exit 9')          # every job already loaded
        self.assertEqual((rc, out.count("already loaded")), (0, 4), out)
        rc, out = self.bootstrap('[ "$1" = print ] && exit 113; exit 0')        # none loaded yet: all load
        self.assertEqual((rc, out.count("timer: "), out.count("already loaded")), (0, 4, 0), out)

    def into_repo(self, *args, uname="Darwin", files=((".chezmoiroot", "home\n"),), have=("brew", "npm")):
        repo, fakebin = os.path.join(self.tmp, "my-sre"), os.path.join(self.tmp, "only")
        os.makedirs(fakebin, exist_ok=True)
        subprocess.run(["git", "init", "-q", repo], check=True, env=self.env)
        for f, text in files:
            write(os.path.join(repo, f), text)
        # a PATH of the script's own needs and the named package managers, whatever this computer has
        for t in ("bash", "sh", "sed", "dirname", "mkdir", "install", "head", "cat", "chmod", "ls"):
            if not os.path.lexists(os.path.join(fakebin, t)):
                os.symlink(shutil.which(t), os.path.join(fakebin, t))
        for t in have:
            write(os.path.join(fakebin, t), "#!/bin/sh\nexit 0\n")
        write(os.path.join(fakebin, "uname"), f"#!/bin/sh\necho {uname}\n")
        for t in (*have, "uname"):
            os.chmod(os.path.join(fakebin, t), 0o755)
        p = subprocess.run([shutil.which("bash"), os.path.join(TOOLS, "bootstrap-monitoring.sh"), "--repo", repo, *args],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, env=dict(self.env, PATH=fakebin), timeout=60)
        return repo, p

    def rows(self, repo, conf):
        with open(os.path.join(repo, "home/dot_config/fleet-monitoring", conf)) as f:
            return [l.strip() for l in f if l.strip() and not l.startswith("#")]

    def test_into_a_repo_it_writes_there_and_nowhere_else(self):
        repo, p = self.into_repo("--role", "laptop")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(os.listdir(self.home), [], "nothing is installed on this computer")
        tools = sorted(os.listdir(os.path.join(repo, "home/dot_local/bin")))
        self.assertEqual(tools, ["executable_fleet-" + t for t in ("backup", "container-check", "install-audit", "local-check",
                                                                    "mail", "update-check")])
        self.assertFalse(any("mail.env" in f for _, _, fs in os.walk(os.path.join(repo, "home")) for f in fs),
                         "a file that will hold a password never goes into a repo")
        self.assertEqual(self.rows(repo, "fleet-nodes.conf"), ["laptop | local | macos | brew,softwareupdate,npm"])

    def test_every_example_row_is_off(self):
        repo, _ = self.into_repo()
        for conf in ("fleet-binaries.conf", "fleet-update-decisions.conf", "fleet-composes.conf", "managed-settings.conf"):
            self.assertEqual(self.rows(repo, conf), [], conf)
        self.assertEqual([r.split("|")[1].strip() for r in self.rows(repo, "local-checks.conf")], ["disk space"])
        self.assertEqual({r.split("|")[0].strip() for r in self.rows(repo, "fleet-backup.conf")}, {"keep", "exclude"})
        r = subprocess.run([sys.executable, os.path.join(repo, "home/dot_local/bin/executable_fleet-local-check"), "--dry-run",
                            "--config", os.path.join(repo, "home/dot_config/fleet-monitoring/local-checks.conf")],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, env=self.env, timeout=60)
        self.assertRegex(r.stdout, r"\[(OK  |FAIL)\] disk space: (ok|exit 1 — \d+% full)")    # an answer, not "could not tell"

    def test_this_computers_row_says_what_is_here(self):
        for uname, have, row in (("Linux", ("apt-get", "uv"), "always-on | local | linux | apt,uvtool"),
                                 ("Linux", (), "always-on | local | linux | not-audited"),
                                 ("Darwin", (), "always-on | local | macos | softwareupdate")):
            repo, p = self.into_repo(uname=uname, have=have)
            self.assertEqual(self.rows(repo, "fleet-nodes.conf"), [row], p.stderr)
            shutil.rmtree(repo)
            shutil.rmtree(os.path.join(self.tmp, "only"))

    def test_a_folder_closed_to_others_is_not_opened_by_the_first_apply(self):
        os.makedirs(os.path.join(self.home, ".config"), 0o700)
        os.makedirs(os.path.join(self.home, ".local", "bin"), 0o755)
        repo, p = self.into_repo()
        self.assertEqual(sorted(os.listdir(os.path.join(repo, "home"))), ["dot_local", "private_dot_config"], p.stderr)
        shutil.rmtree(repo)
        # chezmoi stops on two source folders for one real folder, so a folder the repo has is used as it is
        os.makedirs(os.path.join(self.tmp, "my-sre", "home", "dot_config", "git"))
        repo, p = self.into_repo()
        self.assertEqual(sorted(os.listdir(os.path.join(repo, "home"))), ["dot_config", "dot_local"], p.stderr)

    def test_into_a_repo_it_keeps_what_is_there(self):
        repo, _ = self.into_repo()
        mine = [os.path.join(repo, "home/dot_local/bin/executable_fleet-mail"),
                os.path.join(repo, "home/dot_config/fleet-monitoring/fleet-nodes.conf")]
        for f in mine:
            write(f, "mine\n")
        self.assertEqual(self.into_repo()[1].returncode, 0)
        for f in mine:
            with open(f) as fh:
                self.assertEqual(fh.read(), "mine\n")

    def test_what_it_will_not_do_to_a_repo(self):
        for args, files, why in (((), (), "no .chezmoiroot saying home"), (("--with-timer",), None, "writes files only"),
                                 (("--role", "my laptop"), None, "use letters"), (("--repo",), None, "needs a value")):
            repo, p = self.into_repo(*args, **({} if files is None else {"files": files}))
            self.assertEqual((p.returncode, why in p.stderr), (2, True), p.stderr)
            self.assertFalse(os.path.exists(os.path.join(repo, "home")))
            shutil.rmtree(repo)

    def test_timers_only_installs_nothing_and_needs_the_tools(self):
        load_all = '[ "$1" = print ] && exit 113; exit 0'
        rc, out = self.bootstrap(load_all, "--timers-only")
        self.assertEqual(rc, 2, out)
        self.assertIn("apply your repo first", out)
        self.assertFalse(os.path.exists(os.path.join(self.home, ".local")))
        self.bootstrap(load_all, None)                                       # the tools, no timers
        tool = os.path.join(self.home, ".local/bin/fleet-update-check")
        write(tool, "mine\n")
        rc, out = self.bootstrap(load_all, "--timers-only")
        self.assertEqual((rc, out.count("timer: ")), (0, 4), out)
        self.assertIn("fleet-backup is not scheduled", out)
        with open(tool) as f:
            self.assertEqual(f.read(), "mine\n", "--timers-only replaces no tool")
        with open(os.path.join(self.home, ".config/fleet-monitoring/fleet-backup.conf"), "a") as f:
            f.write("include | ~/Documents\n")
        rc, out = self.bootstrap(load_all, "--timers-only")
        self.assertEqual((rc, out.count("timer: ")), (0, 5), out)
        self.assertTrue(os.path.exists(os.path.join(self.home, "Library/LaunchAgents/com.example.fleet-backup.plist")))
        self.assertIn("run the backup once from its timer NOW", out)


class UpdateCheck(Sandbox):
    def test_digest_send_path_uses_parts(self):
        conf = os.path.join(self.tmp, "fleet-nodes.conf")
        write(conf, "# no nodes\n")
        r = self.run_tool("fleet-update-check", "--config", conf, "--always")
        self.assertEqual(r.returncode, 0, r.stderr)
        subj = self.mails()[0]["subject"]
        self.assertTrue(subj.startswith("[Fleet/Digest/Updates] "), subj)
        r = self.run_tool("fleet-update-check", "--config", conf, "--always", FAKE_MAIL_RC="1")
        self.assertEqual(r.returncode, 1)

    def test_a_missing_config_is_a_config_error_not_a_failed_send(self):
        # its docstring: 1 = the email failed to send · 2 = config error
        r = self.run_tool("fleet-update-check", "--config", os.path.join(self.tmp, "nope.conf"), "--dry-run")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("node config not found", r.stderr)



WINGET_FIXTURE = """   -    \\    |
Failed in attempting to update the source: winget
Name                 Id                      Version   Available Source
-----------------------------------------------------------------------
Some Editor          Vendor.SomeEditor       1.2.0     1.3.1     winget
Runtime Pack         Vendor.Runtime.8        8.0.1     8.0.4     winget
2 upgrades available.
"""


# Homebrew 7's stderr when a tap is untrusted — its real wording, with the tap names generalised
BREW_UNTRUSTED = """Warning: The following taps are not trusted:
  example/tools
  another/tap

Homebrew is currently ignoring formulae, casks and commands
from these taps because tap trust is required.
"""


class UpdateCheckRegistry(unittest.TestCase):
    """Coverage statuses, registries and parsers — in-process, the SSH layer replaced."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fleet-uc-test-")
        self.uc = load(UPDATE_CHECK, "fleet_update_check_under_test")
        self.uc.DECISIONS_CONF = os.path.join(self.tmp, "no-decisions.conf")      # never this computer's own
        self.uc.UPDATE_STATE = os.path.join(self.tmp, "updates.state")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def node(self, methods, os_="linux", role="gateway"):
        return {"role": role, "target": "gw", "os": os_, "methods": methods}

    def test_reachability_is_echo_ok(self):
        uc = self.uc
        uc.sh = lambda *a, **k: (0, "ok", "")
        self.assertTrue(uc.reachable(self.node([])))
        uc.sh = lambda *a, **k: (0, "", "")                   # connected, but no answer to `echo ok`
        self.assertFalse(uc.reachable(self.node([])))
        seen = []
        uc.sh = lambda args, *a, **k: seen.append(args) or (0, "ok", "")
        uc.reachable(self.node([]))
        self.assertEqual(seen[0][-1], "echo ok", "not `true` — a Windows SSH shell has no `true`")

    def test_coverage_statuses(self):
        uc = self.uc
        uc.run_on = lambda node, cmd, timeout=300: (0, "brew=0npm=5gem=2cargo=1vscode=4apt=1", "")
        lines, count, errs = uc.reconcile_node(self.node(["apt", "gem", "?cargo", "!vscode", "not-audited"]))
        text = "\n".join(lines)
        self.assertIn("NOT AUDITED", text)
        self.assertIn("NO CHECKER  gem", text)
        self.assertIn("GAP         cargo", text)
        self.assertIn("UNDECLARED  npm (5 installed)", text)
        self.assertIn("excluded (1): vscode", text)
        self.assertNotIn("UNDECLARED  vscode", text, "an exclusion is counted, not reported as undeclared")
        self.assertEqual((count, errs), (4, []))              # not-audited + gem + cargo + npm

    def test_windows_skips_posix_discovery(self):
        uc = self.uc
        uc.run_on = lambda *a, **k: self.fail("no POSIX probe may run on a Windows node")
        lines, count, _ = uc.reconcile_node(self.node(["winget"], os_="windows"))
        self.assertIn("discovery not supported", "\n".join(lines))
        self.assertEqual(count, 0)

    def test_malformed_rows_are_reported(self):
        conf = os.path.join(self.tmp, "fleet-nodes.conf")
        write(conf, "gateway | gw | linux | apt\nbroken | only-two\nlaptop | | macos | brew\n")
        nodes, errs = self.uc.load_nodes(conf)
        self.assertEqual([n["role"] for n in nodes], ["gateway"])
        self.assertEqual(len(errs), 2, errs)

    def test_brew_probe_count_is_unpadded(self):
        """Run the REAL probe against a fake `brew` — wc -l's padding is what hid brew entirely."""
        bindir = os.path.join(self.tmp, "bin")
        os.makedirs(bindir)
        write(os.path.join(bindir, "brew"), "#!/bin/sh\nprintf 'git\\njq\\n'\n")
        os.chmod(os.path.join(bindir, "brew"), 0o755)
        r = subprocess.run(["sh", "-c", self.uc.METHOD_PROBES["brew"]], capture_output=True, text=True,
                           env=dict(os.environ, PATH=bindir + os.pathsep + os.environ["PATH"]))
        # parse it exactly as reconcile_node does — no strip(): the padding IS the bug
        self.assertRegex("brew=" + r.stdout, r"^brew=2\b", "the count must be parseable as the probe emits it")

    def test_brew_warnings_are_reported_not_discarded(self):
        """Homebrew 7 IGNORES formulae from an untrusted tap and says so only on stderr — read from each
        list's own stderr, and said once even when both lists repeat it."""
        uc = self.uc
        uc.run_on = lambda node, cmd, timeout=300: ((0, "foo (1.0) < 1.1", BREW_UNTRUSTED) if "--formula" in cmd
                                                    else (0, "some-app", BREW_UNTRUSTED))
        lines, count, errs = uc.check_node(self.node(["brew"], os_="macos"), False)
        self.assertEqual(count, 2, "the warning text is not counted as updates")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("IGNORING 2 untrusted tap(s) (example/tools, another/tap)", errs[0])

    # A fake Homebrew for the REAL command lines: it refuses to run without HOMEBREW_NO_AUTO_UPDATE=1
    # (the run that would update the index), and $FAKE_BREW picks how it fails.
    FAKE_BREW = textwrap.dedent("""\
        #!/bin/sh
        [ "$HOMEBREW_NO_AUTO_UPDATE" = 1 ] || { echo "==> Auto-updating Homebrew..." >&2; exit 9; }
        case "$FAKE_BREW:$*" in
          all-fail:*)            echo "brew.sh: line 1: permission denied" >&2; exit 1;;
          cask-fails:*--cask*)   echo "Error: Cask 'some-app' is unreadable" >&2; exit 1;;
          update-fails:update)   echo "fatal: could not reach the tap" >&2; exit 1;;
          *:update)              exit 0;;
          *:"list --formula")    printf 'git\\njq\\n';;
          warn:*--formula*)      echo 'pkg (1.0) < 1.1'; echo 'Warning: careful' >&2;;
          *:*--formula*)         echo 'pkg (1.0) < 1.1';;
        esac
        """)

    def real_shells(self, tool, script, **env):
        """[(shell, run_on)] — run_on runs the REAL command line in that real shell, with a fake `tool`
        first on PATH. zsh -f: the user's startup files may put the REAL tool first, ahead of the fake."""
        bindir = os.path.join(self.tmp, "bin")
        os.makedirs(bindir, exist_ok=True)
        write(os.path.join(bindir, tool), script)
        os.chmod(os.path.join(bindir, tool), 0o755)
        e = dict(os.environ, PATH=bindir + os.pathsep + os.environ["PATH"], **env)
        def runner(shell):
            def run_on(node, cmd, timeout=300):
                argv = [shell, "-f", "-c", cmd] if shell == "zsh" else [shell, "-c", cmd]
                p = subprocess.run(argv, capture_output=True, text=True, env=e, stdin=subprocess.DEVNULL, timeout=60)
                return p.returncode, p.stdout.strip(), p.stderr.strip()
            return run_on
        shells = [sh for sh in ("zsh", "bash") if shutil.which(sh)]
        self.assertTrue(shells)
        return [(sh, runner(sh)) for sh in shells]

    def test_brew_warning_probe_keeps_stdout_out_of_the_pipe(self):
        """The REAL brew command lines, in zsh and bash: the outdated list and Homebrew's warnings arrive
        apart (each list is its own command now, so stdout never meets the warnings)."""
        for shell, run_on in self.real_shells("brew", self.FAKE_BREW, FAKE_BREW="warn"):
            with self.subTest(shell=shell):
                self.uc.run_on = run_on
                lines, count, errs = self.uc.check_node(self.node(["brew"], os_="macos"), False)
                self.assertEqual(count, 1, (lines, errs))
                self.assertEqual(errs, ["brew: Warning: careful"], f"{shell}: stdout leaked into the warnings")

    def test_each_brew_list_has_its_own_status_and_a_failed_run_is_never_current(self):
        """A failed cask list, and a brew that fails with a message not starting "Error:", both read
        "current — nothing outdated" when the check was one command answered by its last stage."""
        for shell, run_on in self.real_shells("brew", self.FAKE_BREW, FAKE_BREW="cask-fails"):
            with self.subTest(shell=shell, case="cask list fails"):
                self.uc.run_on = run_on
                lines, count, errs = self.uc.check_node(self.node(["brew"], os_="macos"), False)
                self.assertNotIn("current — nothing outdated", lines)
                self.assertEqual(count, 1, "the formula list that worked is still reported")
                self.assertTrue(any(e.startswith("brew casks: check failed (exit 1)") and "unreadable" in e
                                    for e in errs), errs)
        for shell, run_on in self.real_shells("brew", self.FAKE_BREW, FAKE_BREW="all-fail"):
            with self.subTest(shell=shell, case="every call fails"):
                self.uc.run_on = run_on
                lines, count, errs = self.uc.check_node(self.node(["brew"], os_="macos"), False)
                self.assertNotIn("current — nothing outdated", lines)
                self.assertEqual(len(errs), 2, errs)                # formulae AND casks, each its own
                self.assertTrue(all("permission denied" in e for e in errs), errs)

    def test_every_brew_call_skips_homebrews_auto_update(self):
        """Without HOMEBREW_NO_AUTO_UPDATE=1 a brew command may update the index first: the fake refuses."""
        for shell, run_on in self.real_shells("brew", self.FAKE_BREW):
            with self.subTest(shell=shell):
                self.uc.run_on = run_on
                for refresh in (False, True):
                    lines, count, errs = self.uc.check_node(self.node(["brew"], os_="macos"), refresh)
                    self.assertEqual((count, errs), (1, []), (refresh, lines))
                out = run_on(None, self.uc.METHOD_PROBES["brew"])[1]
                self.assertRegex("brew=" + out, r"^brew=2\b", "the discovery probe's brew call too")

    def test_a_failed_method_is_never_current(self):
        """An absent tool, a refused flag and a node with nothing outdated used to look the same."""
        uc = self.uc
        for m in ("brew", "npm", "softwareupdate", "apt", "uvtool", "pipx"):
            uc.run_on = lambda node, cmd, timeout=300: (127, "", "zsh: command not found")
            lines, count, errs = uc.check_node(self.node([m]), False)
            self.assertNotIn("current — nothing outdated", lines, m)
            self.assertEqual(len(errs), 1, (m, errs))
            self.assertIn("not installed", errs[0], m)
        uc.run_on = lambda node, cmd, timeout=300: (2, "", "usage: …\nerror: unrecognized arguments")
        lines, count, errs = uc.check_node(self.node(["pipx"]), False)
        self.assertEqual(errs, ["pipx: check failed (exit 2) — error: unrecognized arguments — nothing was checked"])

    def test_npm_exit_1_means_outdated_not_failed(self):
        uc = self.uc
        uc.run_on = lambda node, cmd, timeout=300: (1, "Package  Current  Wanted  Latest\nfoo  1.0  1.1  1.1\n", "")
        lines, count, errs = uc.check_node(self.node(["npm"]), False)
        self.assertEqual((count, errs), (1, []))

    def test_npm_registry_failure_is_an_error_not_outdated(self):
        """npm exits 1 on every error too: exit 1 with no table is a failure, never "outdated"."""
        uc = self.uc
        uc.run_on = lambda node, cmd, timeout=300: (1, "", "npm error code ECONNREFUSED")
        lines, count, errs = uc.check_node(self.node(["npm"]), False)
        self.assertEqual(errs, ["npm: check failed (exit 1) — npm error code ECONNREFUSED — nothing was checked"])
        self.assertNotIn("current — nothing outdated", lines)

    def test_one_macos_update_is_counted_once(self):
        """softwareupdate prints a `* Label:` line AND a `Title:` line for each update."""
        uc = self.uc
        out = ("Software Update Tool\n\nFinding available software\n"
               "Software Update found the following new or updated software:\n"
               "* Label: macOS 99.0.1-ZZ999\n"
               "\tTitle: macOS 99.0.1, Version: 99.0.1, Size: 1024KiB, Recommended: YES, Action: restart,\n")
        uc.run_on = lambda node, cmd, timeout=300: (0, out, "")
        lines, count, errs = uc.check_node(self.node(["softwareupdate"], os_="macos"), False)
        self.assertEqual((count, errs), (1, []), lines)
        self.assertTrue(any("Title: macOS 99.0.1" in l for l in lines), "the title is still shown")

    def test_a_failed_pypi_lookup_is_an_error_not_an_update(self):
        uc = self.uc
        uc.run_on = lambda node, cmd, timeout=300: (0, "sometool v1.0.0\n- sometool\n", "")
        def down(*a, **k):
            raise urllib.error.URLError("unreachable")
        uc.fetch_json = down
        with mock.patch.object(urllib.request, "urlopen", down):        # and never the real network
            lines, count, errs = uc.check_node(self.node(["uvtool"]), False)
        self.assertEqual(count, 0, lines)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("uvtool: PyPI lookup for sometool failed", errs[0])
        self.assertNotIn("current — nothing outdated", lines)

    def test_winget_refusal_or_an_answer_with_no_table_is_an_error(self):
        """Over SSH winget can print "Access is denied" as text; only a table with exit 0, or its known
        "no upgrades" message (whatever the exit code), is an answer."""
        uc = self.uc
        failures = {"refusal as text": (0, "Access is denied.", ""),
                    "refusal after the cache note": (0, "Failed in attempting to update the source: winget\n"
                                                        "Access is denied.", ""),
                    "non-zero exit": (43, "", ""),
                    "non-zero exit, with a table": (1, WINGET_FIXTURE, ""),
                    "no table, no known message": (0, "Something unexpected happened", "")}
        for case, answer in failures.items():
            with self.subTest(case=case):
                uc.run_on = lambda node, cmd, timeout=300, answer=answer: answer
                lines, count, errs = uc.check_node(self.node(["winget"], os_="windows"), False)
                self.assertEqual(len(errs), 1, errs)
                self.assertNotIn("current — nothing outdated", lines)
        uc.run_on = lambda node, cmd, timeout=300: (0, "No installed package found matching input criteria.", "")
        self.assertEqual(uc.check_node(self.node(["winget"], os_="windows"), False),
                         (["current — nothing outdated"], 0, []))
        # Its exit code with that message is unverified and may be non-zero: the message decides, so a clean
        # Windows node never reads ERROR every week (planted: rc != 0 checked before the message).
        uc.run_on = lambda node, cmd, timeout=300: (-1978335212, "No installed package found matching input criteria.", "")
        self.assertEqual(uc.check_node(self.node(["winget"], os_="windows"), False),
                         (["current — nothing outdated"], 0, []))
        uc.run_on = lambda node, cmd, timeout=300: (1, "No installed package found matching input criteria.\nAccess is denied.", "")
        self.assertEqual(len(uc.check_node(self.node(["winget"], os_="windows"), False)[2]), 1)
        uc.run_on = lambda node, cmd, timeout=300: (0, WINGET_FIXTURE, "")
        self.assertEqual(uc.check_node(self.node(["winget"], os_="windows"), False)[1:], (2, []))

    def test_pipx_reads_outdated_without_short(self):
        """`pipx list --outdated --short` is refused (exit 1) — it failed on every run."""
        uc = self.uc
        seen = []
        uc.run_on = lambda node, cmd, timeout=300: seen.append(cmd) or (0, "sometool: 1.0.0 -> 1.2.0\n", "")
        lines, count, errs = uc.check_node(self.node(["pipx"]), False)
        self.assertNotIn("--short", seen[0])
        self.assertEqual((count, errs), (1, []))

    def test_apt_status_is_apts_own(self):
        """`apt list | grep -v …` returned grep's status — 1 when apt itself had failed."""
        uc = self.uc
        seen = []
        uc.run_on = lambda node, cmd, timeout=300: seen.append(cmd) or (100, "", "E: lists are locked")
        lines, count, errs = uc.check_node(self.node(["apt"]), False)
        self.assertNotIn("|", seen[0], "no pipe: the status must be apt's own")
        self.assertEqual(errs, ["apt: check failed (exit 100) — E: lists are locked — nothing was checked"])
        uc.run_on = lambda node, cmd, timeout=300: (0, "Listing...\nfoo/stable 1.1 amd64 [upgradable from: 1.0]\n", "")
        self.assertEqual(uc.check_node(self.node(["apt"]), False)[1], 1)

    def test_winget_parser(self):
        rows = self.uc.winget_rows(WINGET_FIXTURE)
        self.assertEqual(len(rows), 2, rows)
        self.assertTrue(rows[0].startswith("Some Editor"))

    def test_binaries_registry(self):
        uc = self.uc
        reg = os.path.join(self.tmp, "fleet-binaries.conf")
        write(reg, "gateway | /usr/local/bin/gatus | upstream | example/gatus | v5\\.[0-9]+\\.[0-9]+\n"
                   "gateway | /usr/local/bin/backup.sh | local | - | -\n"
                   "gateway | /usr/local/bin/gone | local | - | -\n")
        uc.BINARIES_CONF = reg
        def run_on(node, cmd, timeout=300):
            if cmd.startswith("strings"):
                return 0, "v5.36.0", ""
            return 0, "/usr/local/bin/gatus\n/usr/local/bin/backup.sh\n/usr/local/bin/mystery\n", ""
        uc.run_on = run_on
        uc.github_latest = lambda repo: "v5.37.0"
        lines, count, errs = uc.binaries_block([self.node(["apt"])], {"gateway": True})
        text = "\n".join(lines)
        self.assertIn("UNREGISTERED  gateway: /usr/local/bin/mystery", text)
        self.assertIn("gatus v5.36.0 -> v5.37.0", text)
        self.assertIn("MISSING     gateway: /usr/local/bin/gone", text)
        self.assertEqual((count, errs), (3, []))
        uc.run_on = lambda node, cmd, timeout=300: (0, "", "") if cmd.startswith("strings") else (0, "/usr/local/bin/gatus\n", "")
        self.assertIn("UNREADABLE", "\n".join(uc.binaries_block([self.node(["apt"])], {"gateway": True})[0]))

    def test_discovery_folders(self):
        """The optional 5th column adds folders to a node's hand-placed-binary discovery. The REAL
        probes run here, against a folder with a space in its name and one given as ~/."""
        uc = self.uc
        self.assertIn("find /usr/local/bin /opt -maxdepth 2", uc.binary_probe("linux"), "defaults unchanged")
        self.assertIn("find -H /usr/local/bin -mindepth 1", uc.binary_probe("macos"), "defaults unchanged")
        self.assertIsNone(uc.binary_probe("windows"))
        extra = os.path.join(self.tmp, "hand placed")
        home = os.path.join(self.tmp, "home2")
        os.makedirs(extra)
        os.makedirs(os.path.join(home, "bin"))
        for path in (os.path.join(extra, "tool"), os.path.join(home, "bin", "mine")):
            write(path, "#!/bin/sh\n")
            os.chmod(path, 0o755)
        write(os.path.join(extra, "notes.txt"), "not a program")
        # the shell production runs each probe in: zsh for macOS (run_on's `zsh -lc`), bash for Linux
        for os_, shell in (("macos", "zsh"), ("macos", "sh"), ("linux", "bash")):
            if not shutil.which(shell):
                continue
            with self.subTest(os_=os_, shell=shell):
                argv = [shell, "-f", "-c"] if shell == "zsh" else [shell, "-c"]
                r = subprocess.run(argv + [uc.binary_probe(os_, [extra, "~/bin"])], capture_output=True,
                                   text=True, env=dict(os.environ, HOME=home), stdin=subprocess.DEVNULL)
                found = [l for l in r.stdout.splitlines() if l.startswith(self.tmp)]
                self.assertIn(os.path.join(extra, "tool"), found, "a folder with a space must survive quoting")
                self.assertIn(os.path.join(home, "bin", "mine"), found, "~/ resolves in the node's home")
                self.assertNotIn(os.path.join(extra, "notes.txt"), found, "only executables")
                self.assertIn(f"#HOME={home}", r.stdout.splitlines(), "the node's home, for ~/ registry rows")
        conf = os.path.join(self.tmp, "fleet-nodes.conf")
        write(conf, "gateway | gw | linux | apt | /usr/local/lib/x, ~/bin\nlaptop | lp | macos | brew\n"
                    "bad | b | linux | apt |\nworse | w | linux | apt | /x | extra\n")
        nodes, errs = uc.load_nodes(conf)
        self.assertEqual([(n["role"], n["extra"]) for n in nodes],
                         [("gateway", ["/usr/local/lib/x", "~/bin"]), ("laptop", [])])
        self.assertEqual(len(errs), 2, errs)                  # an empty 5th field, and a 6th field
        seen = []
        uc.run_on = lambda node, cmd, timeout=300: seen.append(cmd) or (0, "", "")
        uc.BINARIES_CONF = os.path.join(self.tmp, "none.conf")
        uc.binaries_block([nodes[0]], {"gateway": True})
        self.assertIn("/usr/local/lib/x", seen[0], "the node's extra folders reach its probe")

    def test_macos_discovery_survives_empty_and_missing_folders_under_zsh(self):
        """zsh aborts a whole command on one unmatched glob: an empty or missing folder in the list hid
        every hand-placed binary in every folder, and the block read clean."""
        uc = self.uc
        full, empty = os.path.join(self.tmp, "full"), os.path.join(self.tmp, "empty")
        os.makedirs(full)
        os.makedirs(empty)
        write(os.path.join(full, "tool"), "#!/bin/sh\n")
        os.chmod(os.path.join(full, "tool"), 0o755)
        probe = uc.binary_probe("macos", [empty, os.path.join(self.tmp, "missing"), full])
        shells = [sh for sh in ("zsh", "bash", "sh") if shutil.which(sh)]
        if sys.platform == "darwin":
            self.assertIn("zsh", shells, "the shell production runs this probe in")
        for shell in shells:
            with self.subTest(shell=shell):
                argv = [shell, "-f", "-c", probe] if shell == "zsh" else [shell, "-c", probe]
                r = subprocess.run(argv, capture_output=True, text=True, stdin=subprocess.DEVNULL)
                self.assertIn(os.path.join(full, "tool"), r.stdout.splitlines(), r.stderr)
        # and a discovery that FAILED is an error — not "all registered", not every binary MISSING
        reg = os.path.join(self.tmp, "fleet-binaries.conf")
        write(reg, "laptop | /usr/local/bin/mine | local | - | -\n")
        uc.BINARIES_CONF = reg
        uc.run_on = lambda node, cmd, timeout=300: (1, "", "zsh:1: no matches found: /x/*")
        lines, count, errs = uc.binaries_block([self.node(["brew"], os_="macos", role="laptop")], {"laptop": True})
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("laptop: binary discovery failed (exit 1)", errs[0])
        self.assertNotIn("MISSING", "\n".join(lines))
        self.assertEqual(count, 0)

    def test_a_home_relative_registry_path_matches_discovery(self):
        """Discovery prints absolute paths; a registry row written ~/bin/mine never matched, so the same
        binary read UNREGISTERED and MISSING at once."""
        uc = self.uc
        reg = os.path.join(self.tmp, "fleet-binaries.conf")
        write(reg, "laptop | ~/bin/mine | local | - | -\nlaptop | ~/bin/gone | local | - | -\n")
        uc.BINARIES_CONF = reg
        uc.run_on = lambda node, cmd, timeout=300: (0, "#HOME=/nodes/laptop\n/nodes/laptop/bin/mine\n", "")
        lines, count, errs = uc.binaries_block([self.node(["brew"], os_="macos", role="laptop")], {"laptop": True})
        text = "\n".join(lines)
        self.assertNotIn("UNREGISTERED", text)
        self.assertNotIn("MISSING     laptop: ~/bin/mine", text)
        self.assertIn("MISSING     laptop: ~/bin/gone", text, "shown as registered")
        self.assertEqual((count, errs), (1, []))

    def test_an_upstream_answer_with_no_release_is_an_error(self):
        uc = self.uc
        reg = os.path.join(self.tmp, "fleet-binaries.conf")
        write(reg, "gateway | /usr/local/bin/gatus | upstream | example/gatus | v5\\.[0-9]+\\.[0-9]+\n")
        uc.BINARIES_CONF = reg
        uc.run_on = lambda node, cmd, timeout=300: (0, "v5.36.0", "") if cmd.startswith("strings") else (0, "/usr/local/bin/gatus\n", "")
        uc.github_latest = lambda repo: ""
        lines, count, errs = uc.binaries_block([self.node(["apt"])], {"gateway": True})
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("returned no release tag", errs[0])
        self.assertNotIn("registered and current", "\n".join(lines))

    # ── main(), in-process: HOME, registries and state in the sandbox; the shell and network replaced ──
    def run_main(self, conf_text, answers, *args):
        """-> (rc, what it printed, the commands it ran, in order). run_on answers with the first key
        found in the command; anything else answers (0, "", "")."""
        uc = self.uc
        conf = os.path.join(self.tmp, "fleet-nodes.conf")
        write(conf, conf_text)
        home = os.path.join(self.tmp, "home")
        os.makedirs(home, exist_ok=True)
        uc.BINARIES_CONF = os.path.join(self.tmp, "no-binaries.conf")
        uc.DECISIONS_CONF = os.path.join(self.tmp, "no-decisions.conf")
        uc.SECURITY_STATE = os.path.join(self.tmp, "security.state")
        seen = []
        def run_on(node, cmd, timeout=300):
            seen.append(cmd)
            return next((v for k, v in answers.items() if k in cmd), (0, "", ""))
        uc.run_on = run_on
        uc.fetch_json = lambda *a, **k: self.fail("no network in this test")
        uc.github_latest = lambda repo: self.fail("no network in this test")
        buf, old = io.StringIO(), os.environ.get("HOME")
        os.environ["HOME"] = home                   # ~/.local/bin/fleet-container-check: the sandbox's, absent
        try:
            with contextlib.redirect_stdout(buf):
                rc = uc.main(["--config", conf, "--dry-run", *args])
        finally:
            if old is None:
                os.environ.pop("HOME", None)
            else:
                os.environ["HOME"] = old
        return rc, buf.getvalue(), seen

    APT_OK = {"grep -rhE": (0, "deb http://deb.example.org/debian-security trixie-security main", ""),
              "apt-cache policy": (0, " 500 http://deb.example.org/debian-security trixie-security/main amd64 Packages\n"
                                      "     release v=13,o=Debian,a=stable-security,n=trixie-security,c=main,b=amd64\n", ""),
              "apt list --upgradable": (0, "Listing...\n", "")}

    def test_refresh_runs_before_the_security_scan(self):
        """Both must read the same index: the scan used to read it BEFORE the refresh."""
        rc, out, seen = self.run_main("gateway | local | linux | apt\n",
                                      {"apt-get update": (0, "", ""), **self.APT_OK}, "--refresh")
        refresh = next(i for i, c in enumerate(seen) if "apt-get update" in c)
        first_read = next(i for i, c in enumerate(seen) if "apt list --upgradable" in c)
        self.assertLess(refresh, first_read, seen)
        self.assertIn("Package indexes were refreshed (gateway apt).", out)

    def test_a_failed_refresh_is_an_error_and_the_header_says_so(self):
        """`… >/dev/null 2>&1;` threw a failed refresh away, and the header still said "refreshed"."""
        rc, out, seen = self.run_main("gateway | local | linux | apt\nlaptop | local | macos | brew\n",
                                      {"apt-get update": (1, "", "sudo: a password is required"),
                                       "brew update": (1, "", "fatal: could not reach the tap"), **self.APT_OK},
                                      "--refresh")
        self.assertTrue(any(c.startswith("sudo -n apt-get update") for c in seen),
                        "sudo -n: over BatchMode SSH nobody can type a password")
        self.assertIn("apt: --refresh FAILED (exit 1) — sudo: a password is required", out)
        self.assertIn("brew: --refresh FAILED (exit 1) — fatal: could not reach the tap", out)
        self.assertIn("Package index refresh FAILED on: gateway apt, laptop brew", out)
        self.assertNotIn("Package indexes were refreshed", out)
        self.assertIn("gateway ERR", out)

    def test_a_manual_only_node_is_never_current_or_ok(self):
        rc, out, _ = self.run_main("nas | local | synology | manual\nbox | local | linux | !apt,?gem\n", {})
        self.assertIn("== nas (synology) — MANUAL (not checked) ==", out)
        self.assertIn("== box (linux) — NOT CHECKED ==", out)
        summary = next(l for l in out.splitlines() if l.startswith("Summary — "))
        self.assertIn("nas MANUAL", summary)
        self.assertIn("box NOT-CHECKED", summary)
        self.assertNotIn("nas ok", summary)
        self.assertNotIn("current — nothing outdated", out)

    def test_decisions(self):
        uc = self.uc
        dec = os.path.join(self.tmp, "fleet-update-decisions.conf")
        write(dec, "gateway | old-db | frozen | major migrates the schema | 2000-01-01\n"
                   "laptop | editor | declined | self-updates | 2999-01-01\n"
                   "laptop | thing | declined | reason | someday\n")
        uc.DECISIONS_CONF = dec
        lines, count, errs = uc.decisions_block()
        text = "\n".join(lines)
        self.assertIn("REVISIT DUE  gateway: old-db", text)
        self.assertNotIn("REVISIT DUE  laptop: editor", text)
        self.assertEqual(count, 1)
        self.assertEqual(len(errs), 1, "a date that isn't YYYY-MM-DD is reported")

    def test_a_hold_with_no_revisit_date_is_listed_not_an_error(self):
        uc = self.uc
        dec = os.path.join(self.tmp, "fleet-update-decisions.conf")
        write(dec, "gateway | old-db | frozen | major migrates the schema | -\n"
                   "laptop | editor | self-updating | updates itself | -\n")
        uc.DECISIONS_CONF = dec
        lines, count, errs = uc.decisions_block()
        text = "\n".join(lines)
        self.assertIn("NO REVISIT DATE  gateway: old-db (frozen)", text)
        self.assertNotIn("NO REVISIT DATE  laptop: editor", text, "self-updating rows are exempt")
        self.assertEqual((count, errs), (1, []), "a finding, not an error that blocks the run")


class UpdateLimits(Sandbox):
    """How long an update may wait — main() in-process on days the test picks; the shell and the network replaced."""

    def setUp(self):
        super().setUp()
        uc = self.uc = load(UPDATE_CHECK, "fleet_update_check_limits")
        for name in ("UPDATE_STATE", "DECISIONS_CONF", "BINARIES_CONF", "SECURITY_STATE"):
            setattr(uc, name, os.path.join(self.tmp, name.lower()))
        self.nodes = "laptop | local | macos | brew\n"
        self.brew = "tool (1.0) < 1.1"
        self.answers = {}                         # extra answers: {part of a command: (rc, out, err)}
        self.run_on(0, "--record")

    def run_on(self, day, *args):
        """main() on day <day> -> (exit code, what it printed, the body it mailed or '')."""
        uc, start = self.uc, datetime.date(2030, 1, 1)

        class Day(datetime.date):
            @classmethod
            def today(cls):
                return start + datetime.timedelta(days=day)

        def answer(node, cmd, timeout=300):
            if "outdated --formula" in cmd and not getattr(self, "brew_formulae", False):
                return (0, self.brew, "") if self.brew is not None else (1, "", "Error: broken")
            return next((v for k, v in self.answers.items() if k in cmd), (0, "", ""))
        uc.datetime = types.SimpleNamespace(date=Day, datetime=datetime.datetime, timedelta=datetime.timedelta)
        uc.run_on = answer
        uc.reachable = lambda node: node["role"] not in getattr(self, "asleep", ())
        uc.fetch_json = lambda url, *a, **k: self.pypi(url)
        write(os.path.join(self.tmp, "nodes"), self.nodes)
        out, err, before = io.StringIO(), io.StringIO(), len(self.mails())
        with mock.patch.dict(os.environ, HOME=self.home), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                rc = uc.main(["--config", os.path.join(self.tmp, "nodes"), "--mailer", self.fake, *args])
            except SystemExit as e:
                rc = e.code
        self.err, sent = err.getvalue(), self.mails()[before:]
        self.assertLessEqual(len(sent), 1)
        self.subject = sent[0]["subject"] if sent else ""
        return rc, out.getvalue(), sent[0]["argv"][sent[0]["argv"].index("--body") + 1] if sent else ""

    def pypi(self, url):
        """PyPI, with nothing vulnerable but its canary: `latest` = {tool: its newest release, or None: no answer}."""
        name = url.split("/pypi/")[1].split("/")[0]
        if getattr(self, "latest", {}).get(name, "1.1") is None:
            raise OSError("no route")
        return {"info": {"version": getattr(self, "latest", {}).get(name, "1.1")},
                "vulnerabilities": [{"id": "X"}] if (name in ("requests", getattr(self, "vulnerable", ""))) else []}

    def item(self, name="tool"):
        found = [i for i in read_json(self.uc.UPDATE_STATE)["items"] if i["name"] == name]
        self.assertEqual(len(found), 1, found)
        return found[0]

    def decide(self, *rows):
        write(self.uc.DECISIONS_CONF, "\n".join(rows) + "\n")

    def test_each_manager_row_is_read(self):
        uc = self.uc
        cases = [(uc.parse_brew, "tool (1.0, 1.1) < 1.2", ("tool", "1.1", "1.2")),
                 (uc.parse_brew, "app (24.0,9) != 25.1,3", ("app", "24.0,9", "25.1,3")),
                 (uc.parse_brew, "tool", None),
                 (uc.parse_npm, "@scope/tool  1.0.0  1.0.4  2.0.0  node_modules/@scope/tool  global",
                  ("@scope/tool", "1.0.0", "2.0.0")),
                 (uc.parse_apt, "libfoo/stable,stable-security 1.2-3 arm64 [upgradable from: 1.2-1]",
                  ("libfoo", "1.2-1", "1.2-3")),
]
        table = ("Name                 Id                Version        Available Source\n" + "-" * 70 + "\n"
                 "Some Editor 2024     Example.Editor    1.86.0         1.87.2    winget\n"
                 "Old Thing            Example.Thing     < 3.1          3.2       winget\n"
                 "Store App            9NBLGGH4NNS1      1.0            2.0       msstore\n"
                 "Two Builds           Example.Builds    2.47.0 (x64)   2.48.0    winget\n"
                 "Shifted by a wide name  Example.Wide   1.0            2.0       winget\n")
        read = uc.winget_parser(table)
        self.assertEqual([read(r) for r in uc.winget_rows(table)],
                         [("Example.Editor", "1.86.0", "1.87.2"), ("Example.Thing", "3.1", "3.2"),
                          ("9NBLGGH4NNS1", "1.0", "2.0"), ("Example.Builds", "2.47.0 (x64)", "2.48.0"),
                          ("Example.Wide", "1.0", "2.0")])
        for parse, row, want in cases:
            with self.subTest(row=row):
                self.assertEqual(parse(row), want)
        for label, want in (("* Label: macOS Example 15.2-24C101", ("macOS Example 15", "15.1", "15.2")),
                            ("* Label: macOS 16.0-25A1", ("macOS 16", "15.1", "16.0")),
                            ("* Label: Command Line Tools for Xcode-16.2", ("Command Line Tools for Xcode-16.2", "-", "-"))):
            self.assertEqual(uc.parse_macos(label, "15.1"), want)

    def test_a_row_it_cannot_read_is_still_an_update(self):
        self.brew = "tool, in a format nobody has seen"
        self.run_on(0, "--record")
        rc, out, body = self.run_on(30)
        self.assertIn("1 OVERDUE", self.subject)
        self.assertIn("tool, in a format nobody has seen", body, "listed under its computer as it came")

    def test_a_newer_release_does_not_start_the_clock_again(self):
        self.brew = "tool (1.0) < 1.4"
        rc, out, body = self.run_on(29)
        self.assertIn("0 OVERDUE · 1 within the limit", body)
        self.brew = "tool (1.0) < 1.5"
        rc, out, body = self.run_on(30)
        self.assertEqual(rc, 0)
        self.assertIn("1 OVERDUE", self.subject)
        self.assertIn("    laptop · brew · tool 1.0 → 1.5 · seen 30 day(s) ago · routine (limit 30 d)", body)
        self.assertIn("counting since 2030-01-01", body)
        self.assertEqual(self.item()["overdue_from"], "2030-01-31")

    def test_an_update_installed_ends_its_clock(self):
        self.brew = "tool (1.1) < 1.2"
        self.run_on(29)
        rc, out, body = self.run_on(30)
        self.assertIn("0 OVERDUE", body)
        self.assertEqual(self.item()["first_seen"], "2030-01-30")
        self.brew = ""
        rc, out, body = self.run_on(31)
        self.assertEqual((body, read_json(self.uc.UPDATE_STATE)["items"]), ("", []), "nothing waits: no email")

    def test_a_major_version_or_a_database_may_wait_longer(self):
        slow = ["postgresql@17", "mysql", "mariadb@11", "mongodb-community", "redis", "valkey"]
        self.brew = ("major (1.9) < 2.0\nepoch (5:28.1) < 5:29.0\ncalendar (2029.12) < 2030.1\ntool (1.0) < 1.1\n"
                     + "\n".join(f"{d} (17.1) < 17.2" for d in slow))
        self.run_on(40)
        rc, out, body = self.run_on(99)
        for name, state in [("calendar", "OVERDUE"), ("tool", "OVERDUE")] + [(n, "behind") for n in slow + ["major", "epoch"]]:
            self.assertEqual(self.item(name)["state"], state, name)
        rc, out, body = self.run_on(100)
        self.assertEqual(self.item("major")["state"], "OVERDUE")
        self.assertIn("major version or database (limit 60 d)", body)

    def test_a_security_fix_has_seven_days_from_when_it_is_known(self):
        self.nodes = "gateway | local | linux | apt\n"
        plain = "Listing...\nlibfoo/stable 1.2 arm64 [upgradable from: 1.0]\n"
        flagged = plain.replace("/stable", "/stable-security")
        self.answers = dict(UpdateCheckRegistry.APT_OK, **{"apt list --upgradable": (0, plain, "")})
        self.run_on(0, "--record")
        self.answers["apt list --upgradable"] = (0, flagged, "")
        rc, out, body = self.run_on(20)
        self.assertEqual((self.item("libfoo")["state"], self.item("libfoo")["overdue_from"]), ("behind", "2030-01-28"))
        # a scan that cannot answer has not cleared the flag
        self.answers.update({"grep -rhE": (0, "", ""), "apt list --upgradable": (0, plain, "")})
        rc, out, body = self.run_on(27)
        self.assertIn("libfoo 1.0 → 1.2 · seen 27 day(s) ago · SECURITY, known for 7 (limit 7 d)", body)
        self.assertIn("1 OVERDUE", self.subject)

    def test_a_major_version_keeps_its_clock_while_smaller_updates_go_in(self):
        self.brew = "tool (1.1) < 2.0"
        self.run_on(0, "--record")
        self.brew = "tool (1.2) < 2.1"
        self.run_on(25)
        self.assertEqual(self.item()["first_seen"], "2030-01-01")
        self.brew = "tool (2.1) < 3.0"
        self.run_on(50)
        self.assertEqual(self.item()["first_seen"], "2030-02-20", "the major one went in: the next is a new update")

    def test_the_security_days_count_from_the_daily_alert(self):
        self.nodes, self.brew = "gateway | local | linux | apt\n", ""
        self.answers = dict(UpdateCheckRegistry.APT_OK, **{"apt list --upgradable": (
            0, "libfoo/stable-security 1.2 arm64 [upgradable from: 1.0]\n", "")})
        self.run_on(1, "--security")
        self.run_on(7)
        self.assertEqual((self.item("libfoo")["flagged"], self.item("libfoo")["overdue_from"]), ("2030-01-02", "2030-01-09"))

    def test_a_flag_older_than_its_fix_starts_no_clock(self):
        """PyPI flags the installed version, here 59 days before a release fixes it."""
        self.nodes, self.brew, self.vulnerable, self.latest = "laptop | local | macos | uvtool\n", "", "tool", {"tool": "1.0"}
        self.answers = {"uv tool list": (0, "tool v1.0\n- tool\n", "")}
        self.run_on(1, "--security")
        self.run_on(53)
        self.latest = {"tool": "1.1"}
        self.run_on(60)
        self.assertEqual((self.item()["cls"], self.item()["state"], self.item()["flagged"]), ("security", "behind", "2030-03-02"))

    def test_a_security_flag_is_for_one_manager_and_ends_when_withdrawn(self):
        self.nodes, self.vulnerable = "laptop | local | macos | brew,uvtool\n", "tool"
        self.answers = {"uv tool list": (0, "tool v1.0\n- tool\n", "")}
        self.run_on(0)
        flagged = lambda: {i["method"]: i["flagged"] for i in read_json(self.uc.UPDATE_STATE)["items"]}
        self.assertEqual(flagged(), {"brew": "", "uvtool": "2030-01-01"})
        self.vulnerable = ""
        self.run_on(1)
        self.assertEqual(flagged(), {"brew": "", "uvtool": ""}, "the scan answered, and no longer flags it")

    def test_a_security_flag_never_gives_an_update_more_time(self):
        self.nodes = "gateway | local | linux | apt\n"
        self.answers = dict(UpdateCheckRegistry.APT_OK, **{"apt list --upgradable": (
            0, "Listing...\nlibfoo/stable 1.2 arm64 [upgradable from: 1.0]\n", "")})
        self.run_on(0, "--record")
        self.answers["apt list --upgradable"] = (0, "libfoo/stable-security 1.2 arm64 [upgradable from: 1.0]\n", "")
        self.run_on(29)
        self.assertEqual(self.item("libfoo")["overdue_from"], "2030-01-31")

    def test_a_dated_decision_holds_an_update_until_its_date(self):
        self.decide("laptop | tool | declined | waiting for a fix | 2030-03-01")
        rc, out, body = self.run_on(40)
        self.assertEqual(body, "", "a held update alone sends no email")
        rc, out, body = self.run_on(40, "--always")
        self.assertIn("0 OVERDUE · 0 within the limit · 1 held by decision", body)
        self.assertIn("tool 1.0 → 1.1 · seen 40 day(s) ago · declined, look again 2030-03-01", body)
        self.assertIn("== laptop (macos) — current ==", body)
        self.assertNotIn("Homebrew formulae", body, "it leaves the list below")
        rc, out, body = self.run_on(59)                      # 2030-03-01
        self.assertIn("1 OVERDUE", self.subject)
        self.assertIn("declined, but its date to decide again was 2030-03-01", body)
        self.assertIn("Homebrew formulae (1)", body, "back in the list below")

    def test_what_holds_an_update_and_what_does_not(self):
        cases = [("laptop | tool | declined | no date | -", "tool", "behind"),
                 ("laptop | tool | self-updating | updates itself | -", "tool", "held"),
                 ("server | tool | declined | another computer | 2031-01-01", "tool", "behind"),
                 ("laptop | node | declined | not its types | 2031-01-01", "@types/node", "behind"),
                 ("laptop | Tool | declined | a tap's name in front | 2031-01-01", "example/tap/tool", "held")]
        for row, name, state in cases:
            with self.subTest(row=row, name=name):
                self.decide(row)
                self.brew = f"{name} (1.0) < 1.1"
                self.run_on(1)
                self.assertEqual(self.item(name)["state"], state)

    def test_of_several_decisions_the_last_date_counts(self):
        self.decide("laptop | tool | declined | first | 2030-01-10", "laptop | tool | declined | again | 2030-03-01",
                    "laptop | tool | self-updating | and this | -")
        self.run_on(20)
        self.assertEqual((self.item()["state"], self.item()["overdue_from"]), ("held", "2030-03-01"))

    def test_an_old_decision_does_not_make_a_new_update_overdue(self):
        self.decide("laptop | tool | declined | that was 1.1 | 2030-01-10")
        self.brew = "tool (1.1) < 1.2"
        self.run_on(20)
        self.assertEqual((self.item()["state"], self.item()["overdue_from"]), ("behind", "2030-02-20"))

    def test_a_pinned_pipx_tool_can_be_held(self):
        self.decide("laptop | tool | pinned | the next one breaks it | 2031-01-01")
        self.nodes, self.brew = "laptop | local | linux | pipx\n", ""
        self.answers = {"pipx list --outdated": (0, "tool [pinned]: 1.0 -> 1.1", "")}
        self.run_on(0)
        self.assertEqual(self.item()["state"], "held")

    def test_a_row_it_cannot_read_is_never_held(self):
        self.decide("gateway | libfoo/stable | declined | not used | 2031-01-01")
        self.nodes, self.brew = "gateway | local | linux | apt\n", ""
        self.answers = {"apt list --upgradable": (0, "openssl/stable 1.2 arm64 [another language: 1.0]\n", "")}
        self.run_on(0)
        self.assertEqual(self.item("openssl/stable")["state"], "behind")

    def test_a_self_updater_that_stopped_updating_is_asked_about(self):
        self.decide("laptop | tool | self-updating | updates itself | -")
        rc, out, body = self.run_on(29, "--always")
        self.assertNotIn("does it still update itself?", body)
        rc, out, body = self.run_on(30, "--always")
        self.assertIn("self-updating: past the limit, so does it still update itself?", body)
        self.assertIn("0 OVERDUE", body)

    def test_a_held_update_that_becomes_a_security_fix_says_so(self):
        self.nodes = "gateway | local | linux | apt\n"
        self.answers = dict(UpdateCheckRegistry.APT_OK, **{"apt list --upgradable": (
            0, "libfoo/stable-security 1.2 arm64 [upgradable from: 1.0]\n", "")})
        self.decide("gateway | libfoo | declined | not used | 2031-01-01")
        rc, out, body = self.run_on(0)
        self.assertIn("declined, look again 2031-01-01 · ⚠ now a SECURITY fix: decide again", body)

    def test_a_source_that_does_not_answer_keeps_its_clocks(self):
        self.nodes += "server | local | macos | brew\n"
        self.run_on(0, "--record")
        self.brew = None                                       # every brew list fails
        rc, out, body = self.run_on(30)
        self.assertIn("2 OVERDUE", self.subject)
        self.assertIn("server · brew · tool 1.0 → 1.1 · seen 30 day(s) ago · routine (limit 30 d) · not read this run", body)
        self.assertIn("check(s) below could not answer", body)
        self.brew, self.asleep = "", ("server",)               # the laptop is updated; the server sleeps
        rc, out, body = self.run_on(31)
        self.assertIn("1 OVERDUE", self.subject)
        self.assertEqual(self.item()["role"], "server")
        self.run_on(32)
        self.assertEqual(self.item()["first_seen"], "2030-01-01", "still the first day, after two runs without an answer")

    def test_every_source_keeps_its_clock_until_it_answers(self):
        """For each source: seen on day 0, no answer on day 25 or 35, then an answer without it."""
        table = "Name       Id           Version   Available Source\n" + "-" * 50 + "\n"
        down = (1, "", "Error: no route")
        cases = {  # method: (os, part of its command, an answer with the update, a failed one, one without it)
            "brew": ("macos", "outdated --formula", (0, "tool (1.0) < 1.1", ""), down, (0, "", "")),
            "brew cask": ("macos", "outdated --cask", (0, "tool (1.0) != 1.1", ""), down, (0, "", "")),
            "npm": ("macos", "npm outdated", (1, "Package Current Wanted Latest\ntool 1.0 1.0 1.1 x y", ""), down, (0, "", "")),
            "apt": ("linux", "apt list", (0, "tool/stable 1.1 arm64 [upgradable from: 1.0]", ""), down, (0, "Listing...", "")),
            "pipx": ("linux", "pipx list --outdated", (0, "tool: 1.0 -> 1.1", ""), down, (0, "", "")),
            "uvtool": ("linux", "uv tool list", (0, "tool v1.0\n- tool\n", ""), down, (0, "tool v1.1\n", "")),
            "winget": ("windows", "winget upgrade", (0, table + "Some Tool  tool         1.0       1.1       winget", ""), down,
                       (0, "No installed package found matching input criteria.", "")),
            "softwareupdate": ("macos", "softwareupdate -l", (0, "* Label: tool", ""), down, (0, "No new software available.", ""))}
        for source, (os_, part, there, failed, gone) in cases.items():
            with self.subTest(source=source):
                os.remove(self.uc.UPDATE_STATE)
                self.nodes, self.brew = f"laptop | local | {os_} | {source.split()[0]}\n", ""
                self.brew_formulae = source == "brew"
                self.answers = {part: there}
                self.run_on(0, "--record")
                self.assertEqual((self.item()["method"], self.item()["want"]), (source, "-" if source == "softwareupdate" else "1.1"))
                self.answers = {part: failed}
                self.run_on(25, "--record")
                self.run_on(35, "--record")
                self.assertEqual((self.item()["first_seen"], self.item()["state"]), ("2030-01-01", "OVERDUE"))
                self.answers = {part: gone}
                self.run_on(36, "--record")
                self.assertEqual(read_json(self.uc.UPDATE_STATE)["items"], [])

    def test_one_part_without_an_answer_does_not_hold_up_the_rest(self):
        left = lambda: sorted((i["name"], i["first_seen"][-2:]) for i in read_json(self.uc.UPDATE_STATE)["items"])
        self.nodes, self.brew = "laptop | local | macos | uvtool\n", ""
        self.answers = {"uv tool list": (0, "a v1.0\nb v1.0\n", "")}
        self.run_on(0, "--record")
        self.answers, self.latest = {"uv tool list": (0, "a v1.0\nb v1.1\n", "")}, {"a": None}
        self.run_on(5, "--record")
        self.assertEqual(left(), [("a", "01")], "one Python tool that PyPI did not answer for")
        self.nodes = "laptop | local | macos | brew\n"
        self.brew = "example/tools/a (1.0) < 1.1\nb (1.0) < 1.1"
        self.run_on(0, "--record")
        self.answers = {"outdated --formula": (0, "", BREW_UNTRUSTED)}
        self.brew_formulae = True
        self.run_on(5, "--record")
        self.assertEqual(left(), [("example/tools/a", "01")], "a Homebrew tap that is ignored")
        self.nodes, self.brew, self.brew_formulae = "laptop | local | macos | manual\n", "", False
        row = "laptop | /opt/%s | upstream | example/%s | v5\\.[0-9]+\n"
        write(self.uc.BINARIES_CONF, "".join(row % (n, n) for n in "abc"))
        self.uc.github_latest = lambda repo: "v5.2"
        self.answers = {"strings": (0, "v5.1", ""), "#HOME=": (0, "/opt/a\n/opt/b\n/opt/c\n", "")}
        self.run_on(0, "--record")
        self.uc.github_latest = lambda repo: "" if repo.endswith("/a") else "v5.2"
        self.answers.update({"strings /opt/b": (255, "", "closed"), "strings /opt/c": (0, "v5.2", "")})
        self.answers = dict(sorted(self.answers.items(), key=lambda kv: -len(kv[0])))      # the longer key first
        self.run_on(5, "--record")
        self.assertEqual(left(), [("a", "01"), ("b", "01")], "no release found, and a version not read")
        write(self.uc.BINARIES_CONF, row % ("c", "c") + "laptop | /opt/a | upstream\n")
        self.run_on(6, "--record")
        self.assertEqual(left(), [("a", "01"), ("b", "01")], "a registry row that cannot be read")

    def test_an_unread_update_within_its_limit_is_named(self):
        self.asleep = ("laptop",)
        rc, out, body = self.run_on(5, "--always")
        self.assertIn("Within the limit (1): listed below, by computer, except 1 not read this run:\n"
                      "    laptop · brew · tool 1.0 → 1.1", body)

    def test_what_is_no_longer_asked_is_dropped_but_not_for_a_broken_row(self):
        self.nodes = "laptop local macos brew\n"               # its separators lost: nobody checks it
        self.run_on(3)
        self.assertEqual(self.item()["first_seen"], "2030-01-01")
        self.nodes = "laptop | local | macos | !brew\n"
        self.run_on(4)
        self.assertEqual(read_json(self.uc.UPDATE_STATE)["items"], [])

    def test_macos_keeps_its_clock_until_it_is_installed(self):
        self.brew, self.nodes = "", "laptop | local | macos | softwareupdate\n"
        offer = "* Label: macOS Example 15.%s-24X\n\tTitle: macOS Example 15.%s, Version: 15.%s\n"
        self.answers = {"softwareupdate -l": (0, offer % (2, 2, 2), ""), "sw_vers": (0, "15.1\n", "")}
        self.run_on(0, "--record")
        self.answers["softwareupdate -l"] = (0, offer % (3, 3, 3), "")
        rc, out, body = self.run_on(30)
        self.assertIn("macOS Example 15 15.1 → 15.3 · seen 30 day(s) ago", body)
        self.answers["sw_vers"] = (1, "", "")
        rc, out, body = self.run_on(30)
        self.assertIn("macOS Example 15 15.1 → 15.3 · seen 30 day(s) ago", body, "its version not read once")
        self.answers["sw_vers"] = (0, "15.2\n", "")
        self.run_on(31)
        self.assertEqual(self.item("macOS Example 15")["first_seen"], "2030-02-01")

    def test_a_hand_placed_binary_waits_like_the_rest(self):
        self.brew, uc = "", self.uc
        write(uc.BINARIES_CONF, "laptop | /usr/local/bin/gatus | upstream | example/gatus | v5\\.[0-9]+\n")
        self.answers = {"strings": (0, "v5.1", ""), "#HOME=": (0, "/usr/local/bin/gatus\n", "")}
        uc.github_latest = lambda repo: "v5.2"
        self.run_on(0, "--record")
        def down(repo):
            raise OSError("no route")
        uc.github_latest = down
        rc, out, body = self.run_on(30)
        self.assertIn("laptop · binary · gatus v5.1 → v5.2 · seen 30 day(s) ago", body)
        self.decide("laptop | gatus | frozen | the next one needs a new config | 2031-01-01")
        uc.github_latest = lambda repo: "v5.2"
        rc, out, body = self.run_on(31)
        self.assertEqual(body, "", "held: no email")

    def test_a_dry_run_saves_nothing_and_record_sends_nothing(self):
        before = read_json(self.uc.UPDATE_STATE)
        self.brew = ""
        rc, out, body = self.run_on(30, "--dry-run")
        self.assertEqual((rc, body, read_json(self.uc.UPDATE_STATE)), (0, "", before))
        self.assertIn("a dry run saves nothing", out)
        rc, out, body = self.run_on(30, "--record")
        self.assertEqual((rc, body, read_json(self.uc.UPDATE_STATE)["items"]), (0, "", []))
        self.assertIn("== Waiting — 0 OVERDUE", out)
        for other in ("--dry-run", "--security"):
            self.assertEqual(self.run_on(30, "--record", other)[0], 2)

    def test_the_record_lies_beside_the_node_list(self):
        """So a trial with another list does not drop the clocks of the computers that are not in it."""
        self.uc.UPDATE_STATE = ""
        self.run_on(0, "--record")
        self.assertEqual(read_json(os.path.join(self.tmp, "updates.state"))["items"][0]["name"], "tool")

    def test_record_uses_the_limits_of_the_last_digest(self):
        with mock.patch.dict(os.environ, FLEET_LIMIT_ROUTINE="60"):       # set in the timer's plist
            self.run_on(30)
        self.assertIn("0 OVERDUE", self.run_on(35, "--dry-run")[1])
        self.run_on(35, "--record")
        self.assertEqual(self.item()["state"], "behind")
        self.run_on(36)
        self.assertEqual(self.item()["state"], "OVERDUE", "a digest goes by its own settings")

    def test_a_lost_or_broken_record_is_said(self):
        for broken in ("not json", "[]", '{"since": "2030-01-01", "items": [{"name": "tool"}]}',
                       '{"since": "?", "items": []}', '{"since": "2030-01-01", "items": null}'):
            with self.subTest(broken=broken):
                write(self.uc.UPDATE_STATE, broken)
                rc, out, body = self.run_on(30)
                self.assertIn("the record of first days could not be used", body)
                self.assertIn("check errors", self.subject)
                self.assertIn("counting since 2030-01-31", body)
                self.assertEqual(self.item()["first_seen"], "2030-01-31")

    def test_a_record_that_cannot_be_saved_is_an_error(self):
        self.brew = ""
        with mock.patch.object(self.uc.os, "replace", side_effect=OSError("disk full")):
            rc, out, body = self.run_on(3)
            self.assertIn("check errors", self.subject)
            self.assertIn("this record could not be saved (disk full)", body)
            self.assertEqual(self.run_on(3, "--record")[0], 1)
            self.assertIn("NOT saved", self.err)

    def test_the_limits_can_be_changed_but_not_to_nonsense(self):
        with mock.patch.dict(os.environ, FLEET_LIMIT_ROUTINE="0"):
            self.run_on(0)
        self.assertIn("1 OVERDUE", self.subject, "a limit of 0 proves the alarm the same day")
        for wrong in ("30d", "9999999", "-1"):
            with mock.patch.dict(os.environ, FLEET_LIMIT_ROUTINE=wrong):
                self.assertEqual(self.run_on(0)[0], 2)
                self.assertIn(f"FLEET_LIMIT_ROUTINE={wrong!r} is not a number of days", self.err)
                self.assertEqual(self.run_on(0, "--security")[0], 0, "the daily run does not use it")


class UpdatesOverdueCheck(Sandbox):
    """fleet-local-check's `updates` type: the record fleet-update-check saved, read against today."""

    def setUp(self):
        super().setUp()
        self.lc = load(LOCAL_CHECK, "fleet_local_check_updates")
        self.state = os.path.join(self.tmp, "updates.state")

    def check(self, *items, saved=0, arg=" | 8"):
        day = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat() if n is not None else ""
        write(self.state, json.dumps({"since": day(-90), "saved": day(-saved), "items": [
            {"name": n, "role": "laptop", "cls": c, "overdue_from": day(d)} for n, c, d in items]}))
        return self.lc.chk_updates("updates", self.state + arg)[1:]

    def test_red_from_the_first_overdue_day(self):
        self.assertEqual(self.check(("tool", "routine", 1), ("held", "routine", None))[0], True)
        ok, detail = self.check(("tool", "routine", 0), ("later", "routine", 9), ("libfoo", "security", -1))
        self.assertIs(ok, False)
        self.assertIn("2 past the limit: libfoo on laptop (SECURITY), tool on laptop.", detail)
        self.assertNotIn("later", detail)

    def test_a_digest_that_stopped_fails(self):
        self.assertIs(self.check(saved=8)[0], True)
        ok, detail = self.check(saved=9)
        self.assertIs(ok, False)
        self.assertIn("9 day(s) ago", detail)
        self.assertIs(self.check(saved=-2)[0], False, "a record from the future is not a recent one")

    def test_no_record_or_a_broken_one_fails(self):
        self.assertIn("no digest has saved it yet", self.lc.chk_updates("updates", self.state + " | 8")[2])
        for text in ("", "[]", "{}", '{"saved": "2030-01-01", "items": [1]}', '{"saved": "2030-01-01", "items": null}'):
            write(self.state, text)
            self.assertIs(self.lc.chk_updates("updates", self.state + " | 8")[1], False, text)
        self.assertIs(self.check(arg="")[0], False, "no number of days")

    def test_it_reads_what_the_digest_writes(self):
        uc = load(UPDATE_CHECK, "fleet_update_check_writes")
        today = datetime.date.today()
        it = {"role": "laptop", "method": "brew", "name": "tool", "have": "1.0", "want": "1.1", "hold": None,
              "first_seen": (today - datetime.timedelta(days=30)).isoformat(), "flagged": ""}
        uc.save_updates(self.state, [uc.resolve(it, today, uc.LIMITS)], uc.LIMITS, today.isoformat(), today)
        write(os.path.join(self.tmp, "checks"), f"updates | updates overdue | {self.state} | 8\n")
        r = self.run_tool("fleet-local-check", "--config", os.path.join(self.tmp, "checks"), "--dry-run")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("[FAIL] updates overdue: 1 past the limit: tool on laptop", r.stdout)

    def test_no_config_is_exit_2_in_every_tool_not_a_finding(self):
        for tool in ("fleet-local-check", "fleet-install-audit", "fleet-update-check"):
            r = self.run_tool(tool, "--config", os.path.join(self.tmp, "nope.conf"), "--dry-run")
            self.assertEqual(r.returncode, 2, tool)
            self.assertIn("config not found", r.stderr)


class SecurityFlagging(Sandbox):
    """Security-flagged updates (guide § 17) — in-process, with the shell and the network replaced:
    run_on answers per command, fetch_json per URL. No test touches the network."""

    def setUp(self):
        super().setUp()
        self.uc = load(UPDATE_CHECK, "fleet_update_check_security")
        self.uc.DECISIONS_CONF = os.path.join(self.tmp, "no-decisions.conf")
        self.uc.UPDATE_STATE = os.path.join(self.tmp, "updates.state")
        self.uc.SECURITY_STATE = os.path.join(self.tmp, "security.state")

    def node(self, methods, role="gw", os_="linux"):
        return {"role": role, "target": role, "os": os_, "methods": methods}

    def shell(self, answers):
        """run_on stub: the first answer whose key is in the command."""
        def run_on(node, cmd, timeout=300):
            for k, v in answers.items():
                if k in cmd:
                    return v
            return 127, "", "not stubbed"
        self.uc.run_on = run_on

    def web(self, routes):
        """fetch_json stub: a route (substring of the URL, or of the OSV package name) -> reply or exception."""
        def fetch(url, payload=None, timeout=20):
            key = url if payload is None else payload["package"]["name"]
            for k, v in routes.items():
                if k in key:
                    if isinstance(v, Exception):
                        raise v
                    return v
            raise AssertionError("unrouted: " + key)
        self.uc.fetch_json = fetch

    CANARIES = {"requests/2.19.0": {"vulnerabilities": [{"id": "PYSEC-X"}]}, "lodash": {"vulns": [{"id": "GHSA-X"}]}}

    def test_apt_flags_only_the_security_suite_matched_generically(self):
        """Any release's -security suite, not one release's name — the next release must not switch it off."""
        for suite in ("trixie-security", "bookworm-security", "noble-security"):
            with self.subTest(suite=suite):
                sources = f"deb http://deb.example.org/debian-security {suite} main"
                apt = ("Listing...\n" f"openssl/{suite} 3.0.2 amd64 [upgradable from: 3.0.1]\n"
                       "curl/stable 8.2 amd64 [upgradable from: 8.1]\n")
                policy = (f" 500 http://deb.example.org/debian-security {suite}/main amd64 Packages\n"
                          f"     release o=Debian,a={suite},n={suite.split('-')[0]},c=main,b=amd64\n")
                def run_on(node, cmd, timeout=300, sources=sources, apt=apt, policy=policy):
                    if cmd.startswith("grep -rhE"):      # apply the command's OWN pattern to the sources file
                        pattern = cmd.split("'")[1]
                        return (0, sources, "") if re.search(pattern, sources, re.M) else (1, "", "")
                    if cmd == "apt-cache policy":
                        return 0, policy, ""
                    return (0, apt, "") if "apt list" in cmd else (127, "", "")
                self.uc.run_on = run_on
                scan = self.uc.security_scan([self.node(["apt"])], {"gw": True})
                self.assertEqual(scan["signal"]["apt"], "ok", scan["signal"])
                self.assertEqual([i["pkg"] for i in scan["items"]], ["openssl"])

    APT_SOURCES = "deb http://deb.example.org/debian-security trixie-security main"
    APT_POLICY = (" 500 http://deb.example.org/debian-security trixie-security/main amd64 Packages\n"
                  "     release v=13,o=Debian,a=stable-security,n=trixie-security,c=main,b=amd64\n")

    def test_apt_a_line_the_parser_cannot_read_is_unknown(self):
        """A line the pattern missed was silently dropped: an output that changed shape read "ok"."""
        self.shell({"grep -rhE": (0, self.APT_SOURCES, ""), "apt-cache policy": (0, self.APT_POLICY, ""),
                    "apt list": (0, "Listing...\nopenssl/trixie-security 3.0.2 amd64 extra [upgradable from: 3.0.1]\n", "")})
        scan = self.uc.security_scan([self.node(["apt"])], {"gw": True})
        self.assertIn("security flagging broken for apt", scan["signal"]["apt"])
        self.assertNotIn(("gw", "apt"), scan["checked"], "an unread answer must not prune the alert state")

    def test_apt_canary_a_security_suite_whose_index_is_missing_is_unknown(self):
        """Configured is not enough: a suite whose index never arrived flags nothing, every week."""
        self.shell({"grep -rhE": (0, self.APT_SOURCES, ""),
                    "apt-cache policy": (0, " 500 http://deb.example.org/debian trixie/main amd64 Packages\n"
                                            "     release v=13,o=Debian,a=stable,n=trixie,c=main,b=amd64\n", ""),
                    "apt list": (0, "Listing...\n", "")})
        scan = self.uc.security_scan([self.node(["apt"])], {"gw": True})
        self.assertIn("security flagging broken for apt", scan["signal"]["apt"])
        self.assertIn("no -security index", scan["signal"]["apt"])

    def test_apt_without_a_security_suite_is_unknown(self):
        self.shell({"grep -rhE": (1, "", ""), "apt list": (0, "Listing...\n", "")})
        scan = self.uc.security_scan([self.node(["apt"])], {"gw": True})
        self.assertTrue(scan["signal"]["apt"].startswith("UNKNOWN"), scan["signal"])

    def test_a_canary_that_finds_nothing_marks_its_source_broken(self):
        self.shell({"uv tool list": (0, "", ""), "npm ls": (0, "{}", "")})
        self.web({"requests/2.19.0": {"vulnerabilities": []}, "lodash": {"vulns": []}})
        scan = self.uc.security_scan([self.node(["uvtool", "npm"])], {"gw": True})
        self.assertIn("flagging broken for PyPI", scan["signal"]["PyPI"])
        self.assertIn("flagging broken for npm", scan["signal"]["npm"])

    def test_pypi_flags_the_installed_version_and_says_when_no_fix_exists(self):
        self.shell({"uv tool list": (0, "sometool v1.0.0\n- sometool\nfixed v2.0.0\n", ""),
                    "pipx list --short": (0, "othertool 2.0\ngone 0.1\n", "")})
        self.web({**self.CANARIES,
                  "sometool/1.0.0": {"vulnerabilities": [{"id": "PYSEC-1"}]},
                  "sometool/json": {"info": {"version": "1.2.0"}, "vulnerabilities": []},
                  "fixed/2.0.0": {"vulnerabilities": [{"id": "PYSEC-2"}]},
                  "fixed/json": {"info": {"version": "2.0.1"}, "vulnerabilities": [{"id": "PYSEC-2"}]},
                  "othertool/2.0": {"vulnerabilities": [{"id": "PYSEC-3", "withdrawn": "2030-01-01"}]},
                  "gone/0.1": urllib.error.HTTPError("u", 404, "not found", {}, None)})
        scan = self.uc.security_scan([self.node(["uvtool", "pipx"])], {"gw": True})
        items = {i["pkg"]: i for i in scan["items"]}
        self.assertEqual(sorted(items), ["fixed", "sometool"], "a withdrawn advisory is not a vulnerability")
        self.assertEqual(items["sometool"]["to"], "1.2.0")
        self.assertIn("no fixed release yet", items["fixed"]["reason"])
        self.assertTrue(any("gone" in n and "not on PyPI" in n for n in scan["notes"]), scan["notes"])
        self.assertEqual(scan["signal"]["PyPI"], "ok")

    def test_npm_globals_are_checked_against_osv(self):
        self.shell({"npm ls": (0, json.dumps({"dependencies": {"leftpad": {"version": "1.0.0"},
                                                               "nofix": {"version": "2.0.0"}}}), "")})
        fixed = {"vulns": [{"id": "GHSA-1", "affected": [{"package": {"name": "leftpad"},
                                                          "ranges": [{"events": [{"introduced": "0"}, {"fixed": "1.0.3"}]}]}]}]}
        nofix = {"vulns": [{"id": "GHSA-2", "affected": [{"package": {"name": "nofix"},
                                                          "ranges": [{"events": [{"introduced": "0"}]}]}]}]}
        self.web({"lodash": self.CANARIES["lodash"], "leftpad": fixed, "nofix": nofix})
        scan = self.uc.security_scan([self.node(["npm"])], {"gw": True})
        items = {i["pkg"]: i["to"] for i in scan["items"]}
        self.assertEqual(items, {"leftpad": "1.0.3", "nofix": "no fixed release yet"})

    def test_an_unreachable_node_makes_its_sources_unknown(self):
        scan = self.uc.security_scan([self.node(["apt"])], {"gw": False})
        self.assertTrue(scan["signal"]["apt"].startswith("UNKNOWN"))

    def scan_with(self, items, checked=(("gw", "PyPI"),)):
        return {"items": items, "signal": {"PyPI": "ok"}, "notes": [], "checked": set(checked), "no_signal": ["Homebrew"]}

    def test_the_daily_run_alerts_each_new_item_once_and_saves_after_sending(self):
        item = self.uc._item("gw", "pipx", "sometool", "1.0.0", "1.2.0", "installed version has 1 known vulnerability")
        os.environ["FAKE_MAIL_RC"] = "1"
        try:
            self.assertEqual(self.uc.security_run(self.scan_with([item]), self.fake), 1)
        finally:
            del os.environ["FAKE_MAIL_RC"]
        self.assertFalse(os.path.exists(self.uc.SECURITY_STATE), "a failed send must leave the state unsaved")
        self.assertEqual(self.uc.security_run(self.scan_with([item]), self.fake), 0)
        self.assertEqual(self.uc.security_run(self.scan_with([item]), self.fake), 0)
        sent = [m for m in self.mails() if m["rc"] == 0]
        self.assertEqual(len(sent), 2, "the failed send was retried, then nothing new: no third mail")
        self.assertTrue(sent[-1]["subject"].startswith("[Fleet/Alert/Updates] 1 security update(s)"), sent[-1])

    def test_a_fixed_item_is_forgotten_only_when_its_source_answered(self):
        item = self.uc._item("gw", "pipx", "sometool", "1.0.0", "1.2.0", "r")
        self.uc.security_run(self.scan_with([item]), self.fake)
        self.uc.security_run(self.scan_with([], checked=()), self.fake)          # PyPI did not answer
        self.assertIn(item["key"], self.uc.load_security_state()["alerted"])
        self.uc.security_run(self.scan_with([], checked=[("gw", "PyPI")]), self.fake)   # it answered: fixed
        self.assertNotIn(item["key"], self.uc.load_security_state()["alerted"])

    def test_the_digest_names_what_cannot_be_flagged_and_a_stopped_daily_run(self):
        lines, count, errs = self.uc.security_digest_block(self.scan_with([]))
        self.assertIn("Homebrew", "\n".join(lines))
        self.assertTrue(any("never recorded a run" in e for e in errs), errs)
        st = self.uc.load_security_state()
        st["last_run"] = (datetime.datetime.now() - datetime.timedelta(days=3)).isoformat(timespec="minutes")
        self.uc.save_security_state(st)
        errs = self.uc.security_digest_block(self.scan_with([]))[2]
        self.assertTrue(any("3 days ago" in e for e in errs), errs)


class UpdateCheckReachability(Sandbox):
    def test_unreachable_node_is_skipped_not_an_error(self):
        conf = os.path.join(self.tmp, "fleet-nodes.conf")
        write(conf, "gateway | nohost.invalid | linux | apt\n")
        r = self.run_tool("fleet-update-check", "--config", conf, "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("gateway (linux) — unreachable, skipped", r.stdout)
        self.assertIn("gateway skipped", r.stdout)
        self.assertNotIn("method discovery failed", r.stdout)


class ContainerCheck(unittest.TestCase):
    """Registries, variants, pins, floating tags and exit codes — the network replaced."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fleet-cc-test-")
        self.cc = load(os.path.join(TOOLS, "fleet-container-check"), "fleet_container_check_under_test")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_split_ref(self):
        cases = {"caddy:2.10-alpine": ("docker.io", "library/caddy", "2.10-alpine"),
                 "grafana/grafana:12.0.0": ("docker.io", "grafana/grafana", "12.0.0"),
                 "docker.io/library/nginx:1.27": ("docker.io", "library/nginx", "1.27"),
                 "ghcr.io/org/app:v1.2.3": ("ghcr.io", "org/app", "v1.2.3"),
                 "lscr.io/linuxserver/nginx:1.26.2": ("lscr.io", "linuxserver/nginx", "1.26.2"),
                 "quay.io/prometheus/node-exporter:v1.8.0": ("quay.io", "prometheus/node-exporter", "v1.8.0"),
                 "registry.local:5000/team/svc:2.0": ("registry.local:5000", "team/svc", "2.0"),
                 "app": ("docker.io", "library/app", "")}
        for ref, want in cases.items():
            with self.subTest(ref=ref):
                self.assertEqual(self.cc.split_ref(ref), want)

    def test_variants_and_floating_tags(self):
        cc = self.cc
        tags = ["5.12-apache", "5.13-apache", "5.13.0-apache", "5.14-fpm", "6.0-fpm"]
        cc.tags_dockerhub = lambda repo: tags
        self.assertEqual(cc.newest("docker.io", "library/matomo", "apache", 2), "5.13-apache",
                         "same variant only; same component count preferred")
        self.assertTrue(cc.is_behind("2.10-alpine", "2.11.4-alpine"), "a real minor bump is behind")
        self.assertFalse(cc.is_behind("3.14-alpine", "3.14.7-alpine"), "a floating tag is not stale")
        self.assertFalse(cc.is_behind("1.2.3", "1.2.3"))
        self.assertEqual(cc.parse_tag("mysql-v2.19.0"), ((2, 19, 0), "mysql", 3))
        self.assertIsNone(cc.parse_tag("latest"))

    def test_scan_pins_errors_and_skips(self):
        compose = os.path.join(self.tmp, "compose.yaml")
        write(compose, "services:\n"
                       "  web:\n    image: caddy:2.10-alpine\n"
                       "  db:\n    # pin: LTS track, majors migrate the schema\n    image: mysql:8.4\n"
                       "  py:\n    image: python:3.14-alpine\n"
                       "  bad:\n    image: example/broken:1.0\n"
                       "  moving:\n    image: app:latest\n"
                       "  quoted:\n    image: \"ghcr.io/org/app:v1.2.3\"\n")
        answers = {"library/caddy": "2.11.4-alpine", "library/mysql": "9.1", "library/python": "3.14.7-alpine",
                   "org/app": "v1.2.3"}
        def lookup(registry, repo, variant, parts):
            if repo == "example/broken":
                raise RuntimeError("registry said no")
            return answers[repo]
        rows = {r["image"]: r for r in self.cc.scan(compose, set(), [], lookup=lookup)}
        self.assertTrue(rows["docker.io/library/caddy"]["outdated"])
        self.assertFalse(rows["docker.io/library/mysql"]["outdated"], "an intentional pin is not an update")
        self.assertEqual(rows["docker.io/library/mysql"]["pinned"], "LTS track, majors migrate the schema")
        self.assertFalse(rows["docker.io/library/python"]["outdated"], "floating tag")
        self.assertIn("error", rows["docker.io/example/broken"])
        self.assertIn("not compared", rows["docker.io/library/app"]["unversioned"], "latest: listed, not compared")
        self.assertFalse(rows["ghcr.io/org/app"]["outdated"])

    def test_hyphenated_variants_are_compared(self):
        """Common, fully pinned tags whose variant has a hyphen never parsed, so they rotted unseen."""
        cc = self.cc
        self.assertEqual(cc.parse_tag("3.12.7-slim-bookworm"), ((3, 12, 7), "slim-bookworm", 3))
        self.assertEqual(cc.parse_tag("20.18.0-bookworm-slim"), ((20, 18, 0), "bookworm-slim", 3))
        self.assertEqual(cc.parse_tag("1.27.2-alpine-slim"), ((1, 27, 2), "alpine-slim", 3))
        compose = os.path.join(self.tmp, "compose.yaml")
        write(compose, "services:\n  py:\n    image: python:3.12.7-slim-bookworm\n"
                       "  node:\n    image: node:20.18.0-bookworm-slim\n")
        newer = {"library/python": "3.13.1-slim-bookworm", "library/node": "20.18.0-bookworm-slim"}
        seen = []
        def lookup(registry, repo, variant, parts):
            seen.append(variant)
            return newer[repo]
        rows = {r["image"]: r for r in cc.scan(compose, set(), [], lookup=lookup)}
        self.assertTrue(rows["docker.io/library/python"]["outdated"])
        self.assertFalse(rows["docker.io/library/node"]["outdated"])
        self.assertEqual(seen, ["slim-bookworm", "bookworm-slim"], "compared within the same variant")

    def test_a_registry_with_no_tag_of_the_variant_is_an_error_not_ok(self):
        """newest() found no candidate -> is_behind(tag, None) was False -> "[ok]", exit 0."""
        cc = self.cc
        compose = os.path.join(self.tmp, "compose.yaml")
        write(compose, "services:\n  db:\n    image: postgres:16.4\n")
        cc.tags_dockerhub = lambda repo: []                  # an empty or changed tag list
        out, argv = io.StringIO(), sys.argv
        try:
            sys.argv = ["fleet-container-check", "--compose", compose]
            with contextlib.redirect_stdout(out):
                rc = cc.main()
        finally:
            sys.argv = argv
        self.assertEqual(rc, 2, out.getvalue())
        self.assertIn("check FAILED", out.getvalue())
        self.assertNotIn("[ok]", out.getvalue())

    def test_a_pin_ends_at_the_next_line_that_is_not_a_comment(self):
        """A pin above a build-only service carried over to the next service's image, hiding its update."""
        compose = os.path.join(self.tmp, "compose.yaml")
        write(compose, "services:\n"
                       "  builder:\n    # pin: LTS track, revisit 2999-01-01\n    build: .\n"
                       "  web:\n    image: nginx:1.25.0\n"
                       "  db:\n    # pin: LTS track, revisit 2999-01-01\n    # another comment\n    image: mysql:8.4\n")
        rows = {r["image"]: r for r in self.cc.scan(compose, set(), [], lookup=lambda *a: "9.9.0" if a[1] == "library/mysql" else "1.29.0")}
        self.assertIsNone(rows["docker.io/library/nginx"]["pinned"])
        self.assertTrue(rows["docker.io/library/nginx"]["outdated"])
        self.assertEqual(rows["docker.io/library/mysql"]["pinned"], "LTS track, revisit 2999-01-01",
                         "a comment between the pin and its image is fine")

    def test_one_pin_per_image_a_copy_holds_the_service_left_behind(self):
        """The check reads each image once, so a pin copied onto a second service is ignored while the two
        match; once they diverge, the copy holds the one left behind. A plain comment there leaves it counted."""
        pin = "    # pin: held for a plugin, revisit 2999-01-01\n"
        def scan(b_comment, a_tag, b_tag="6.78.0"):
            compose = os.path.join(self.tmp, "compose.yaml")
            write(compose, "services:\n  a:\n" + pin + f"    image: ghost:{a_tag}\n"
                           "  b:\n" + b_comment + f"    image: ghost:{b_tag}\n")
            return self.cc.scan(compose, set(), [], lookup=lambda *a: "6.90.0")
        self.assertEqual(len(scan(pin, "6.78.0")), 1, "the same image twice is read once: the copied pin is never read")
        held = {r["current"]: r for r in scan(pin, "6.80.0")}
        self.assertTrue(held["6.78.0"]["pinned"], "diverged, the copied pin holds the service left behind")
        plain = {r["current"]: r for r in scan("    # same version as service a's pin\n", "6.80.0")}
        self.assertIsNone(plain["6.78.0"]["pinned"], "a plain comment is not a pin")
        self.assertTrue(plain["6.78.0"]["outdated"], "so the service left behind is counted as an update")

    def test_floating_untagged_and_digest_images_are_listed_not_dropped(self):
        cc = self.cc
        self.assertEqual(cc.split_ref("postgres:16.4@sha256:" + "a" * 64), ("docker.io", "library/postgres", "16.4"))
        self.assertEqual(cc.split_ref("ghcr.io/org/app@sha256:" + "b" * 64), ("ghcr.io", "org/app", ""))
        compose = os.path.join(self.tmp, "compose.yaml")
        write(compose, "services:\n"
                       "  a:\n    image: app:latest\n"
                       "  b:\n    image: redis\n"
                       "  c:\n    image: ghcr.io/org/app@sha256:" + "b" * 64 + "\n"
                       "  d:\n    image: example/svc:${SVC_TAG}\n"
                       "  e:\n    image: postgres:16.4@sha256:" + "a" * 64 + "\n")
        cc.newest = lambda registry, repo, variant, parts: "16.6"
        out, argv = io.StringIO(), sys.argv
        try:
            sys.argv = ["fleet-container-check", "--compose", compose, "--json"]
            with contextlib.redirect_stdout(out):
                rc = cc.main()
            doc = json.loads(out.getvalue())
            sys.argv = ["fleet-container-check", "--compose", compose]
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                cc.main()
        finally:
            sys.argv = argv
        why = {r["image"]: r.get("unversioned", "") for r in doc["images"]}
        self.assertIn("no version tag", why["docker.io/library/app"])
        self.assertIn("untagged", why["docker.io/library/redis"])
        self.assertIn("digest-pinned", why["ghcr.io/org/app"])
        self.assertIn("variable", why["docker.io/example/svc"])
        self.assertEqual(why["docker.io/library/postgres"], "", "a version tag with a digest is compared by its tag")
        self.assertEqual(doc["counts"]["not_compared"], 4)
        self.assertEqual(rc, 1, "postgres 16.4 -> 16.6 is an update; the unversioned rows are not errors")
        self.assertIn("4 not compared (no version tag)", out.getvalue())
        self.assertEqual(out.getvalue().count("— not compared"), 4)

    def test_a_pin_carries_a_revisit_date(self):
        cc = self.cc
        compose = os.path.join(self.tmp, "compose.yaml")
        write(compose, "services:\n"
                       "  a:\n    # pin: LTS track\n    image: mysql:8.4\n"
                       "  b:\n    # pin: LTS track, revisit 2000-01-01\n    image: postgres:16.4\n"
                       "  c:\n    # pin: LTS track, revisit 2999-01-01\n    image: redis:7.2\n")
        rows = {r["image"]: r for r in cc.scan(compose, set(), [], lookup=lambda *a: "99.0")}
        self.assertTrue(rows["docker.io/library/mysql"].get("pin_no_revisit"), "the old form is accepted, and listed")
        self.assertEqual(rows["docker.io/library/postgres"].get("pin_revisit_due"), "2000-01-01")
        self.assertFalse(rows["docker.io/library/redis"].get("pin_no_revisit") or rows["docker.io/library/redis"].get("pin_revisit_due"))
        self.assertFalse(any(r["outdated"] for r in rows.values()), "a pin still holds the update back")
        cc.newest = lambda *a: "99.0"
        out, argv = io.StringIO(), sys.argv
        try:
            sys.argv = ["fleet-container-check", "--compose", compose]
            with contextlib.redirect_stdout(out):
                rc = cc.main()
        finally:
            sys.argv = argv
        self.assertEqual(rc, 1, "a pin to review is a finding, not an error")
        self.assertIn("1 pin(s) due for review, 1 pin(s) with no revisit date", out.getvalue())

    def test_docstrings_claim_only_what_the_tools_do(self):
        """A floating tag is today's version only when pulled; non-version tags are listed, not skipped;
        the update checker reads with Homebrew's auto-update off."""
        self.assertNotIn("IS today's", self.cc.__doc__)
        self.assertNotIn("are skipped", self.cc.__doc__)
        self.assertIn("only when it is PULLED", self.cc.__doc__)
        uc = load(os.path.join(TOOLS, "fleet-update-check"), "fleet_update_check_doc")
        self.assertIn("HOMEBREW_NO_AUTO_UPDATE=1", uc.__doc__)
        self.assertNotIn("--refresh also refreshes indexes first", uc.__doc__)

    def test_oci_anonymous_token_flow(self):
        cc = self.cc
        calls = []
        class Resp:
            def __init__(self, body): self.body = json.dumps(body).encode()
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, *a): return self.body
        def urlopen(req, timeout=15):
            url, auth = req.full_url, req.headers.get("Authorization")
            calls.append((url, auth))
            if url.startswith("https://quay.io/v2/auth?"):      # the realm the challenge advertised
                return Resp({"token": "anon"})
            if auth != "Bearer anon":
                import email.message, io
                h = email.message.Message()
                h["WWW-Authenticate"] = 'Bearer realm="https://quay.io/v2/auth",service="quay.io",scope="repository:p/n:pull"'
                raise urllib.error.HTTPError(url, 401, "Unauthorized", h, io.BytesIO(b""))
            return Resp({"tags": ["v1.8.0", "v1.12.1"]})
        cc.urllib.request.urlopen = urlopen
        self.assertEqual(cc.tags_oci("quay.io", "p/n"), ["v1.8.0", "v1.12.1"])
        self.assertTrue(any("quay.io/v2/auth" in u and "scope=" in u for u, _ in calls), calls)

    def test_non_docker_hub_registries_use_the_oci_client(self):
        cc = self.cc
        cc.tags_dockerhub = lambda repo: self.fail(f"{repo} must not be looked up on Docker Hub")
        cc.tags_oci = lambda registry, repo: ["v1.8.0", "v1.12.1"]
        for registry in ("quay.io", "lscr.io", "ghcr.io", "registry.local:5000"):
            with self.subTest(registry=registry):
                self.assertEqual(cc.newest(registry, "p/n", "", 3), "v1.12.1")

    def test_exit_code_reflects_errors_and_updates(self):
        cc = self.cc
        compose = os.path.join(self.tmp, "compose.yaml")
        write(compose, "services:\n  x:\n    image: example/app:1.0\n")
        argv = sys.argv
        try:
            sys.argv = ["fleet-container-check", "--compose", compose]
            cc.newest = lambda *a: (_ for _ in ()).throw(RuntimeError("registry down"))
            with open(os.devnull, "w") as null, contextlib.redirect_stdout(null):
                self.assertEqual(cc.main(), 2, "a failed check is an error, never 'current'")
                cc.newest = lambda *a: "1.1"
                self.assertEqual(cc.main(), 1)
                cc.newest = lambda *a: "1.0"
                self.assertEqual(cc.main(), 0)
        finally:
            sys.argv = argv

    def run_cc(self, *args):
        env = dict(os.environ, HOME=self.tmp, PYTHONDONTWRITEBYTECODE="1")
        env.pop("FLEET_COMPOSES", None)
        return subprocess.run([sys.executable, os.path.join(TOOLS, "fleet-container-check"), *args],
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, timeout=60)

    def test_registry_discovery_and_exit_codes(self):
        cfg = os.path.join(self.tmp, ".config", "fleet-monitoring")
        os.makedirs(cfg)
        for stack in ("a", "b"):
            os.makedirs(os.path.join(self.tmp, stack))
            write(os.path.join(self.tmp, stack, "compose.yaml"), "services:\n  x:\n    image: app:latest\n")
        r = self.run_cc()
        self.assertEqual(r.returncode, 2, "no registry file: nothing checked is an error, not 'current'")
        self.assertIn("register your compose stacks", r.stdout)
        write(os.path.join(cfg, "fleet-composes.conf"), "~/a/compose.yaml\n")
        r = self.run_cc()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("UNREGISTERED", r.stdout)
        self.assertIn(os.path.join(self.tmp, "b", "compose.yaml"), r.stdout)
        write(os.path.join(cfg, "fleet-composes.conf"), "~/a/compose.yaml\n~/b/compose.yaml\n~/gone/compose.yaml\n")
        r = self.run_cc()
        self.assertEqual(r.returncode, 2)
        self.assertIn("registered but MISSING", r.stdout)

    def test_an_empty_registry_is_nothing_to_check_not_an_unexplained_error(self):
        """A fleet with no containers got exit 2, with no reason, every week."""
        cfg = os.path.join(self.tmp, ".config", "fleet-monitoring")
        os.makedirs(cfg)
        write(os.path.join(cfg, "fleet-composes.conf"), "# no containers on this fleet\n")
        r = self.run_cc()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("no compose stack is registered", r.stdout)
        # ... but with a stack discovered and not registered, it must not ALSO say there is nothing to check.
        os.makedirs(os.path.join(self.tmp, "app"))
        write(os.path.join(self.tmp, "app", "compose.yaml"), "services:\n  app:\n    image: nginx:1.25.0\n")
        r = self.run_cc()
        self.assertIn("UNREGISTERED", r.stdout)
        self.assertNotIn("no container images to check", r.stdout)


class UpdateCheckFoldsContainerErrors(Sandbox):
    def test_container_check_error_is_reported_not_swallowed(self):
        bindir = os.path.join(self.home, ".local", "bin")
        os.makedirs(bindir)
        write(os.path.join(bindir, "fleet-container-check"), "#!/bin/sh\necho 'Pinned container images'\necho 'boom' >&2\nexit 2\n")
        os.chmod(os.path.join(bindir, "fleet-container-check"), 0o755)
        conf = os.path.join(self.tmp, "fleet-nodes.conf")
        write(conf, "# no nodes\n")
        r = self.run_tool("fleet-update-check", "--config", conf)
        self.assertEqual(r.returncode, 0, r.stderr)
        subj = self.mails()[0]["subject"]
        self.assertIn("check errors", subj, "exit 2 from the container check must surface as an error")
        self.assertIn("container check exited 2", self.mails()[0]["argv"][-1])

    def test_a_container_error_with_nothing_on_stderr_still_says_where_to_look(self):
        bindir = os.path.join(self.home, ".local", "bin")
        os.makedirs(bindir)
        write(os.path.join(bindir, "fleet-container-check"), "#!/bin/sh\necho '  [!]  registered but MISSING: x'\nexit 2\n")
        os.chmod(os.path.join(bindir, "fleet-container-check"), 0o755)
        conf = os.path.join(self.tmp, "fleet-nodes.conf")
        write(conf, "# no nodes\n")
        r = self.run_tool("fleet-update-check", "--config", conf)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("container check exited 2: (nothing on stderr — see its output above)", self.mails()[0]["argv"][-1])

# ---- Backups: the read-back check and the independent comparison (guide example B21) ----------------
# --mutants builds a broken copy of a tool and points these paths at it, so the same tests must then fail.
UPDATE_CHECK = os.environ.get("TEST_FLEET_UPDATE_CHECK", os.path.join(TOOLS, "fleet-update-check"))
LOCAL_CHECK = os.environ.get("TEST_FLEET_LOCAL_CHECK", os.path.join(TOOLS, "fleet-local-check"))
BACKUP_COMPARE = os.environ.get("TEST_BACKUP_COMPARE", os.path.join(TOOLS, "backup-compare"))
FLEET_BACKUP = os.environ.get("TEST_FLEET_BACKUP", os.path.join(TOOLS, "fleet-backup"))
GOOD_RUN = {"state": "done", "result": "ok", "listings_match": "yes", "uploaded": "12", "verified": "12"}


def iso(hours_ago, now=None):
    t = (now or time.time()) - hours_ago * 3600
    return datetime.datetime.fromtimestamp(t).astimezone().isoformat(timespec="seconds")


def fake_ssh(tmp):
    """A PATH holding an `ssh` that runs the tool's real remote script locally (FAKE_SSH_RC: unreachable)."""
    bin_dir = os.path.join(tmp, "bin")
    os.makedirs(bin_dir, exist_ok=True)
    write(os.path.join(bin_dir, "ssh"), textwrap.dedent("""\
        #!/bin/sh
        [ -n "$FAKE_SSH_RC" ] && { echo "ssh: connect to host gw: Connection refused" >&2; exit "$FAKE_SSH_RC"; }
        for last; do :; done
        exec sh -c "$last"
        """))
    os.chmod(os.path.join(bin_dir, "ssh"), 0o755)
    return bin_dir + os.pathsep + os.environ["PATH"]


class BackupReadBack(unittest.TestCase):
    """`backup` rows: the backup's own status file, read every run."""

    def setUp(self):
        self.lc = load(LOCAL_CHECK, "fleet_local_check_backup")
        self.now = time.time()
        self.tmp = tempfile.mkdtemp(prefix="backup-readback-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def v(self, st, limit=36, stall=6):
        return self.lc.backup_verdict("b", st, self.now, limit, stall)

    def test_ok_counts_only_with_its_proof(self):
        done = dict(GOOD_RUN, finished=iso(2, self.now))
        self.assertEqual(self.v(done)[1:], (True, f"ok at {done['finished']}: 12 uploaded, 12 verified"))
        for key in ("listings_match", "uploaded", "verified"):
            with self.subTest(without=key):
                st = dict(done)
                del st[key]
                r = self.v(st)
                self.assertIs(r[1], False)
                self.assertIn(f"says ok without its proof (no {key})", r[2])
        for change, why in [({"listings_match": "no"}, "listings_match=no"),
                            ({"verified": "11"}, "only 11 of its 12 uploads were verified"),
                            ({"uploaded": "twelve"}, "are not both counts")]:
            with self.subTest(change=change):
                r = self.v(dict(done, **change))
                self.assertIs(r[1], False)
                self.assertIn(why, r[2])
        self.assertIs(self.v(dict(done, verified="15"))[1], True,
                      "more verified than uploaded is fine: files carried over from a stopped run")

    def test_a_failed_result_fails_and_says_why(self):
        r = self.v(dict(GOOD_RUN, result="failed", why="deletions held: over the limit", finished=iso(1, self.now)))
        self.assertIs(r[1], False)
        self.assertIn("result failed; deletions held: over the limit", r[2])
        self.assertIs(self.v(dict(GOOD_RUN, result="dry-run", finished=iso(1, self.now)))[1], False,
                      "a dry run is not a backup")

    def test_a_stalled_run_fails_and_a_progressing_one_passes(self):
        running = {"state": "running", "started": iso(50, self.now)}
        self.assertIs(self.v(dict(running, progress_updated=iso(1, self.now)))[1], True,
                      "a run of several days that is still moving is fine")
        r = self.v(dict(running, progress_updated=iso(7, self.now)))
        self.assertIs(r[1], False)
        self.assertIn("nothing has moved for 7 h (limit 6 h) — stuck?", r[2])
        self.assertIs(self.v(dict(running, progress_updated=iso(7, self.now)), stall=12)[1], True)
        self.assertIs(self.v(running)[1], False, "no progress time: its start time counts, and 50 h is stalled")
        self.assertIn("cannot be read", self.v(dict(running, progress_updated="soon"))[2])

    def test_a_stale_ok_fails(self):
        r = self.v(dict(GOOD_RUN, finished=iso(40, self.now)))
        self.assertIs(r[1], False)
        self.assertIn("40 h ago — over the 36 h limit", r[2])
        self.assertIs(self.v(dict(GOOD_RUN, finished="yesterday"))[1], False, "an unreadable finish time is not fresh")

    def test_what_it_does_not_know_fails(self):
        self.assertIs(self.v({})[1], False)
        self.assertIs(self.v({"state": "paused"})[1], False)

    def test_z_and_an_offset_without_a_colon_read_on_an_old_python(self):
        """Python before 3.11 reads neither; CI runs 3.12, so its parser is made to refuse them as 3.9's does."""
        t = datetime.datetime.fromtimestamp(self.now - 3600, datetime.timezone.utc)
        z, nocolon = t.strftime("%Y-%m-%dT%H:%M:%SZ"), t.strftime("%Y-%m-%dT%H:%M:%S+0000")
        real = datetime.datetime

        class OldParser(real):
            @classmethod
            def fromisoformat(cls, s):
                if s.endswith("Z") or re.search(r"[+-]\d{4}$", s):
                    raise ValueError(f"Invalid isoformat string: {s!r}")
                return real.fromisoformat(s)

        with mock.patch.object(self.lc.datetime, "datetime", OldParser):
            for when in (z, nocolon):
                with self.subTest(finished=when):
                    self.assertIs(self.v(dict(GOOD_RUN, finished=when))[1], True)

    def test_a_utc_time_with_z_reads_and_a_future_time_does_not_pass(self):
        z = datetime.datetime.fromtimestamp(self.now - 3600, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertIs(self.v(dict(GOOD_RUN, finished=z))[1], True, "date -u +%FT%TZ must read on any Python 3")
        r = self.v(dict(GOOD_RUN, finished=iso(-24, self.now)))
        self.assertEqual((r[1], "is in the future" in r[2]), (False, True), "a future time would pass for ever")
        self.assertIs(self.v({"state": "running", "started": iso(50, self.now), "progress_updated": iso(-5, self.now)})[1],
                      False, "a future progress time never stalls, so it must not pass")
        self.assertIs(self.v(dict(GOOD_RUN, finished=iso(-0.05, self.now)))[1], True, "minutes of clock drift are fine")

    def status(self, fields, name="st atus.txt"):
        path = os.path.join(self.tmp, name)                     # a space: it must survive the SSH quoting
        write(path, "".join(f"{k}={v}\n" for k, v in fields.items()))
        return path

    def test_read_from_a_file(self):
        path = self.status(dict(GOOD_RUN, finished=iso(1)))
        self.assertIs(self.lc.chk_backup("b", f"{path} | 36")[1], True)
        r = self.lc.chk_backup("b", f"{self.tmp}/none.txt | 36")
        self.assertEqual(r[1:], (False, f"{self.tmp}/none.txt does not exist — no run has been recorded"))
        self.assertIs(self.lc.chk_backup("b", f"{path} | a day")[1], False, "a limit that is not a number fails")
        path = self.status({"state": "running", "started": iso(20), "progress_updated": iso(8)})
        self.assertIs(self.lc.chk_backup("b", f"{path} | 36")[1], False)
        self.assertIs(self.lc.chk_backup("b", f"{path} | 36 | 12")[1], True, "the stall limit is the row's fourth field")

    def test_read_from_another_node(self):
        """host:path through a fake ssh that runs the tool's real remote script, so its quoting and branches run."""
        path = self.status(dict(GOOD_RUN, finished=iso(1)))
        with mock.patch.dict(os.environ, {"PATH": fake_ssh(self.tmp)}):
            self.assertIs(self.lc.chk_backup("b", f"gw:{path} | 36")[1], True)
            r = self.lc.chk_backup("b", f"gw:{self.tmp}/none.txt | 36")
            self.assertIs(r[1], False, "a missing file on a node that answered is a failure")
            with mock.patch.dict(os.environ, {"FAKE_SSH_RC": "255"}):
                r = self.lc.chk_backup("b", f"gw:{path} | 36")
            self.assertIs(r[1], None, "a node that cannot be reached is UNKNOWN, never a failure or a pass")
            self.assertIn("could not reach gw", r[2])
            os.chmod(path, 0)
            try:
                if not os.access(path, os.R_OK):                  # root reads anything
                    r = self.lc.chk_backup("b", f"gw:{path} | 36")
                    self.assertEqual((r[1], "cannot read it on gw" in r[2]), (None, True))
            finally:
                os.chmod(path, 0o644)


class BackupComparisonReader(unittest.TestCase):
    """`backup-compare` rows: the state backup-compare writes."""

    def setUp(self):
        self.lc = load(LOCAL_CHECK, "fleet_local_check_compare")
        self.now = time.time()
        self.good = {"when": iso(24, self.now), "ok": True, "source_files": 100, "pending_new": 2}

    def v(self, c, days=8):
        return self.lc.compare_verdict("c", c, self.now, days)

    def test_a_clean_comparison_passes(self):
        r = self.v(self.good)
        self.assertIs(r[1], True)
        self.assertIn("100 files in the source; every one past its grace period is in the store at the right size, "
                      "and 2 newer ones are not yet due", r[2])
        self.assertNotIn("Standard", r[2], "a ceiling not configured is not reported")
        r = self.v(dict(self.good, standard_gb=0.4, standard_max_gb=5))
        self.assertEqual((r[1], r[2].endswith("Standard tier 0.4 GB (ceiling 5)")), (True, True))

    def test_a_comparison_that_stopped_running_fails(self):
        r = self.v(dict(self.good, when=iso(9 * 24, self.now)))
        self.assertIs(r[1], False)
        self.assertIn("over 8 days ago — is its schedule still running?", r[2])
        self.assertIs(self.v(dict(self.good, when="last week"))[1], False)

    def test_problems_fail_with_their_counts(self):
        r = self.v(dict(self.good, ok=False, missing=3, missing_first=["Movies/a.mkv"], size_differs=1,
                        size_differs_first=["Movies/b.mkv"]))
        self.assertIs(r[1], False)
        self.assertIn("3 source file(s) missing from the store (first: Movies/a.mkv); "
                      "1 stored at the wrong size (first: Movies/b.mkv)", r[2])
        self.assertIn("no reason recorded", self.v(dict(self.good, ok=False))[2])
        self.assertIn("the comparison failed: RuntimeError: x", self.v(dict(self.good, ok=False, error="RuntimeError: x"))[2])
        r = self.v(dict(self.good, ok=False, standard_gb=6.0, standard_max_gb=5, standard_over="6.0 GB over"))
        self.assertEqual((r[1], "6.0 GB over" in r[2]), (False, True))

    def test_no_files_compared_or_most_files_new_fails(self):
        r = self.v(dict(self.good, source_files=0))
        self.assertEqual((r[1], "compared no source files" in r[2]), (False, True))
        r = self.v(dict(self.good, ok=False, recent_over="90 of 100 files changed inside the grace period"))
        self.assertEqual((r[1], "90 of 100" in r[2]), (False, True))

    def test_an_unreadable_standard_tier_size_is_unknown(self):
        r = self.v(dict(self.good, standard_gb=None, standard_max_gb=5, standard_error="aws cloudwatch exited 255"))
        self.assertIs(r[1], None, "unreadable is UNKNOWN, never fine")
        self.assertIn("so old versions could not be checked for", r[2])

    def test_read_from_a_file(self):
        tmp = tempfile.mkdtemp(prefix="compare-reader-")
        self.addCleanup(shutil.rmtree, tmp, True)
        path = os.path.join(tmp, "state")
        self.assertIn("no comparison has run yet", self.lc.chk_backup_compare("c", f"{path} | 8")[2])
        write(path, "{half a file")
        self.assertIs(self.lc.chk_backup_compare("c", f"{path} | 8")[1], False)
        write(path, json.dumps(dict(self.good, when=iso(1))))
        self.assertIs(self.lc.chk_backup_compare("c", f"{path} | 8")[1], True)
        self.assertIs(self.lc.chk_backup_compare("c", f"{path} | a week")[1], False)


class BackupRowsInAConfig(LocalCheckBase):
    def test_both_rows_parse_and_run(self):
        st, cmp_state = os.path.join(self.tmp, "status.txt"), os.path.join(self.tmp, "compare.state")
        write(st, "".join(f"{k}={v}\n" for k, v in dict(GOOD_RUN, finished=iso(1)).items()))
        write(cmp_state, json.dumps({"when": iso(1), "ok": True, "source_files": 3, "pending_new": 0}))
        self.write_conf([f"backup | nightly backup | {st} | 36", f"backup-compare | weekly comparison | {cmp_state} | 8"])
        out = self.check("--dry-run").stdout
        self.assertIn("[OK  ] nightly backup: ok at", out)
        self.assertIn("[OK  ] weekly comparison:", out)


FAKE_AWS = """#!{python}
import json, os, sys
with open(os.environ["FAKE_AWS_LOG"], "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\\n")
if sys.argv[1:3] == ["s3api", "list-objects-v2"]:
    out = os.environ.get("FAKE_AWS_LIST", "null")
    if out == "FAIL":
        sys.exit("An error occurred (AccessDenied) when calling the ListObjectsV2 operation")
    print(out)
elif sys.argv[1:3] == ["cloudwatch", "get-metric-statistics"]:
    gb = os.environ.get("FAKE_AWS_GB", "")
    if gb == "FAIL":
        sys.exit("Could not connect to the endpoint URL")
    print(json.dumps({{"Datapoints": [{{"Timestamp": "2030-01-14T00:00:00Z", "Average": float(gb) * 1e9}}] if gb else []}}))
else:
    sys.exit(2)
"""


class BackupCompare(unittest.TestCase):
    """backup-compare: the comparison in-process, then whole runs through a fake `aws` that records its arguments."""

    def setUp(self):
        self.bc = load(BACKUP_COMPARE, "backup_compare_under_test")
        self.now = time.time()
        self.old, self.new = self.now - 72 * 3600, self.now - 3600
        self.tmp = tempfile.mkdtemp(prefix="backup-compare-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def cmp(self, source, store, rules=(), ic=False):
        return self.bc.compare(source, store, list(rules), self.now, 48, ic)

    def test_a_name_in_two_unicode_forms_counts_once(self):
        composed, decomposed = "café.jpg", "café.jpg"
        r = self.cmp({composed: (10, self.old)}, {decomposed: 10})
        self.assertEqual((r["ok"], r["missing"], r["only_in_store"]), (True, 0, 0))
        r = self.cmp({decomposed: (10, self.old), composed: (10, self.old)}, {composed: 10})
        self.assertEqual(r["source_files"], 1)

    def test_the_grace_period_runs_from_the_change_time(self):
        r = self.cmp({"new.mkv": (5, self.new), "old.mkv": (5, self.old)}, {})
        self.assertEqual((r["ok"], r["missing_first"], r["pending_new"]), (False, ["old.mkv"], 1))
        r = self.cmp({"new.mkv": (5, self.new), "old.mkv": (5, self.old), "old2.mkv": (5, self.old)},
                     {"old.mkv": 5, "old2.mkv": 5})
        self.assertEqual((r["ok"], r["pending_new"]), (True, 1), "a file not yet due is not a problem")
        r = self.cmp({"old.mkv": (5, self.old), "new.mkv": (5, self.new)}, {"old.mkv": 4, "new.mkv": 4})
        self.assertEqual((r["ok"], r["size_differs_first"]), (False, ["old.mkv"]))

    def test_an_empty_source_is_an_error(self):
        with self.assertRaises(ValueError):
            self.cmp({}, {"a.mkv": 1})
        rules = self.bc.load_filters(self.filters("- .DS_Store\n"), False)
        with self.assertRaises(ValueError, msg="a folder holding only excluded files is as empty as an unmounted one"):
            self.cmp({".DS_Store": (1, self.old)}, {"a.mkv": 1}, rules)

    def test_a_nightly_permission_sweep_fails_the_comparison(self):
        """chmod -R renews every change time, stored files' too: the backup stopped, 3 new files were never
        sent, and without this rule they would stay "not yet due" for ever."""
        src = {f"f{i}.mkv": (1, self.new) for i in range(10)}
        r = self.cmp(src, {f"f{i}.mkv": 1 for i in range(7)})
        self.assertEqual((r["ok"], r["missing"], r["pending_new"], r["recent"]), (False, 0, 3, 10))
        self.assertIn("10 of 10 files changed inside the grace period", r["recent_over"])
        src = {f"o{i}.mkv": (1, self.old) for i in range(8)}
        src.update({"n1.mkv": (1, self.new), "n2.mkv": (1, self.new)})
        r = self.cmp(src, {f"o{i}.mkv": 1 for i in range(8)})
        self.assertEqual((r["ok"], r["recent"]), (True, 2), "a few new files a week is the normal case")

    def test_a_name_that_is_not_utf8_is_written_as_text(self):
        r = self.cmp({"bad\udcff.mkv": (1, self.old), "a.mkv": (1, self.old), "b.mkv": (1, self.old)},
                     {"a.mkv": 1, "b.mkv": 1})
        self.assertEqual(r["missing_first"], ["bad\\xff.mkv"])
        json.dumps(r, ensure_ascii=False).encode("utf-8")              # would raise on a lone surrogate

    def filters(self, text):
        path = os.path.join(self.tmp, "filters.txt")
        write(path, text)
        return path

    def test_the_filters_apply_to_both_sides(self):
        path = self.filters("# the backup's own list\n- /Cache/**\n- @eaDir/**\n- .DS_Store\n- ._*\n")
        source = {"cache/x.bin": (1, self.old), "Movies/@eaDir/t.jpg": (1, self.old), "Movies/.DS_Store": (1, self.old),
                  "Movies/._a.mkv": (1, self.old), "Movies/a.mkv": (9, self.old), "cache": (1, self.old)}
        store = {"Movies/a.mkv": 9, "CACHE/y.bin": 3}
        r = self.cmp(source, store, self.bc.load_filters(path, True), ic=True)
        self.assertEqual((r["source_files"], r["missing_first"], r["store_objects"]), (2, ["cache"], 1),
                         "a folder rule excludes what is inside the folder, not a file of the same name")
        r = self.cmp(source, store, self.bc.load_filters(path, False))
        self.assertIn("cache/x.bin", r["missing_first"], "without ignore_case, case counts, as in rclone")
        r = self.cmp({"Movies/Cache/x.bin": (1, self.old), "Movies/a.mkv": (1, self.old)}, {"Movies/a.mkv": 1},
                     self.bc.load_filters(path, True), ic=True)
        self.assertEqual(r["missing_first"], ["Movies/Cache/x.bin"], "a /folder/** rule matches at the top only")
        rules = self.bc.load_filters(self.filters("; an rclone comment\n# another\n- *.nfo\n"), False)
        self.assertEqual(rules, [("name", "*.nfo")])

    def test_an_unknown_filter_shape_is_an_error(self):
        for line in ["+ keep/**", "- a/b/**", "- *.{tmp,bak}", "- /x*/**", "- y?/**", "- a\\b", "- Movies/*.nfo", "- /**",
                     "- [^a]*.tmp", "- .**", "- dir/"]:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    self.bc.load_filters(self.filters(line + "\n"), False)

    def test_an_unreadable_folder_is_an_error_not_a_smaller_count(self):
        src = os.path.join(self.tmp, "src")
        os.makedirs(os.path.join(src, "locked"))
        write(os.path.join(src, "a.txt"), "x")
        write(os.path.join(src, "locked", "b.txt"), "y")
        os.symlink(os.path.join(src, "a.txt"), os.path.join(src, "link"))
        self.assertEqual(sorted(self.bc.list_local(src)), ["a.txt", "locked/b.txt"],
                         "a symbolic link is skipped, as rclone skips it by default")
        os.chmod(os.path.join(src, "locked"), 0)
        try:
            if not os.access(os.path.join(src, "locked"), os.R_OK):          # root reads anything
                with self.assertRaises(OSError):
                    self.bc.list_local(src)
        finally:
            os.chmod(os.path.join(src, "locked"), 0o755)

    def test_the_local_walk_reads_the_change_time_not_the_modified_time(self):
        src = os.path.join(self.tmp, "src")
        os.makedirs(src)
        write(os.path.join(src, "moved-in.mkv"), "x")
        ten_days = time.time() - 10 * 86400
        os.utime(os.path.join(src, "moved-in.mkv"), (ten_days, ten_days))   # a move keeps the old modified time
        changed = self.bc.list_local(src)["moved-in.mkv"][1]
        self.assertGreater(changed, time.time() - 600, "judged by its modified time it is missing before any run")

    def test_find_records_split_on_nul_so_a_newline_cannot_split_a_name(self):
        raw = b"10\t1700000000.5\tMovies/a.mkv\0" + b"3\t1700000001.0\tname with\nnewline\0"
        self.assertEqual(self.bc.parse_find(raw), {"Movies/a.mkv": (10, 1700000000.5), "name with\nnewline": (3, 1700000001.0)})

    # ---- whole runs --------------------------------------------------------------------------------
    def run_tool(self, conf_extra="", *args, **env):
        bin_dir = os.path.join(self.tmp, "bin")
        os.makedirs(bin_dir, exist_ok=True)
        write(os.path.join(bin_dir, "aws"), FAKE_AWS.format(python=sys.executable))
        os.chmod(os.path.join(bin_dir, "aws"), 0o755)
        self.src = os.path.join(self.tmp, "library")
        if not os.path.isdir(self.src):
            os.makedirs(os.path.join(self.src, "Movies"))
            write(os.path.join(self.src, "Movies", "a.mkv"), "123456789")
        self.state, self.awslog = os.path.join(self.tmp, "state", "compare.state"), os.path.join(self.tmp, "aws.jsonl")
        conf = os.path.join(self.tmp, "compare.conf")
        write(conf, f"source = {self.src}\nstore = s3://bkt/media\nprofile = lister\ngrace_hours = 0\n"
                    f"state = {self.state}\n" + conf_extra)
        e = dict(os.environ, PATH=bin_dir + os.pathsep + os.environ["PATH"], FAKE_AWS_LOG=self.awslog,
                 PYTHONDONTWRITEBYTECODE="1", **env)
        return subprocess.run([sys.executable, BACKUP_COMPARE, "--config", conf, *args], stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, env=e, timeout=120)

    def aws_calls(self):
        with open(self.awslog) as f:
            return [json.loads(l) for l in f]

    def test_a_whole_run_writes_the_state_and_sends_nothing(self):
        listing = json.dumps([["media/", 0], ["media/Movies/a.mkv", 9]])
        r = self.run_tool("standard_max_gb = 5\nregion = eu-west-1\n", FAKE_AWS_LIST=listing, FAKE_AWS_GB="0.5")
        self.assertEqual(r.returncode, 0, r.stderr)
        st = read_json(self.state)
        self.assertEqual((st["ok"], st["source_files"], st["store_objects"], st["standard_gb"]), (True, 1, 1, 0.5),
                         "the folder marker is not an object")
        ls, cw = self.aws_calls()
        self.assertEqual(ls[ls.index("--prefix") + 1], "media/")
        self.assertIn("--profile", ls, "the named profile, never the default credentials")
        self.assertEqual(ls[ls.index("--profile") + 1], "lister")
        self.assertEqual(cw[cw.index("--region") + 1], "eu-west-1")
        self.assertEqual([f for f in os.listdir(os.path.dirname(self.state))], ["compare.state"], "no temporary file left")
        inode = os.stat(self.state).st_ino
        self.run_tool("standard_max_gb = 5\nregion = eu-west-1\n", FAKE_AWS_LIST=listing, FAKE_AWS_GB="0.5")
        self.assertNotEqual(os.stat(self.state).st_ino, inode, "replaced by a rename, never rewritten in place")

    def test_a_missing_file_and_a_failed_listing(self):
        r = self.run_tool(FAKE_AWS_LIST="[]")
        self.assertEqual((r.returncode, read_json(self.state)["missing_first"]), (1, ["Movies/a.mkv"]))
        r = self.run_tool(FAKE_AWS_LIST="FAIL")
        self.assertEqual(r.returncode, 1)
        self.assertIn("store listing failed", read_json(self.state).get("error", ""))
        r = self.run_tool(FAKE_AWS_LIST="<html>not json")
        self.assertIn("store listing did not parse", read_json(self.state).get("error", ""), "never read as an empty store")

    def test_an_unreadable_standard_tier_size_is_recorded_for_the_reader(self):
        listing = json.dumps([["media/Movies/a.mkv", 9]])
        for gb in ("FAIL", ""):
            with self.subTest(gb=gb):
                r = self.run_tool("standard_max_gb = 5\nregion = eu-west-1\n", FAKE_AWS_LIST=listing, FAKE_AWS_GB=gb)
                st = read_json(self.state)
                self.assertEqual((r.returncode, st.get("ok"), st.get("standard_gb", "absent")), (0, True, None))
                self.assertTrue(st.get("standard_error"))
                lc = load(LOCAL_CHECK, "fleet_local_check_compare_run")
                self.assertIs(lc.compare_verdict("c", st, time.time(), 8)[1], None)
        r = self.run_tool("standard_max_gb = 5\nregion = eu-west-1\n", FAKE_AWS_LIST=listing, FAKE_AWS_GB="6")
        self.assertEqual((r.returncode, read_json(self.state)["ok"]), (1, False))

    def test_a_state_that_cannot_be_written_leaves_no_temporary_file(self):
        self.run_tool(FAKE_AWS_LIST="[]")                         # creates the folders
        os.remove(self.state)
        os.makedirs(self.state)                                   # the final rename now fails
        r = self.run_tool(FAKE_AWS_LIST="[]")
        self.assertEqual(r.returncode, 1)
        self.assertIn("could not write", r.stderr)
        self.assertEqual([f for f in os.listdir(os.path.dirname(self.state)) if ".tmp." in f], [])

    def test_an_empty_source_folder_fails(self):
        os.makedirs(os.path.join(self.tmp, "library"))
        r = self.run_tool(FAKE_AWS_LIST="[]")
        self.assertEqual(r.returncode, 1)
        self.assertIn("the source has no files to compare", read_json(self.state).get("error", ""))

    def test_dry_run_and_config_errors_write_nothing(self):
        r = self.run_tool("", "--dry-run", FAKE_AWS_LIST=json.dumps([["media/Movies/a.mkv", 9]]))
        self.assertEqual((r.returncode, json.loads(r.stdout)["ok"], os.path.exists(self.state)), (0, True, False))
        for extra in ("colour = blue\n", "standard_max_gb = 5\n", "ignore_case = maybe\n"):
            with self.subTest(extra=extra):
                r = self.run_tool(extra, FAKE_AWS_LIST="[]")
                self.assertEqual((r.returncode, os.path.exists(self.state)), (2, False), r.stderr)
        r = subprocess.run([sys.executable, BACKUP_COMPARE, "--config", os.path.join(self.tmp, "none.conf")],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, 2)

    @unittest.skipUnless(subprocess.run(["find", ".", "-maxdepth", "0", "-printf", ""], capture_output=True).returncode == 0,
                         "the remote listing uses GNU find's -printf; this system's find has none (CI runs it)")
    def test_the_remote_listing_through_ssh(self):
        src = os.path.join(self.tmp, "lib rary")                  # a space: it must survive the SSH quoting
        os.makedirs(os.path.join(src, "Movies"))
        write(os.path.join(src, "Movies", "a.mkv"), "123456789")
        with mock.patch.dict(os.environ, {"PATH": fake_ssh(self.tmp)}):
            got = self.bc.list_remote("nas", src)
            self.assertEqual(list(got), ["Movies/a.mkv"])
            self.assertEqual(got["Movies/a.mkv"][0], 9)
            self.assertAlmostEqual(got["Movies/a.mkv"][1], os.stat(os.path.join(src, "Movies", "a.mkv")).st_ctime, delta=1,
                                   msg="find's %C@ is the change time")
            with mock.patch.dict(os.environ, {"FAKE_SSH_RC": "255"}):
                with self.assertRaises(RuntimeError):
                    self.bc.list_remote("nas", src)


# The planted defects: each builds a broken copy of a tool, runs the named test class against it, and must
# see it FAIL. A defect the tests do not catch is a test that does not test.
class FleetBackup(Sandbox):
    """fleet-backup, run whole on real files: what it copies, what it proves, what it refuses, what it deletes."""

    def setUp(self):
        super().setUp()
        self.tmp = os.path.realpath(self.tmp)                 # macOS: /var is /private/var
        self.home, self.conf = os.path.join(self.tmp, "home"), os.path.join(self.tmp, "fleet-backup.conf")
        self.src, self.dest = os.path.join(self.home, "Documents"), os.path.join(self.tmp, "backup disk")
        self.scratch, self.status = os.path.join(self.tmp, "scratch"), os.path.join(self.tmp, "fleet-backup.status")
        for d in (self.src, self.dest, self.scratch):
            os.makedirs(d)
        write(os.path.join(self.src, "letter.txt"), "dear reader\n")
        self.env.update(TMPDIR=self.scratch, HOME=self.home)
        self.configure()

    def tearDown(self):
        for folder, dirs, _ in os.walk(self.tmp):
            for d in dirs:
                if not os.path.islink(os.path.join(folder, d)):
                    os.chmod(os.path.join(folder, d), 0o700)
        super().tearDown()

    def configure(self, *more, to=None, include=("~/Documents",), keep=3, same_disk=True, conf=None):
        rows = [f"to | {to or self.dest}", f"keep | {keep}", *[f"include | {i}" for i in include], *more]
        write(conf or self.conf, "\n".join(rows + (["same-disk | yes"] if same_disk else [])) + "\n")

    def command(self, *args, conf=None):
        return [sys.executable, FLEET_BACKUP, "--config", conf or self.conf, *args]

    def backup(self, *args, path=None, before=(), conf=None):
        env = dict(self.env, **({"PATH": path + os.pathsep + self.env["PATH"]} if path else {}))
        return subprocess.run([*before, *self.command(*args, conf=conf)], stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, env=env, timeout=120)

    def fake_tar(self, then, first=""):
        """A `tar` that restores as usual, then does something to what came back ($d is the scratch folder)."""
        d = os.path.join(self.tmp, "fakebin")
        os.makedirs(d, exist_ok=True)
        write(os.path.join(d, "tar"), f'#!/bin/sh\n{first}\n{shutil.which("tar")} "$@" || exit $?\nfor d; do :; done\n{then}\n')
        os.chmod(os.path.join(d, "tar"), 0o755)
        return d

    def fields(self):
        with open(self.status) as f:
            return dict(l.rstrip("\n").split("=", 1) for l in f)

    def verdict(self):
        """What fleet-local-check's `backup` row makes of the status file."""
        conf = os.path.join(self.tmp, "local-checks.conf")
        write(conf, f"backup | my backup | {self.status} | 36\n")
        return self.run_tool("fleet-local-check", "--config", conf, "--dry-run").stdout

    def failed(self, r, why):
        """It failed for this reason, said so everywhere, and left nothing half-done."""
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn(why, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(self.fields()["result"], "failed")
        self.assertIn(why, self.fields()["why"])
        self.assertIn("[FAIL] my backup", self.verdict())
        self.nothing_left()

    def nothing_left(self):
        self.assertEqual(os.listdir(self.scratch), [], "the scratch folder is cleaned up")
        self.assertEqual([f for f in os.listdir(self.dest) if f.endswith(".partial")], [], "no unfinished archive")

    def names(self, archive):
        """What an archive holds under ~/Documents, by `tar` itself."""
        out = subprocess.run(["tar", "-tzf", archive], capture_output=True, text=True).stdout
        return {n.split("/Documents/", 1)[1].rstrip("/") for n in out.split("\n") if "/Documents/" in n} - {""}

    def newest(self, folder=None):
        folder = folder or self.dest
        return os.path.join(folder, sorted(f for f in os.listdir(folder) if f.endswith(".tar.gz"))[-1])

    def test_awkward_files_come_back_identical(self):
        s = lambda *p: os.path.join(self.src, *p)
        for d in ("empty", "read only", "a/deep/er"):
            os.makedirs(s(d))
        write(s("read only", "f"), "x")
        write(s("a", "deep", "er", "caf\u00e9 \u2013 no. 1.txt"), "accents\n")
        write(s("a", "n" * 200 + ".txt"), "a long name\n")
        os.symlink("../letter.txt", s("a", "link"))
        os.symlink("nowhere", s("dangling"))
        os.symlink("a", s("folder link"))
        os.link(s("letter.txt"), s("same letter.txt"))
        os.mkfifo(s("a pipe"))
        os.chmod(s("read only"), 0o555)
        self.env["LC_ALL"] = "C"                              # as a scheduled job may see it
        r = self.backup()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("all 8 came back identical", r.stdout)
        self.assertIn("left out:     1 socket(s), pipe(s)", r.stdout)
        self.nothing_left()
        (archive,) = os.listdir(self.dest)
        self.assertRegex(archive, r"^fleet-backup-[A-Za-z0-9-]+-[0-9a-f]{6}-\d{8}-\d{6}\.tar\.gz$")
        self.assertEqual(os.stat(os.path.join(self.dest, archive)).st_mode & 0o777, 0o600, "readable by its owner only")
        f = self.fields()
        self.assertEqual((f["state"], f["result"], f["listings_match"], f["uploaded"], f["verified"]),
                         ("done", "ok", "yes", "8", "8"))
        self.assertIn("[OK  ] my backup: ok at", self.verdict())
        # and by hand, as the page says
        back = os.path.join(self.tmp, "restored")
        os.makedirs(back)
        subprocess.run(["tar", "-xzf", os.path.join(self.dest, archive), "-C", back], check=True)
        with open(back + s("letter.txt")) as fh:
            self.assertEqual(fh.read(), "dear reader\n")

    def test_what_is_left_out(self):
        for p in ("node_modules/x.js", "work/node_modules/y.js", "big.iso", "work/keep.md", "work/old/z.md", "taxes/2029.pdf",
                  "work/taxes/not-this-one.md"):
            os.makedirs(os.path.dirname(os.path.join(self.src, p)), exist_ok=True)
            write(os.path.join(self.src, p), "x")
        self.configure("exclude | node_modules", "exclude | *.iso", "exclude | work/old", "exclude | ~/Documents/taxes",
                       "exclude | .DS_Store", "exclude | ~/Documents/tacses")
        r = self.backup("--dry-run")
        self.assertIn("excluded nothing: .DS_Store; ~/Documents/tacses", r.stdout)
        r = self.backup()
        self.assertIn("excluded nothing: ~/Documents/tacses", r.stdout, "a path that matches nothing is a mistake")
        self.assertEqual(self.names(self.newest()),
                         {"letter.txt", "work", "work/keep.md", "work/taxes", "work/taxes/not-this-one.md"})

    def test_archives_never_go_into_an_archive(self):
        inside = os.path.join(self.src, "backups")
        os.makedirs(inside)
        self.configure(to=inside)
        for _ in range(2):
            self.assertEqual(self.backup().returncode, 0)
            time.sleep(1.1)
        self.assertEqual(self.names(self.newest(inside)), {"letter.txt"})
        self.configure(include=("~/Documents", self.dest))
        self.failed(self.backup(), "is where the archives go")
        if os.path.exists(os.path.join(self.home, "DOCUMENTS")):       # a disk that ignores capitals, as a Mac's does
            self.configure(to=os.path.join(self.home, "DOCUMENTS", "BACKUPS"))
            self.assertEqual(self.backup().returncode, 0)
            self.assertEqual(self.names(self.newest(inside)), {"letter.txt"})

    def test_a_restore_that_is_not_identical_fails(self):
        self.assertEqual(self.backup().returncode, 0)
        was = os.listdir(self.dest)
        f = "$(find \"$d\" -name letter.txt)"
        for then, why in ((f"printf 'dear readeR\\n' > \"{f}\"", "1 came back different"),
                          (f"rm \"{f}\"", "1 did not come back"),
                          (f"touch \"$(dirname \"{f}\")/ghost\"", "1 came back and was never copied"),
                          ("echo 'tar: broken' >&2; exit 2", "tar exited 2: tar: broken")):
            self.failed(self.backup(path=self.fake_tar(then)), why)
            self.assertEqual(os.listdir(self.dest), was, "the older archive stays")

    def in_process(self, name, *patches):
        """Load the tool and run its main() here, with parts of it replaced. Returns (exit, stdout, stderr)."""
        fb = load(FLEET_BACKUP, name)
        out, err = io.StringIO(), io.StringIO()
        out.reconfigure = err.reconfigure = lambda **k: None
        was = {s: signal.getsignal(s) for s in fb.SIGNALS}
        started = [mock.patch.dict(os.environ, self.env), mock.patch.object(tempfile, "tempdir", self.scratch),
                   mock.patch.object(sys, "argv", ["fleet-backup", "--config", self.conf])]
        started += [mock.patch.object(getattr(fb, target) if target else fb, attr, new(fb)) for target, attr, new in patches]
        for p in started:
            p.start()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    rc = fb.main()
                except SystemExit as e:                      # stopped by a signal
                    rc = 1
                    err.write(str(e.code))
        finally:
            for p in reversed(started):
                p.stop()
            for s, handler in was.items():
                signal.signal(s, handler)
        return subprocess.CompletedProcess([], rc, out.getvalue(), err.getvalue())

    def test_a_file_that_changes_while_it_is_copied_fails_and_every_one_is_named(self):
        write(os.path.join(self.src, "other.txt"), "dear reader\n")
        for change in ("dear reader, and more\n", "dear\n", "DEAR READER\n"):       # longer, shorter, same size
            for f in ("letter.txt", "other.txt"):
                write(os.path.join(self.src, f), "dear reader\n")

            def changing(fb, change=change):
                real = fb.HashingReader.read

                def read(reader, n):
                    if not getattr(reader, "done", False):
                        reader.done = True
                        with open(reader.path, "r+") as fh:
                            fh.truncate(0)
                            fh.write(change)
                        os.utime(reader.path, (1, 1))
                    return real(reader, n)
                return read
            r = self.in_process("fb_changing", ("HashingReader", "read", changing))
            self.failed(r, "2 changed while being copied")
            self.assertIn("letter.txt; ", r.stderr)
            self.assertIn("other.txt", r.stderr)

    def just_before_packing(self, do):
        def patched(fb):
            real = fb.pack

            def pack(*a):
                do()
                return real(*a)
            return pack
        return (None, "pack", patched)

    def test_a_folder_or_a_disk_that_goes_away_while_it_runs_is_a_failure(self):
        os.makedirs(os.path.join(self.src, "work"))
        write(os.path.join(self.src, "work", "w.txt"), "x")
        single = os.path.join(self.home, "notes.txt")
        write(single, "x")
        self.configure(keep=1, include=("~/Documents", single))
        self.assertEqual(self.backup().returncode, 0)
        was = os.listdir(self.dest)
        for gone, why in ((self.src, "went away while it was being copied"), (single, "went away while it was being copied"),
                          (os.path.join(self.src, "work"), "1 folder(s) went away while being copied")):
            r = self.in_process("fb_gone", self.just_before_packing(lambda: os.rename(gone, gone + ".away")))
            os.rename(gone + ".away", gone)
            self.failed(r, why)
            self.assertEqual(os.listdir(self.dest), was, "the complete older archive stays")

        def loose_cable(fb):                                          # away while w.txt is read, and back again
            real = fb.tarfile.TarFile.gettarinfo

            def gettarinfo(tar, name=None, **k):
                if str(name).endswith("w.txt"):
                    raise FileNotFoundError(2, "No such file or directory", name)
                return real(tar, name, **k)
            return gettarinfo
        with mock.patch.object(tarfile.TarFile, "gettarinfo", loose_cable(types.SimpleNamespace(tarfile=tarfile))):
            r = self.in_process("fb_cable")
        self.failed(r, "1 went away and came back while being copied")
        self.assertEqual(os.listdir(self.dest), was)

        def listing(fb):                                              # gone between its name being read and its files
            real = os.walk

            def walk(top, onerror=None):
                for folder, dirs, files in real(top, onerror=onerror):
                    yield folder, dirs, files
                    if "work" in dirs:
                        os.rename(os.path.join(self.src, "work"), os.path.join(self.src, "elsewhere"))
            return types.SimpleNamespace(**{**vars(os), "walk": walk})
        r = self.in_process("fb_listing", (None, "os", listing))
        self.failed(r, "work went away while its files were being listed")

    def test_a_file_deleted_while_it_runs_is_said_and_is_no_failure(self):
        write(os.path.join(self.src, "a.tmp"), "x")
        r = self.in_process("fb_deleting", self.just_before_packing(lambda: os.unlink(os.path.join(self.src, "a.tmp"))))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("1 deleted while this ran: %s" % os.path.join(self.src, "a.tmp"), r.stdout)

    def test_what_it_refuses(self):
        gone = os.path.join(self.tmp, "unplugged")
        self.configure(to=gone)
        self.failed(self.backup(), "Is its disk or share connected?")
        self.assertFalse(os.path.exists(gone), "a missing destination is never made")
        self.configure(include=("~/Documents", "~/Nothing"))
        self.failed(self.backup(), "does not exist")
        self.configure(same_disk=False)
        self.failed(self.backup(), "on the same disk as %s: one dead disk" % self.src)
        self.configure("exclude | *.txt")
        self.failed(self.backup(), "nothing to copy")
        self.assertEqual(os.listdir(self.dest), [])

    OTHER_DISK = "/dev/shm"                                   # a second filesystem on most Linux computers

    @unittest.skipUnless(os.path.isdir(OTHER_DISK) and os.access(OTHER_DISK, os.W_OK)
                         and os.stat(OTHER_DISK).st_dev != os.stat(tempfile.gettempdir()).st_dev, "needs a second disk to write to")
    def test_two_disks(self):
        shm = tempfile.mkdtemp(prefix="fleet-tools-test-", dir=self.OTHER_DISK)
        self.addCleanup(shutil.rmtree, shm, True)
        self.configure(to=shm, same_disk=False)
        self.assertEqual(self.backup().returncode, 0, "another disk needs no permission")
        # what is copied lives on another disk, and the backup disk isn't mounted: its empty folder is the system's
        write(os.path.join(shm, "only-here.txt"), "x")
        self.configure(include=(shm,), same_disk=False)
        self.failed(self.backup(), "the empty folder of a backup disk that isn't connected")
        self.configure(include=(shm, "~/Documents"), same_disk=False)
        self.failed(self.backup(), "on the same disk as")

    def on_another_disk(self, top):
        """A patch: everything under this folder says that it is on another disk."""
        def patched(fb):
            real = os.lstat

            def lstat(path, **k):
                st = real(path, **k)
                return os.stat_result([*st[:2], st.st_dev + 1, *st[3:]]) if str(path).startswith(top) else st
            return types.SimpleNamespace(**{**vars(os), "lstat": lstat})
        return (None, "os", patched)

    def test_a_backup_disk_that_is_not_mounted(self):
        # what is copied is on a disk of its own, so only the system's or the home folder's disk gives the empty folder
        # away: each on its own, with the other one on a third disk
        fb = load(FLEET_BACKUP, "fb_places")
        disks = {self.src: 2, self.home: 3, "/": 4, self.dest: 5}
        cfg = {"to": self.dest, "include": [self.home + "/nowhere", self.src], "same_disk": False}
        stats = types.SimpleNamespace(**{**vars(os), "lstat": lambda p, **k: mock.Mock(st_dev=disks[p]),
                                         "stat": lambda p, **k: mock.Mock(st_dev=disks[p])})
        with mock.patch.dict(os.environ, HOME=self.home), mock.patch.object(fb, "os", stats):
            self.assertIsNone(fb.check_places(cfg), "four disks")
            for where, what in ((self.src, "one dead disk would take both"), (self.home, "your home folder: it may be the empty"),
                                ("/", "the system: it may be the empty")):
                with mock.patch.dict(disks, {self.dest: disks[where]}), self.assertRaises(fb.Failed) as e:
                    fb.check_places(cfg)
                self.assertIn(what, str(e.exception))

    def test_another_disk_inside_an_include_is_left_out_and_said(self):
        nas = os.path.join(self.src, "nas")
        os.makedirs(os.path.join(nas, "films"))
        r = self.in_process("fb_mounts", self.on_another_disk(nas))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("another disk or share, which needs an include row of its own: " + nas, r.stdout)
        self.assertEqual(self.names(self.newest()), {"letter.txt"})

    @unittest.skipIf(os.geteuid() == 0, "root reads everything")
    def test_everything_it_cannot_read_is_named_before_anything_is_copied(self):
        for f in ("private 1.txt", "private 2.txt"):
            write(os.path.join(self.src, f), "x")
            os.chmod(os.path.join(self.src, f), 0)
        os.makedirs(os.path.join(self.src, "shut", "in"))
        os.chmod(os.path.join(self.src, "shut"), 0)
        r = self.backup("--dry-run")
        self.assertEqual(r.returncode, 1)
        self.assertIn("this would FAIL: 3 cannot be read", r.stderr)
        r = self.backup()
        self.failed(r, "3 cannot be read")
        for f in ("private 1.txt: Permission denied", "private 2.txt: Permission denied", "shut: Permission denied"):
            self.assertIn(f, r.stderr)

    def test_a_full_backup_disk_is_not_blamed_on_a_file(self):
        with open(os.path.join(self.src, "noise.bin"), "wb") as fh:
            fh.write(os.urandom(400_000))
        r = self.backup(before=("sh", "-c", 'ulimit -f 100; exec "$@"', "sh"))
        self.failed(r, "backup disk: ")
        self.assertNotIn("cannot read", r.stderr)
        self.assertNotIn("Error", r.stderr, "one plain line, no stack")

    def test_no_room_for_the_restore_says_what_to_do(self):
        r = self.in_process("fb_no_room", ("shutil", "disk_usage", lambda fb: lambda p: mock.Mock(free=3)))
        self.failed(r, "Set TMPDIR to a folder on a bigger disk")

    def test_only_its_own_oldest_archives_are_deleted(self):
        self.assertEqual(self.backup().returncode, 0)
        label = re.sub(r"-\d{8}-\d{6}\.tar\.gz$", "", os.path.basename(self.newest()))
        other_computer = re.sub(r"-[0-9a-f]{6}$", "-000000" if not label.endswith("000000") else "-111111", label)
        others = [f"{other_computer}-20200101-000000.tar.gz", f"{label}-20200101-000000.zip", f"{label}-notes.tar.gz", "photo.jpg"]
        for f in others + [f"{label}-20200101-000000.tar.gz", f"{label}-20990101-000000.tar.gz"]:
            write(os.path.join(self.dest, f), "x")
        self.configure(keep=1)
        time.sleep(1.1)
        r = self.backup()
        self.assertEqual(r.returncode, 0, r.stderr)
        left = sorted(set(os.listdir(self.dest)) - set(others))
        self.assertEqual(len(left), 2, left)          # the one a wrong clock dated 2099, and the one just made
        self.assertIn(f"{label}-20990101-000000.tar.gz", left)
        self.assertTrue(set(others) <= set(os.listdir(self.dest)), "nothing else in the folder is touched")

    def test_two_computers_and_two_configs_keep_apart(self):
        # one config and all that lies beside it, copied to a second computer of the same name, and one shared folder
        self.configure(keep=1)
        on = lambda number: (None, "machine", lambda fb: lambda: number)
        for _ in range(2):
            for number in ("one", "another"):
                self.assertEqual(self.in_process("fb_" + number, on(number)).returncode, 0)
            time.sleep(1.1)
        self.assertEqual(len(os.listdir(self.dest)), 2, "each kept its own last archive")
        # a laptop whose name changes with the network still knows its own
        renamed = lambda fb: types.SimpleNamespace(gethostname=lambda: "guest-wifi-17.local")
        self.assertEqual(self.in_process("fb_renamed", on("one"), (None, "socket", renamed)).returncode, 0)
        self.assertEqual(len(os.listdir(self.dest)), 2)
        self.assertIn("-guest-wifi-17-", "".join(os.listdir(self.dest)))
        # a second config on this computer has its own archives and its own status
        quick = os.path.join(self.tmp, "before-a-change.conf")
        self.configure(keep=1, conf=quick)
        self.assertEqual(self.backup(conf=quick).returncode, 0)
        self.assertEqual(len(os.listdir(self.dest)), 3)
        self.configure(include=("~/Nothing",))
        self.assertEqual(self.backup().returncode, 1)
        self.assertEqual(self.backup(conf=quick).returncode, 0)
        self.assertIn("[FAIL] my backup", self.verdict(), "another config's success hides nothing")

    def test_a_second_run_leaves_the_first_alone(self):
        write(self.status, "state=running\n")
        with open(os.path.join(self.tmp, "fleet-backup.lock"), "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            r = self.backup()
        self.assertEqual(r.returncode, 1)
        self.assertIn("another run is still going", r.stderr)
        self.assertEqual(self.fields(), {"state": "running"})
        self.assertEqual(os.listdir(self.dest), [])

    def start_and_wait(self, first="", then=""):
        """A backup that has restored its files and is now held up inside `tar`."""
        ready = os.path.join(self.tmp, "ready")
        path = self.fake_tar(f"touch '{ready}'; exec sleep 60") + os.pathsep + self.env["PATH"]
        p = subprocess.Popen(self.command(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             env=dict(self.env, PATH=path))
        for _ in range(400):
            if os.path.exists(ready):
                break
            time.sleep(0.05)
        os.unlink(ready)
        self.assertEqual(self.fields()["state"], "running")
        self.assertEqual(len(os.listdir(self.scratch)), 1)
        return p

    def test_a_stopped_run_says_so_and_cleans_up(self):
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):          # a shutdown, Ctrl-C, a closed window
            p = self.start_and_wait()
            p.send_signal(sig)
            _, err = p.communicate(timeout=30)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("stopped", err)
            self.assertNotIn("Traceback", err)
            self.assertEqual((self.fields()["result"], self.fields()["why"]), ("failed", "stopped before it finished"))
            self.nothing_left()
            self.assertEqual(os.listdir(self.dest), [])

    def test_a_signal_during_the_cleaning_up_does_not_stop_it(self):
        def noisy(fb):
            real = fb.remove_tree

            def remove_tree(top):
                os.kill(os.getpid(), signal.SIGTERM)
                real(top)
            return remove_tree
        r = self.in_process("fb_signal", (None, "remove_tree", noisy))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.nothing_left()

    def test_what_a_killed_run_left_is_deleted_by_the_next(self):
        p = self.start_and_wait()
        p.kill()
        p.communicate(timeout=30)
        self.assertEqual(len(os.listdir(self.scratch)), 1, "a kill leaves the user's files behind")
        mine = os.path.join(self.scratch, "fleet-backup-restore-not-its-own")
        os.makedirs(mine)
        os.rename(self.scratch, self.scratch + ".away")               # the disk TMPDIR is on is away: remembered
        os.makedirs(self.scratch + "2")
        self.env["TMPDIR"] = self.scratch + "2"
        self.assertEqual(self.backup().returncode, 0)
        os.rename(self.scratch + ".away", self.scratch)
        os.rename(self.dest, self.dest + ".away")                     # and the backup disk, this time
        self.assertEqual(self.backup().returncode, 1)
        self.assertEqual(os.listdir(self.scratch), [os.path.basename(mine)], "deleted all the same, and only that one")
        os.rename(self.dest + ".away", self.dest)

    def test_a_file_of_another_user_in_the_way_is_said_plainly(self):
        for f in ("fleet-backup.lock", "fleet-backup.memory"):
            os.makedirs(os.path.join(self.tmp, f))                    # nobody can open a folder as a file
            r = self.backup()
            self.assertEqual((r.returncode, "FAILED: " in r.stderr, "Traceback" in r.stderr), (1, True, False), r.stderr)
            os.rmdir(os.path.join(self.tmp, f))

    def test_a_long_run_shows_that_it_moves(self):
        seen = []

        def recording(fb):
            real = fb.Status.write

            def record(status, **fields):
                seen.append(fields)
                real(status, **fields)
            return record
        r = self.in_process("fb_moves", ("Status", "write", recording), (None, "BEAT_S", lambda fb: 0))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertGreater(sum("progress_updated" in f for f in seen), 2)

    def test_a_config_it_cannot_follow_stops_it_before_anything_is_written(self):
        good = "to | /x\ninclude | ~/Documents\nkeep | 3\n"
        for text, why in (("", "not set up yet"), (good.replace("include | ~/Documents\n", ""), "no row for include"),
                          (good + "exlude | x\n", "not a row I know"), (good + "keep | 4\n", "a second `keep`"),
                          (good.replace("3", "0"), "not a number of 1 or more"), (good.replace("/x", "x"), "full path"),
                          (good + "same-disk | ok\n", "yes or no")):
            write(self.conf, text)
            r = self.backup()
            self.assertEqual(r.returncode, 2, text)
            self.assertIn(why, r.stderr)
        self.assertFalse(os.path.exists(self.status))

    def test_a_dry_run_writes_nothing_and_warns_of_what_would_fail(self):
        r = self.backup("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("would copy 1 file(s), 12 bytes", r.stdout)
        self.configure(same_disk=False)
        r = self.backup("--dry-run")
        self.assertEqual(r.returncode, 1)
        self.assertIn("this would FAIL", r.stderr)
        self.assertEqual((os.listdir(self.dest), os.path.exists(self.status)), ([], False))


MUTANTS = [
    ("fleet-update-check", "the clock started again by a newer release",
     "UpdateLimits.test_a_newer_release_does_not_start_the_clock_again",
     "    key = lambda i: tuple(i[k] for k in KEY)", "    key = lambda i: tuple(i[k] for k in KEY + ('want',))"),
    ("fleet-update-check", "a clock that runs on after the update was installed",
     "UpdateLimits.test_an_update_installed_ends_its_clock",
     "    key = lambda i: tuple(i[k] for k in KEY)", "    key = lambda i: tuple(i[k] for k in KEY[:3])"),
    ("fleet-update-check", "a source that did not answer read as nothing waiting",
     "UpdateLimits.test_a_source_that_does_not_answer_keeps_its_clocks",
     "        if k not in out and asked and any(", "        if False and any("),
    ("fleet-update-check", "an update installed since then kept for ever",
     "UpdateLimits.test_an_update_installed_ends_its_clock",
     "        if k not in out and asked and any(", "        if k not in out and asked or any("),
    ("fleet-update-check", "a source that failed read as one that answered",
     "UpdateLimits.test_every_source_keeps_its_clock_until_it_answers",
     "        silent = READ.get((role, method), {name})", "        silent = READ.get((role, method), set())"),
    ("fleet-update-check", "a Python tool PyPI did not answer for read as current",
     "UpdateLimits.test_one_part_without_an_answer_does_not_hold_up_the_rest",
     "                    silent.append(name)\n", ""),
    ("fleet-update-check", "the tools of an ignored tap read as current",
     "UpdateLimits.test_one_part_without_an_answer_does_not_hold_up_the_rest",
     "results.append((label, out.strip(), untrusted_taps(err)))", "results.append((label, out.strip(), []))"),
    ("fleet-update-check", "a major version whose clock starts again with each small update",
     "UpdateLimits.test_a_major_version_keeps_its_clock_while_smaller_updates_go_in",
     "        was = before.get(key(it)) or earlier(it)", "        was = before.get(key(it)) or {}"),
    ("fleet-update-check", "a flag for one package manager put on another's package",
     "UpdateLimits.test_a_security_flag_is_for_one_manager_and_ends_when_withdrawn",
     'since = flagged.get((it["role"], it["method"], _short(it["name"])))',
     'since = next((d for (r, _, n), d in flagged.items() if (r, n) == (it["role"], _short(it["name"]))), None)'),
    ("fleet-update-check", "the security days counted from the weekly digest",
     "UpdateLimits.test_the_security_days_count_from_the_daily_alert",
     'min(i["method"] == "apt" and _day(alerted.get(i["key"])) or today, today)', "today"),
    ("fleet-update-check", "an old decision that makes a new update overdue",
     "UpdateLimits.test_an_old_decision_does_not_make_a_new_update_overdue",
     "    if kind and not (look and look < first): ", "    if kind: "),
    ("fleet-update-check", "a record that forgets the timer's limits",
     "UpdateLimits.test_record_uses_the_limits_of_the_last_digest",
     "        was = (saved or {}).get(k)", "        was = None"),
    ("fleet-update-check", "the clocks of a computer whose row is broken thrown away",
     "UpdateLimits.test_what_is_no_longer_asked_is_dropped_but_not_for_a_broken_row",
     "if role in methods else not all_nodes", "if role in methods else False"),
    ("fleet-update-check", "a security flag cleared by a scan that could not answer",
     "UpdateLimits.test_a_security_fix_has_seven_days_from_when_it_is_known",
     "        if kept and (since or ", "        if kept and (since and "),
    ("fleet-update-check", "a security fix overdue the day it is known",
     "UpdateLimits.test_a_security_fix_has_seven_days_from_when_it_is_known",
     'due = min(due, flagged + datetime.timedelta(days=lim["security"]))',
     'due = min(due, first + datetime.timedelta(days=lim["security"]))'),
    ("fleet-update-check", "a security flag that gives an update more time",
     "UpdateLimits.test_a_security_flag_never_gives_an_update_more_time",
     'due = min(due, flagged + datetime.timedelta(days=lim["security"]))',
     'due = flagged + datetime.timedelta(days=lim["security"])'),
    ("fleet-update-check", "a hold that outlives its date",
     "UpdateLimits.test_a_dated_decision_holds_an_update_until_its_date",
     'it["state"] = "OVERDUE" if look and look <= today else "held"', 'it["state"] = "held"'),
    ("fleet-update-check", "a hold with no date that holds",
     "UpdateLimits.test_what_holds_an_update_and_what_does_not",
     ' and (_day(revisit) or kind.lower() == "self-updating")]', "]"),
    ("fleet-update-check", "a decision for one computer holding another's update",
     "UpdateLimits.test_what_holds_an_update_and_what_does_not",
     "        if r == role and _short(item)", "        if _short(item)"),
    ("fleet-update-check", "a held update still in the list of its computer",
     "UpdateLimits.test_a_dated_decision_holds_an_update_until_its_date",
     "    return bool(hold and not (_day(hold[1]) and _day(hold[1]) <= datetime.date.today()))", "    return False"),
    ("fleet-update-check", "a calendar version read as a major one",
     "UpdateLimits.test_a_major_version_or_a_database_may_wait_longer",
     " and have < want and have < 1000", " and have < want"),
    ("fleet-update-check", "a dry run that saves the record",
     "UpdateLimits.test_a_dry_run_saves_nothing_and_record_sends_nothing",
     "    if not a.dry_run:\n        try:\n            save_updates", "    if True:\n        try:\n            save_updates"),
    ("fleet-update-check", "a broken record passed over in silence",
     "UpdateLimits.test_a_lost_or_broken_record_is_said",
     'return {"items": []}, f"{type(e).__name__}: {str(e)[:80]}"', 'return {"items": []}, ""'),
    ("fleet-update-check", "an overdue update of a sleeping computer that sends no email",
     "UpdateLimits.test_a_source_that_does_not_answer_keeps_its_clocks",
     "    if not (overdue or any_updates or", "    if not (any_updates or"),
    ("fleet-local-check", "an overdue update read as fine", "UpdatesOverdueCheck",
     "    over = sorted(r for r in rows if r[1] and r[1] <= today.isoformat())", "    over = []"),
    ("fleet-local-check", "an update overdue only from the day after", "UpdatesOverdueCheck",
     "if r[1] and r[1] <= today.isoformat())", "if r[1] and r[1] < today.isoformat())"),
    ("fleet-local-check", "a digest that stopped not noticed", "UpdatesOverdueCheck",
     "    if age > limit or age < 0:", "    if False:"),
    ("fleet-backup", "a restored file that differs accepted", "FleetBackup.test_a_restore_that_is_not_identical_fails",
     "if p in back and back[p] != seen[p]]", "if False]"),
    ("fleet-backup", "a file that did not come back accepted", "FleetBackup.test_a_restore_that_is_not_identical_fails",
     "lost = [p for p in seen if p not in back]", "lost = []; seen = {p: v for p, v in seen.items() if p in back}"),
    ("fleet-backup", "a folder it cannot list skipped in silence", "FleetBackup.test_everything_it_cannot_read_is_named_before_anything_is_copied",
     "    def unlisted(e):\n", "    def unlisted(e):\n        return\n"),
    ("fleet-backup", "a backup disk that is not mounted taken for one", "FleetBackup.test_a_backup_disk_that_is_not_mounted",
     ', ("/", "the system", empty)]:', "]:"),
    ("fleet-backup", "the home folder's disk taken for a backup disk", "FleetBackup.test_a_backup_disk_that_is_not_mounted",
     '(os.path.expanduser("~"), "your home folder", empty), ', ""),
    ("fleet-backup", "a disk that went away read as files deleted", "FleetBackup.test_a_folder_or_a_disk_that_goes_away_while_it_runs_is_a_failure",
     "        still_there(found)\n", ""),
    ("fleet-backup", "a disk on a loose cable read as files deleted", "FleetBackup.test_a_folder_or_a_disk_that_goes_away_while_it_runs_is_a_failure",
     "    back = [p for p in found.gone if os.path.lexists(p)]", "    back = []"),
    ("fleet-backup", "a renamed computer's archives kept for ever", "FleetBackup.test_two_computers_and_two_configs_keep_apart",
     "-[A-Za-z0-9-]+-{number}-", "-{computer}-{number}-"),
    ("fleet-backup", "another computer's archives deleted", "FleetBackup.test_two_computers_and_two_configs_keep_apart",
     "-[A-Za-z0-9-]+-{number}-", "-[A-Za-z0-9-]+-"),
    ("fleet-backup", "a closed window leaves the scratch folder", "FleetBackup.test_a_stopped_run_says_so_and_cleans_up",
     "SIGNALS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)", "SIGNALS = (signal.SIGTERM, signal.SIGINT)"),
    ("fleet-backup", "a second signal stops the cleaning up", "FleetBackup.test_a_signal_during_the_cleaning_up_does_not_stop_it",
     "    was = {s: signal.signal(s, signal.SIG_IGN) for s in SIGNALS}", "    was = {}"),
    ("fleet-backup", "a killed run's scratch folder left for good", "FleetBackup.test_what_a_killed_run_left_is_deleted_by_the_next",
     "    memory.clear_leftovers()\n", ""),
    ("fleet-backup", "an exclude row with a full path ignored", "FleetBackup.test_what_is_left_out",
     'full_pattern(p) if p.startswith(("/", "~/")) else', "p if p.startswith((\"/\", \"~/\")) else"),
    ("fleet-backup", "a share inside a folder copied too", "FleetBackup.test_another_disk_inside_an_include_is_left_out_and_said",
     "elif st.st_dev != top.st_dev:", "elif False:"),
    ("fleet-backup", "a file that changed during the copy accepted", "FleetBackup.test_a_file_that_changes_while_it_is_copied_fails_and_every_one_is_named",
     "if reader.short or (before.st_size", "if False and (before.st_size"),
    ("fleet-backup", "the same disk accepted without being asked", "FleetBackup.test_what_it_refuses",
     '    if cfg["same_disk"]:\n', "    if True:\n"),
    ("fleet-backup", "a missing backup disk's folder made", "FleetBackup.test_what_it_refuses",
     '    if not os.path.isdir(cfg["to"]):\n', '    os.makedirs(cfg["to"], exist_ok=True)\n    if not os.path.isdir(cfg["to"]):\n'),
    ("fleet-backup", "the archive just made deleted as the oldest", "FleetBackup.test_only_its_own_oldest_archives_are_deleted",
     ' if f != os.path.basename(final)]', "]"),
    ("fleet-backup", "someone else's archive deleted", "FleetBackup.test_only_its_own_oldest_archives_are_deleted",
     'mine = re.compile(rf"{re.escape(name)}-[A-Za-z0-9-]+-{number}-', 'mine = re.compile(rf".*-'),
    ("fleet-backup", "a failed run's unfinished archive left behind", "FleetBackup.test_a_restore_that_is_not_identical_fails",
     "            if os.path.lexists(partial):\n                os.unlink(partial)", "            pass"),
    ("fleet-backup", "a file it cannot read skipped in silence", "FleetBackup.test_everything_it_cannot_read_is_named_before_anything_is_copied",
     '            except OSError as e:\n                shut.append(f"{path}: {e.strerror}")\n    if shut:',
     "            except OSError as e:\n                pass\n    if shut:"),
    ("fleet-backup", "two runs at once", "FleetBackup.test_a_second_run_leaves_the_first_alone",
     "fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)", "pass"),
    ("fleet-backup", "the archives copied into the next archive", "FleetBackup.test_archives_never_go_into_an_archive",
     "elif not os.path.samestat(st, to):", "else:"),
    ("backup-compare", "names compared without Unicode normalisation", "BackupCompare",
     "    src = {nfc(k): v for k, v in source.items()", "    src = {k: v for k, v in source.items()"),
    ("backup-compare", "the grace period ignored", "BackupCompare",
     "(missing if changed < cutoff else pending).append(rel)", "missing.append(rel)"),
    ("backup-compare", "an unknown filter shape skipped", "BackupCompare",
     'raise ValueError(f"filter line {n}: pattern shape not understood',
     'continue\n                raise ValueError(f"filter line {n}: pattern shape not understood'),
    ("backup-compare", "a wildcard in a folder rule accepted", "BackupCompare",
     "            if set(body) & WILD or", "            if False and set(body) & WILD or"),
    ("backup-compare", "an empty source read as all backed up", "BackupCompare",
     "    if not src:     # after the filters", "    if not source:     # after the filters"),
    ("backup-compare", "a nightly permission sweep keeps every file not yet due", "BackupCompare",
     "    if recent * 100 > MAX_RECENT_PCT * len(src):", "    if False:"),
    ("backup-compare", "the sweep rule counting only unstored files", "BackupCompare",
     "    recent = sum(1 for _, changed in src.values() if changed >= cutoff)",
     "    recent = sum(1 for k, (_, changed) in src.items() if changed >= cutoff and k not in dst)"),
    ("backup-compare", "a temporary file left when the write fails", "BackupCompare",
     "        if os.path.exists(tmp):\n            os.remove(tmp)", "        pass"),
    ("backup-compare", "the modified time used, not the change time", "BackupCompare",
     "(st.st_size, st.st_ctime)", "(st.st_size, st.st_mtime)"),
    ("backup-compare", "a /folder/** rule matched at any depth", "BackupCompare",
     "            if folders[:len(want)] == want:",
     "            if any(folders[i:i + len(want)] == want for i in range(len(folders))):"),
    ("backup-compare", "[^...] accepted (fnmatch reads it differently from rclone)", "BackupCompare",
     ' or "[^" in p:', ":"),
    ("backup-compare", "the state copied over in place instead of renamed", "BackupCompare",
     '        os.replace(tmp, cfg["state"])        # a rename', '        shutil.copyfile(tmp, cfg["state"])        # a rename'),
    ("backup-compare", "a name that is not UTF-8 left as it is", "BackupCompare",
     '    return [n.encode("utf-8", "surrogateescape").decode("utf-8", "backslashreplace") for n in names]',
     "    return list(names)"),
    ("backup-compare", "an unreadable folder skipped", "BackupCompare",
     "os.walk(root, onerror=fail)", "os.walk(root)"),
    ("backup-compare", "a store listing that does not parse read as empty", "BackupCompare",
     'raise RuntimeError(f"store listing did not parse: {e}")', "return {}"),
    ("backup-compare", "the list-only key not used", "BackupCompare",
     '    cmd += ["--profile", profile] if profile else []\n', ""),
    ("backup-compare", "an unreadable Standard-tier size not recorded (the ceiling check skipped instead)",
     "BackupCompare", '            if why:                          # kept apart from "error": the reader makes this UNKNOWN\n'
     '                res["standard_error"] = why\n            elif gb > cfg["standard_max_gb"]:',
     '            if gb is not None and gb > cfg["standard_max_gb"]:'),
    ("fleet-local-check", "ok accepted without its proof", "BackupReadBack",
     "    if lacking:\n", "    if lacking:\n        return name, True, 'ok'\n    if False:\n"),
    ("fleet-local-check", "fewer verified files than uploads accepted", "BackupReadBack",
     "    if int(ver) < int(up):", "    if False:"),
    ("fleet-local-check", "a stalled run read as running", "BackupReadBack",
     "        if age <= stall_h:", "        if True:"),
    ("fleet-local-check", "a stale ok accepted", "BackupReadBack",
     "    if age > limit:\n        return name, False, (f\"the last run finished",
     "    if False:\n        return name, False, (f\"the last run finished"),
    ("fleet-local-check", "a time in the future passes", "BackupReadBack",
     "    return None if age < -FUTURE_SLACK_H else age", "    return age"),
    ("fleet-local-check", "a trailing Z not read on an old Python", "BackupReadBack",
     'iso = iso[:-1] + "+00:00" if iso.endswith("Z") else', 'iso = iso if iso.endswith("Z") else'),
    ("fleet-local-check", "an offset without a colon not read on an old Python", "BackupReadBack",
     'else re.sub(r"([+-]\\d\\d)(\\d\\d)$", r"\\1:\\2", iso)', "else iso"),
    ("fleet-local-check", "an unreachable node read as a missing file", "BackupReadBack",
     "    if rc != 0 or not now.isdigit():", "    if False:"),
    ("fleet-local-check", "a comparison that stopped running not noticed", "BackupComparisonReader",
     "    if age > limit_days * 24:", "    if False:"),
    ("fleet-local-check", "a comparison of no files read as fine", "BackupComparisonReader",
     '    if not c.get("source_files"):', "    if False:"),
    ("fleet-local-check", "a check that just broke listed as recovered", "LocalCheck",
     "[n for n in transitions if cur[n]], born_failing, report)", "list(transitions), born_failing, report)"),
    ("fleet-local-check", "a failing check that cannot answer left out of the failing section", "LocalCheck",
     "    failing = [r for r in resolved if not r[1]]\n", "    failing = [r for r in resolved if not r[1] and not r[3]]\n"),
    ("fleet-local-check", "new failures not listed first in the email", "LocalCheck",
     "[r for r in failing if r[0] in new_failures] + [r for r in failing if r[0] not in new_failures]", "failing"),
    ("fleet-local-check", "the full list left out of the email", "LocalCheck",
     'f"ALL CHECKS ({len(resolved)}), in config order", report or', 'f"ALL CHECKS ({len(resolved)}), in config order", 0 or'),
    ("fleet-local-check", "an unreadable Standard-tier size read as fine", "BackupComparisonReader",
     "        return name, None, (f\"{when}: {files}, but", "        return name, True, (f\"{when}: {files}, but"),
]


def mutants():
    tools = {"fleet-update-check": (UPDATE_CHECK, "TEST_FLEET_UPDATE_CHECK"),
             "backup-compare": (BACKUP_COMPARE, "TEST_BACKUP_COMPARE"),
             "fleet-local-check": (LOCAL_CHECK, "TEST_FLEET_LOCAL_CHECK"),
             "fleet-backup": (FLEET_BACKUP, "TEST_FLEET_BACKUP")}
    d = tempfile.mkdtemp(prefix="backup-mutants-")
    survived = []
    try:
        for i, (tool, what, cls, old, new) in enumerate(MUTANTS):
            path, var = tools[tool]
            with open(path) as f:
                src = f.read()
            assert src.count(old) == 1, f"planted defect's text not found exactly once in {tool}: {old[:60]!r}"
            broken = os.path.join(d, f"{tool}-{i}")
            write(broken, src.replace(old, new))
            os.chmod(broken, 0o755)
            r = subprocess.run([sys.executable, os.path.abspath(__file__), cls], stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, timeout=600,
                               env=dict(os.environ, **{var: broken, "PYTHONDONTWRITEBYTECODE": "1"}))
            # Only a failed ASSERTION counts: a copy that crashed on import or mid-test would make
            # every planted defect look caught.
            caught = r.returncode != 0 and re.search(r"^FAILED \(failures=\d+", r.stderr, re.M)
            how = "caught    " if caught else ("✗ CRASHED " if r.returncode else "✗ SURVIVED")
            print(f"  {how}  {what}  ({tool}, {cls.partition('.')[0]})")
            if not caught:
                survived.append(what)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print(f"\n{len(MUTANTS)} planted defects, {len(survived)} survived" + (": " + "; ".join(survived) if survived else ""))
    return 1 if survived else 0


if __name__ == "__main__":
    if "--mutants" in sys.argv:
        sys.exit(mutants())
    unittest.main(verbosity=2)
