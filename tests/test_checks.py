from pathlib import Path
import tempfile
import unittest

from grounded.checks import run_checks
from grounded.memory import load_memory, scaffold_memory


class CheckTests(unittest.TestCase):
    def test_rule_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scaffold_memory(root)
            src = root / "src"
            src.mkdir()
            file_path = src / "a.py"
            file_path.write_text("# TODO: fix\n", encoding="utf-8")

            memory = load_memory(root)
            findings, _proofs = run_checks(root, ["src/a.py"], memory)
            self.assertTrue(any(f.rule_id == "no_todo_in_src" for f in findings))

    def test_missing_test_change_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scaffold_memory(root)
            src = root / "src"
            src.mkdir()
            (src / "main.py").write_text("print('ok')\n", encoding="utf-8")
            memory = load_memory(root)

            findings, _proofs = run_checks(root, ["src/main.py"], memory)
            self.assertTrue(any(f.rule_id == "missing_test_change" for f in findings))


if __name__ == "__main__":
    unittest.main()
