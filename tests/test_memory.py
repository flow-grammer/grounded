from pathlib import Path
import tempfile
import unittest

from grounded.memory import load_memory, scaffold_memory


class MemoryTests(unittest.TestCase):
    def test_scaffold_creates_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            created = scaffold_memory(root)
            self.assertTrue(created)
            self.assertTrue((root / "project-memory" / "decisions.md").exists())
            self.assertTrue((root / "project-memory" / "rules.toml").exists())

    def test_load_memory_reads_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scaffold_memory(root)
            config = load_memory(root)
            self.assertTrue(config.decisions_present)
            self.assertEqual(len(config.rules), 1)
            self.assertEqual(config.rules[0].id, "no_todo_in_src")
            self.assertEqual(len(config.proofs), 1)
            self.assertIn("PYTHONPATH=src", config.proofs[0].command)


if __name__ == "__main__":
    unittest.main()
