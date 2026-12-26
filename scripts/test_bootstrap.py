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
                "docs/peer-conversations/laptop-app.md", "home/dot_config/private_gh/private_hosts.yml",
                "home/dot_env", "home/private_dot_env.tmpl", "home/private_dot_netrc", "home/private__netrc",
                "home/private_dot_npmrc", "home/dot_codex/private_auth.json", "home/private_service-account-prod.json",
                "home/private_dot_ssh/private_id_ed25519", "home/private_dot_ssh/private_work_key",
                "home/private_readonly_id_ed25519", "home/dot_config/gh/private_hosts.yml", "home/dot_kube/private_config"]
WANTED_FILES = [".env.example", "mail.env.template", "home/private_dot_ssh/config", "home/private_dot_ssh/private_config.tmpl",
                "home/private_android_settings.xml", "home/private_dot_ssh/id_ed25519.pub", "home/dot_zshrc",
                "home/dot_config/git/config", "docs/notes.md"]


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
        self.assertEqual(os.listdir(os.path.join(clone, "home")), [".chezmoiignore"])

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
        self.assertEqual((p.returncode, p.stdout), (0, ""), p.stderr)
        with open(os.path.join(clone, "home", "dot_zshrc"), "w") as f:
            f.write("export X=1\n")
        with open(os.path.join(clone, "home", "dot_mytool"), "w") as f:
            f.write("x\n")
        # the FIRST line a user adds at the end must count: a trimmed newline once glued it to the line above
        with open(os.path.join(clone, "home", ".chezmoiignore"), "a") as f:
            f.write(".mytool\n")
        p = subprocess.run(cm + ["apply"], capture_output=True, text=True, env=self.env)
        self.assertEqual((p.returncode, os.listdir(dest)), (0, [".zshrc"]), p.stderr)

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
