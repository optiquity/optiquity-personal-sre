#!/usr/bin/env python3
"""Tests for bootstrap.sh: the directory answer, and the repo it leaves behind — stdlib only.

    python3 scripts/test_bootstrap.py

bootstrap.sh is run WHOLE, as a user runs it, in a throwaway $HOME with an existing clone, answering its
directory prompt on stdin. Nothing is created on any git host: every run passes --no-create-repo. The one test
that needs the real chezmoi says so when it is skipped.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOTSTRAP = os.path.join(ROOT, "bootstrap.sh")


REAL_CHEZMOI = shutil.which("chezmoi")


class Bootstrap(unittest.TestCase):
    """A throwaway home, a stand-in chezmoi, and bootstrap.sh run whole."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="bootstrap-test-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, "home")
        self.work = os.path.join(self.tmp, "work")              # where bootstrap.sh is run from
        fakebin = os.path.join(self.tmp, "fakebin")
        for d in (self.home, self.work, fakebin):
            os.makedirs(d)
        with open(os.path.join(fakebin, "chezmoi"), "w") as f:   # present, so no install question is asked
            f.write("#!/bin/sh\nexit 0\n")
        os.chmod(os.path.join(fakebin, "chezmoi"), 0o755)
        self.env = dict(os.environ, HOME=self.home, PATH=fakebin + os.pathsep + os.environ["PATH"],
                        GIT_CONFIG_GLOBAL=os.devnull)

    def clone(self, path):
        os.makedirs(path)
        subprocess.run(["git", "init", "-q", path], check=True, env=self.env)
        return path

    def run_bootstrap(self, typed_dir):
        p = subprocess.run(["bash", BOOTSTRAP, "--no-create-repo", "--repo-name", "personal-sre",
                            "--role", "workstation", "--git-user", "tester"],
                           input=typed_dir + "\n", capture_output=True, text=True, cwd=self.work, env=self.env,
                           timeout=60)
        return p.returncode, p.stdout + p.stderr


class DirectoryAnswer(Bootstrap):
    def test_a_typed_tilde_means_the_home_folder(self):
        # `read` stores "~/my-sre" literally; used as typed, it named a folder called "~" in the current one
        clone = self.clone(os.path.join(self.home, "my-sre"))
        rc, out = self.run_bootstrap("~/my-sre")
        self.assertEqual(rc, 0, out[-800:])
        self.assertIn("Found an existing clone at %s" % clone, out)
        self.assertTrue(os.path.isfile(os.path.join(clone, "CLAUDE.md")), "it seeded the clone")
        self.assertFalse(os.path.exists(os.path.join(self.work, "~")), "no folder literally named ~")

    def test_a_relative_answer_is_made_absolute(self):
        self.clone(os.path.join(self.work, "my-sre"))
        clone = os.path.join(os.path.realpath(self.work), "my-sre")   # macOS: /var is /private/var
        rc, out = self.run_bootstrap("my-sre/")
        self.assertEqual(rc, 0, out[-800:])
        self.assertIn("dir: %s   role:" % clone, out)
        self.assertIn('cd "%s"' % clone, out, "the hand-off names a path that works from anywhere")

    def test_another_users_home_is_refused(self):
        rc, out = self.run_bootstrap("~someone/my-sre")
        self.assertEqual(rc, 2, out[-800:])
        self.assertIn("~user", out)


# Under their own names, and under the names `chezmoi add` gives them
SECRET_FILES = [".env", "prod/.env.local", ".envrc", ".netrc", "_netrc", ".git-credentials", ".pgpass", ".npmrc", ".pypirc",
                "id_ed25519", ".ssh/work_key", "auth.json", "api-token.txt", "GITHUB_TOKEN", "Secrets.yaml", "Credentials.json",
                "gcp-service-account-prod.json", ".kube/config", ".docker/config.json", "server.pem", "site.key", "vault.kdbx", "mail.env", "Passwords.csv",
                "docs/peer-conversations/laptop-app.md", "docs/password-manager/api-token.txt",
                "home/dot_config/fleet-monitoring/fleet-backup.memory", "home/private_dot_config/fleet-monitoring/local-check.state", "home/secrets/x", "home/dot_config/private_gh/private_hosts.yml",
                "home/dot_env", "home/private_dot_env.tmpl", "home/private_dot_netrc", "home/private__netrc",
                "home/private_dot_npmrc", "home/dot_codex/private_auth.json", "home/private_service-account-prod.json",
                "home/private_dot_ssh/private_id_ed25519", "home/private_dot_ssh/private_work_key",
                "home/private_readonly_id_ed25519", "home/dot_config/gh/private_hosts.yml", "home/dot_kube/private_config"]
