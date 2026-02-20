from pathlib import Path
import subprocess
import tempfile
import unittest

from grounded.install import (
    find_repo_root,
    install_agent_files,
    install_global_git_template_hook,
    install_pre_commit_hook,
    install_workflow,
    resolve_agents,
)


class InstallTests(unittest.TestCase):
    def test_find_repo_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init"], cwd=root, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            nested = root / "a" / "b"
            nested.mkdir(parents=True)
            self.assertEqual(find_repo_root(nested), root)

    def test_install_pre_commit_hook(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init"], cwd=root, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            hook_path = install_pre_commit_hook(root)
            self.assertIsNotNone(hook_path)
            content = hook_path.read_text(encoding="utf-8")
            self.assertIn("GROUNDED START", content)

    def test_install_agent_files_and_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            touched = install_agent_files(root, agents=["opencode", "codex"], scope="repo")
            self.assertTrue(touched)
            self.assertTrue((root / "AGENTS.md").exists())
            workflow = install_workflow(root)
            self.assertTrue(workflow.exists())

    def test_global_agent_file_targets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            touched = install_agent_files(home, agents=["codex", "claude"], scope="global", home_dir=home)
            self.assertTrue(any(str(path).endswith(".codex/AGENTS.md") for path in touched))
            self.assertTrue(any(str(path).endswith(".claude/CLAUDE.md") for path in touched))

    def test_resolve_agents(self) -> None:
        self.assertEqual(resolve_agents("all"), ["opencode", "codex", "claude", "antigravity"])
        self.assertEqual(resolve_agents("codex,claude"), ["codex", "claude"])
        self.assertEqual(resolve_agents("unknown"), [])

    def test_install_global_git_template_hook(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            hook_path = install_global_git_template_hook(home_dir=home)
            self.assertTrue(hook_path.exists())
            content = hook_path.read_text(encoding="utf-8")
            self.assertIn("GROUNDED START", content)


if __name__ == "__main__":
    unittest.main()
