"""RF-13: the install path of this repository needs no github.com.

The organization left GitHub on 2026-12-06 (https://github.com/passioncode-ai answers 404). The quick start in
README.md and the Install row in AGENTS.md clone from the organization's Forgejo. These tests read the clone
commands the documents give and run them in a clean environment where every github.com URL is rewritten to a
scheme git cannot open, against a throwaway forge (a bare copy of this checkout) that stands in for
`ssh://git@127.0.0.1:2222/`.
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORGE = "ssh://git@127.0.0.1:2222/"
INSTALL_DOCS = ("README.md", "AGENTS.md")
GITHUB_PREFIXES = ("https://github.com/", "http://github.com/", "git@github.com:", "ssh://git@github.com/")


def clone_commands(text: str) -> list[str]:
    """Every inline `git clone ...` command in a Markdown text."""
    return [m.group(1) for m in re.finditer(r"`(git clone [^`]+)`", text)]


def run(argv, cwd, env):
    return subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=120)


class InstallDocsTest(unittest.TestCase):
    def test_every_clone_command_names_the_forge(self):
        found = 0
        for name in INSTALL_DOCS:
            for cmd in clone_commands((ROOT / name).read_text(encoding="utf-8")):
                found += 1
                url = shlex.split(cmd)[2]
                self.assertTrue(url.startswith(FORGE), f"{name}: {cmd}")
                self.assertNotIn("github.com", url, f"{name}: {cmd}")
        self.assertGreaterEqual(found, 2, "README.md and AGENTS.md each give the clone command")

    def test_install_docs_send_no_one_to_github_for_the_install(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        start = readme.index("## Quick start")
        quick_start = readme[start:readme.index("## License", start)]
        for line in quick_start.splitlines():
            if "github.com" in line:
                self.assertIn("404", line, f"a github.com mention in the quick start must say it is gone: {line}")


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class CleanInstallWithGithubBlockedTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="rf13-clean-install-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        forge_root = self.tmp / "forge"
        bare = forge_root / "passioncode-ai" / ".github.git"
        bare.parent.mkdir(parents=True)
        made = subprocess.run(["git", "clone", "--quiet", "--bare", str(ROOT), str(bare)],
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(made.returncode, 0, made.stderr)
        gitconfig = self.tmp / "gitconfig"
        lines = [f'[url "{forge_root.as_uri()}/"]', f"\tinsteadOf = {FORGE}", '[url "blocked-github://"]']
        lines += [f"\tinsteadOf = {p}" for p in GITHUB_PREFIXES]
        gitconfig.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=str(gitconfig), GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
                        HOME=str(self.tmp))
        self.work = self.tmp / "work"
        self.work.mkdir()

    def test_the_documented_clone_works_with_github_blocked(self):
        cmd = clone_commands((ROOT / "README.md").read_text(encoding="utf-8"))[0]
        done = run(shlex.split(cmd), self.work, self.env)
        self.assertEqual(done.returncode, 0, done.stderr)
        clone = self.work / ".github"
        self.assertTrue((clone / "profile" / "README.md").is_file())
        head = run(["git", "log", "-1", "--oneline"], clone, self.env)
        self.assertEqual(head.returncode, 0, head.stderr)
        self.assertEqual(len(head.stdout.strip().splitlines()), 1)

    def test_github_is_really_blocked(self):
        done = run(["git", "clone", "https://github.com/passioncode-ai/.github", "old"], self.work, self.env)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("blocked-github", done.stderr)


if __name__ == "__main__":
    unittest.main()