WANTED_FILES = [".env.example", "mail.env.template", "home/private_dot_ssh/config", "home/private_dot_ssh/private_config.tmpl",
                "home/private_android_settings.xml", "home/private_dot_ssh/id_ed25519.pub", "home/dot_zshrc",
                "home/dot_config/git/config", "docs/notes.md", "docs/password-manager/DESIGN.md"]


class SeededRepo(Bootstrap):
    def seed(self, name="my-sre", files=(), existing=False):
        """Seed a clone the way the setup prompt has an AI session do it: every answer an option, nothing on stdin."""
        clone = os.path.join(self.home, name)
        if not existing:
            self.clone(clone)
        for path, text in files:
            os.makedirs(os.path.dirname(os.path.join(clone, path)) or clone, exist_ok=True)
            with open(os.path.join(clone, path), "w") as f:
                f.write(text)
        p = subprocess.run(["bash", BOOTSTRAP, "--no-create-repo", "--dir", clone, "--repo-name", name, "--role",
                            "workstation", "--git-user", "tester"], stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, cwd=self.work, env=self.env, timeout=60)
        self.assertEqual(p.returncode, 0, (p.stdout + p.stderr)[-800:])
        return clone, p.stdout + p.stderr

    def git(self, clone, *args):
        return subprocess.run(["git", "-C", clone, *args], capture_output=True, text=True, env=self.env)

    def test_the_first_commit_cannot_carry_a_secret_file(self):
        clone, out = self.seed()
        self.git(clone, "config", "core.ignorecase", "false")       # as on Linux, where GITHUB_TOKEN is not github_token
        for path in SECRET_FILES + WANTED_FILES:
            os.makedirs(os.path.dirname(os.path.join(clone, path)) or clone, exist_ok=True)
            with open(os.path.join(clone, path), "w") as f:
                f.write("x")
        self.git(clone, "add", "-A")
        staged = self.git(clone, "ls-files").stdout.split("\n")
        self.assertEqual([p for p in SECRET_FILES if p in staged], [], "a secret file was staged")
        for f in ("CLAUDE.md", ".gitignore", ".chezmoiroot", "home/.chezmoiignore", "docs/onboarding/PLAN.md",
                  "docs/peer-messaging/PEER-MESSAGING.md", *WANTED_FILES):
            self.assertIn(f, staged, "the ignore list must not block what bootstrap adds, or an ordinary file")
        self.assertNotIn("would let these be committed", out)

    def test_an_ignore_list_already_there_is_kept_and_its_gaps_named(self):
        clone, out = self.seed(files=[(".gitignore", "node_modules\n.env\n")])
        with open(os.path.join(clone, ".gitignore")) as f:
            self.assertTrue(f.read().startswith("node_modules\n.env\n"), "the owner's list is kept")
        line = next(l for l in out.splitlines() if "would let these be committed" in l)
        self.assertIn(".netrc", line)
        self.assertNotIn(" .env ", line + " ", "a file it does ignore is not named")

    def test_a_secret_file_already_committed_is_named(self):
        clone = self.clone(os.path.join(self.home, "had-one"))
        for path in (".env", "notes.md"):
            with open(os.path.join(clone, path), "w") as f:
                f.write("x")
        self.git(clone, "add", "-A")
        self.git(clone, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "first")
        _, out = self.seed("had-one", existing=True)
        named = out.split("Already committed, although")[1].split("Review + your first commit")[0]
        self.assertIn(".env", named.split())
        self.assertNotIn("notes.md", named)

    def test_only_home_is_the_chezmoi_source(self):
        clone, _ = self.seed()
        with open(os.path.join(clone, ".chezmoiroot")) as f:
            self.assertEqual(f.read(), "home\n")
        self.assertEqual(sorted(os.listdir(os.path.join(clone, "home"))), [".chezmoiignore", "dot_config", "dot_local"])

    TOOL = "home/dot_local/bin/executable_fleet-update-check"

    def test_the_health_tools_are_added_to_a_new_layout_only(self):
        clone, out = self.seed()
        self.assertTrue(os.access(os.path.join(clone, self.TOOL), os.X_OK))
        self.assertIn(self.TOOL, out, "it is on the list of what was added")
        self.assertEqual(os.listdir(self.home), ["my-sre"], "nothing is written outside the clone")
        # a repo already laid out this way may be applied on several computers: say how, don't do it
        clone, out = self.seed("in-use", files=[(".chezmoiroot", "home\n"), ("home/dot_zshrc", "x\n")])
        self.assertFalse(os.path.exists(os.path.join(clone, "home", "dot_local")))
        self.assertIn("were not added: this repo is already in use", out)
        # a second run on a repo that has them has nothing to say about them
        self.assertNotIn("were not added", self.seed(existing=True)[1])

    def test_health_tools_already_on_this_computer_are_not_covered_by_fresh_ones(self):
        os.makedirs(os.path.join(self.home, ".config", "fleet-monitoring"))
        clone, out = self.seed()
        self.assertFalse(os.path.exists(os.path.join(clone, "home", "dot_config")))
        self.assertIn("this computer has them already", out)

    def commit(self, clone, path, text):
        with open(os.path.join(clone, path), "w") as f:
            f.write(text)
        self.git(clone, "add", "-A")
        return self.git(clone, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x")

    def test_the_first_commit_goes_through_the_scan_and_a_secret_does_not(self):
        clone, out = self.seed()
        self.assertIn("runs before each commit in this clone", out)
        p = self.commit(clone, "notes.md", "the router is 192.168." + "1.1 and the disk-usage-report-every-monday runs\n")
        self.assertEqual(p.returncode, 0, "everything bootstrap adds must pass, and an address is no secret:\n" + p.stderr)
        self.assertIn("no secret found", p.stderr)
        p = self.commit(clone, "leak.md", "export API_" + "KEY=abcd1234efgh5678\n")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("leak.md:1\n", p.stderr)
        self.assertNotIn("abcd1234", p.stderr, "it says where, and never prints the secret")
        self.assertEqual(self.git(clone, "rev-list", "--count", "HEAD").stdout, "1\n")
        self.assertIn("already runs before each commit", self.seed(existing=True)[1])

    def test_a_hook_that_would_stop_or_replace_something_is_not_turned_on(self):
        clone, out = self.seed("had-one", files=[("old.md", "PASS" + "WORD=hunter2hunter2\n")])
        self.assertIn("its hook is NOT on yet", out)
        self.assertIn("old.md:1\n", out)
        self.assertNotIn("hunter2", out)
        self.assertFalse(os.path.lexists(os.path.join(clone, ".git", "hooks", "pre-commit")))
        own = self.clone(os.path.join(self.home, "own-hook"))
        os.makedirs(os.path.join(own, ".git", "hooks"), exist_ok=True)
        with open(os.path.join(own, ".git", "hooks", "pre-commit"), "w") as f:
            f.write("#!/bin/sh\n")
        _, out = self.seed("own-hook", existing=True)
        self.assertIn("has a commit hook of its own", out)
        with open(os.path.join(own, ".git", "hooks", "pre-commit")) as f:
            self.assertEqual(f.read(), "#!/bin/sh\n")
        self.git(self.clone(os.path.join(self.home, "hooks-elsewhere")), "config", "core.hooksPath", ".husky")
        self.assertIn("has a commit hook of its own", self.seed("hooks-elsewhere", existing=True)[1])

    def test_a_repo_that_chezmoi_applies_from_its_top_is_told_how_to_get_the_tools(self):
        _, out = self.seed(files=[("dot_zshrc", "x\n")])
        self.assertIn("tools were not added: this repo has no home/ folder", out)

    def test_a_scan_that_cannot_look_for_secrets_only_is_not_turned_on(self):
        clone, out = self.seed(files=[("scripts/grep-guard.sh", "#!/bin/sh\n# an older one\n"), (".chezmoiroot", "home\n")])
        self.assertIn("No scan for secrets was turned on", out)
        self.assertFalse(os.path.lexists(os.path.join(clone, ".git", "hooks", "pre-commit")))

    def test_the_scan_proves_itself_once_and_again_after_a_change(self):
        clone, _ = self.seed()
        first = self.commit(clone, "a.md", "a\n").stderr
        second = self.commit(clone, "b.md", "b\n").stderr
        with open(os.path.join(clone, "scripts", "grep-guard.sh"), "a") as f:
            f.write("# changed\n")
        third = self.commit(clone, "c.md", "c\n").stderr
        self.assertEqual(["self-test" in e for e in (first, second, third)], [True, False, True])
        self.assertTrue(all("no secret found" in e for e in (first, second, third)))

    def test_a_branch_from_before_the_scan_is_scanned_too(self):
        clone = self.clone(os.path.join(self.home, "older"))
        self.commit(clone, "a.md", "a\n")
        self.git(clone, "branch", "older")
        self.seed("older", existing=True)
        self.assertEqual(self.commit(clone, "b.md", "b\n").returncode, 0)
        tree = os.path.join(self.home, "older-tree")
        self.git(clone, "worktree", "add", "-q", tree, "older")
        self.assertFalse(os.path.exists(os.path.join(tree, "scripts")))
        p = self.commit(tree, "c.md", "c\n")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("no secret found", p.stderr)
        self.assertEqual(self.commit(tree, "d.md", "export API_" + "KEY=abcd1234efgh5678\n").returncode, 1)

    def test_the_rules_file_names_the_files_that_bootstrap_made(self):
        clone, _ = self.seed()
        with open(os.path.join(clone, "CLAUDE.md")) as f:
            text = f.read()
        for left in ("<registry-file>", "<docs-dir>", "<your-repo-name>", "<git-user>"):
            self.assertNotIn(left, text)
        self.assertIn("`PROJECTS.md`", text)

    def test_every_link_in_the_new_repo_leads_somewhere(self):
        clone, _ = self.seed()
        pages = [os.path.join(d, f) for d, _, fs in os.walk(clone) for f in fs if f.endswith(".md")]
        self.assertGreater(len(pages), 15)
        dead = []
        for page in pages:
            with open(page) as f:
                for target in re.findall(r"\]\(([^)\s]+)\)", f.read()):
                    if not re.match(r"[a-z]+:|#", target) and not os.path.exists(
                            os.path.join(os.path.dirname(page), target.split("#")[0])):
                        dead.append("%s: %s" % (os.path.relpath(page, clone), target))
        self.assertEqual(dead, [])

    def test_nobody_at_the_keyboard_is_told_which_option_to_give(self):
        for given, wanted in ((["--no-create-repo"], "--repo-name"),
                              (["--no-create-repo", "--repo-name", "x"], "--dir"),
                              (["--no-create-repo", "--repo-name", "x", "--dir", "x"], "--role")):
            p = subprocess.run(["bash", BOOTSTRAP, *given], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               cwd=self.work, env=self.env, timeout=60)
            self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
            self.assertIn("Give it as an option: %s " % wanted, p.stderr)

    def bootstrap(self, *args, typed=""):
        return subprocess.run(["bash", BOOTSTRAP, *args], input=typed, capture_output=True, text=True, cwd=self.work,
                              env=self.env, timeout=60)

    def test_the_framework_is_never_seeded(self):
        copy = os.path.join(self.tmp, "framework")
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git"))
        self.git(self.tmp, "init", "-q", copy)
        for target in (ROOT, copy):
            p = self.bootstrap("--no-create-repo", "--dir", target, "--repo-name", "x", "--role", "x", "--git-user", "x")
            self.assertEqual((p.returncode, "is a copy of the framework itself" in p.stderr), (2, True), p.stdout + p.stderr)
        self.assertFalse(os.path.exists(os.path.join(copy, "PROJECTS.md")))

    def test_a_created_repo_lands_in_the_folder_asked_for_even_if_that_is_there(self):
        # a stand-in for GitHub: `gh repo create` makes a bare repo, `gh repo clone` clones it
        hub = os.path.join(self.tmp, "hub.git")
        with open(os.path.join(self.tmp, "fakebin", "gh"), "w") as f:
            f.write('''#!/bin/sh
case "$1 $2" in
  "auth status") echo "Token scopes: 'repo'" ;;
  "repo view")   exit 1 ;;
  "repo create") git init -q --bare "%s" ;;
  "repo clone")  git clone -q "%s" "$4" ;;
  *) exit 9 ;;
esac
''' % (hub, hub))
        os.chmod(os.path.join(self.tmp, "fakebin", "gh"), 0o755)
        target = os.path.join(self.home, "Developer", "sre two")
        os.makedirs(target)
        p = self.bootstrap("--repo-name", "sre-two", "--dir", target, "--role", "workstation", "--git-user", "x", typed="y\n")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertTrue(os.path.exists(os.path.join(target, "CLAUDE.md")), p.stdout)
        self.assertEqual(os.listdir(self.work), [])

    def test_a_role_in_your_own_words_and_a_name_no_host_would_take(self):
        clone = self.clone(os.path.join(self.home, "r"))
        role = "media | backup & more \\ x"
        p = self.bootstrap("--no-create-repo", "--dir", clone, "--repo-name", "r", "--role", role, "--git-user", "x")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(os.path.join(clone, "docs", "onboarding", "PLAN.md")) as f:
            self.assertIn(role, f.read())
        self.assertEqual([f for _, _, fs in os.walk(clone) for f in fs if f.endswith(".new")], [])
        p = self.bootstrap("--no-create-repo", "--dir", clone, "--repo-name", "my|repo", "--role", "x", "--git-user", "x")
        self.assertEqual((p.returncode, "use letters, digits" in p.stderr), (2, True), p.stderr)

    def test_an_option_without_its_value_is_named(self):
        p = subprocess.run(["bash", BOOTSTRAP, "--no-create-repo", "--dir"], stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, cwd=self.work, env=self.env, timeout=60)
        self.assertEqual((p.returncode, "--dir needs a value" in p.stderr), (2, True), p.stderr)

    def test_without_a_repo_the_steps_by_hand_work_as_printed(self):
        target = os.path.join(self.home, "by-hand")
        args = ["--no-create-repo", "--dir", target, "--repo-name", "by-hand", "--role", "workstation", "--git-user", "tester"]
        p = subprocess.run(["bash", BOOTSTRAP, *args], stdin=subprocess.DEVNULL, capture_output=True, text=True, cwd=self.work,
                           env=self.env, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('git clone https://github.com/tester/by-hand.git "%s"' % target, p.stdout)
        self.clone(target)
        printed = p.stdout.split("3. Seed it:")[1].split("Or let your AI CLI")[0]
        p = subprocess.run(["bash", "-c", printed], stdin=subprocess.DEVNULL, capture_output=True, text=True, cwd=self.work,
                           env=self.env, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertTrue(os.path.exists(os.path.join(target, "CLAUDE.md")))

    def test_a_repo_that_is_already_a_chezmoi_source_keeps_its_layout(self):
        # adding the marker there would make chezmoi stop seeing every file it manages (guide/05a)
        for n, path in enumerate(("dot_zshrc", "private_dot_ssh/config", ".chezmoiignore", "run_once_x.sh", "empty_dot_hushlogin",
                                  "readonly_dot_x", "bin/tool")):
            clone, out = self.seed("repo%d" % n, files=[(path, "x\n")])
            self.assertFalse(os.path.exists(os.path.join(clone, ".chezmoiroot")), path)
            self.assertFalse(os.path.exists(os.path.join(clone, "home")), path)
            self.assertIn("already holds: %s\n" % path.split("/")[0], out, path)

    def test_a_repo_with_only_ordinary_files_gets_the_layout(self):
        clone, out = self.seed(files=[(f, "x\n") for f in ("README.md", "LICENSE", "CONTRIBUTING.md", ".editorconfig", ".DS_Store",
                                                           ".github/workflows/x.yml", ".vscode/settings.json")])
        self.assertTrue(os.path.exists(os.path.join(clone, ".chezmoiroot")))
        self.assertNotIn("were NOT added", out)

    def test_the_ignore_template_runs_nothing_until_it_is_used(self):
        # chezmoi runs {{ }} on a line starting with # too: with no role set, the example stopped every command
        with open(os.path.join(ROOT, "skeleton", "chezmoiignore.template")) as f:
            text = f.read()
        self.assertNotIn("{{", re.sub(r"\{\{-? ?/\*.*?\*/ ?-?\}\}", "", text, flags=re.S))
        self.assertIn('{{ if ne .role "server" }}', text, "the example is still there to copy")

    @unittest.skipUnless(REAL_CHEZMOI, "needs the real chezmoi, not installed here")
    def test_real_chezmoi_applies_settings_and_no_documents(self):
        clone, _ = self.seed()
        dest = os.path.join(self.tmp, "dest")
        os.makedirs(dest)
        cm = [REAL_CHEZMOI, "--source", clone, "--destination", dest, "--config", os.path.join(self.tmp, "none.toml"),
              "--config-format", "toml", "--cache", os.path.join(self.tmp, "cache"),
              "--persistent-state", os.path.join(self.tmp, "state.db")]
        p = subprocess.run(cm + ["managed"], capture_output=True, text=True, env=self.env)
        self.assertEqual((p.returncode, {l.split("/")[0] for l in p.stdout.split()}), (0, {".config", ".local"}), p.stderr)
        with open(os.path.join(clone, "home", "dot_zshrc"), "w") as f:
            f.write("export X=1\n")
        with open(os.path.join(clone, "home", "dot_mytool"), "w") as f:
            f.write("x\n")
        # the FIRST line a user adds at the end must count: a trimmed newline once glued it to the line above
        with open(os.path.join(clone, "home", ".chezmoiignore"), "a") as f:
            f.write(".mytool\n")
        p = subprocess.run(cm + ["apply"], capture_output=True, text=True, env=self.env)
        self.assertEqual((p.returncode, sorted(os.listdir(dest))), (0, [".config", ".local", ".zshrc"]), p.stderr)
        p = subprocess.run([os.path.join(dest, ".local/bin/fleet-local-check"), "--dry-run"], capture_output=True, text=True,
                           env=dict(self.env, HOME=dest), stdin=subprocess.DEVNULL, timeout=60)
        self.assertIn("] disk space: ", p.stdout, "an installed tool runs, with its own settings")

    def test_the_setup_prompt_says_where_the_framework_is_and_runs_this_script(self):
        with open(os.path.join(ROOT, "GETTING-STARTED.md")) as f:
            prompt = f.read().split("**The prompt (copy the whole block):**")[1].split("```")[1]
        self.assertIn("https://github.com/optiquity/optiquity-personal-sre", prompt)
        command = prompt.split("/bootstrap.sh ")[1].split("\n   It adds")[0]
        usage = subprocess.run(["bash", BOOTSTRAP, "--help"], capture_output=True, text=True, env=self.env).stdout
        options = re.findall(r"--[a-z-]+", command)
        self.assertEqual(sorted(options), ["--dir", "--git-host", "--git-user", "--no-create-repo", "--repo-name", "--role"])
        for option in options:
            self.assertIn(option, usage)


if __name__ == "__main__":
    unittest.main(verbosity=2)
