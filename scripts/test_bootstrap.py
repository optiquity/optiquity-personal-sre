#!/usr/bin/env python3
"""Tests for bootstrap.sh's directory answer — stdlib only.

    python3 scripts/test_bootstrap.py

bootstrap.sh is run WHOLE, as a user runs it, in a throwaway $HOME with an existing clone, answering its
directory prompt on stdin. Nothing is created on any git host: every run passes --no-create-repo.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOTSTRAP = os.path.join(ROOT, "bootstrap.sh")


class DirectoryAnswer(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
