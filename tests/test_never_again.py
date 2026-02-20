from pathlib import Path
import tempfile
import unittest

from grounded.memory import scaffold_memory
from grounded.never_again import generate_rules_from_past_bugs


class NeverAgainTests(unittest.TestCase):
    def test_generate_rules_from_past_bugs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scaffold_memory(root)
            past_bugs = root / "project-memory" / "past-bugs.md"
            past_bugs.write_text(
                "# Past Bugs\n\n- Forgot tenant_id filter in list query\n- [block] Hardcoded API key in source\n",
                encoding="utf-8",
            )

            created = generate_rules_from_past_bugs(root)
            self.assertEqual(len(created), 2)
            rules = (root / "project-memory" / "rules.toml").read_text(encoding="utf-8")
            self.assertIn("never_again_forgot_tenant_id_filter_in_list_query", rules)
            self.assertIn('severity = "block"', rules)


if __name__ == "__main__":
    unittest.main()
