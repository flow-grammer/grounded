from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tomllib


@dataclass(slots=True)
class Rule:
    id: str
    description: str
    severity: str
    type: str
    pattern: str
    include: list[str]


@dataclass(slots=True)
class Proof:
    name: str
    command: str
    required: bool


@dataclass(slots=True)
class MemoryConfig:
    root: Path
    decisions_present: bool
    glossary_present: bool
    past_bugs_present: bool
    rules: list[Rule]
    proofs: list[Proof]


def load_memory(repo_root: Path) -> MemoryConfig:
    memory_root = repo_root / "project-memory"
    rules = _load_rules(memory_root / "rules.toml")
    proofs = _load_proofs(memory_root / "proofs.toml")
    return MemoryConfig(
        root=memory_root,
        decisions_present=(memory_root / "decisions.md").exists(),
        glossary_present=(memory_root / "glossary.md").exists(),
        past_bugs_present=(memory_root / "past-bugs.md").exists(),
        rules=rules,
        proofs=proofs,
    )


def scaffold_memory(repo_root: Path) -> list[Path]:
    memory_root = repo_root / "project-memory"
    memory_root.mkdir(parents=True, exist_ok=True)

    templates = {
        "decisions.md": "# Decisions\n\nDocument architecture and non-obvious choices here.\n",
        "glossary.md": "# Glossary\n\nList domain words and definitions used by the team.\n",
        "past-bugs.md": "# Past Bugs\n\nRecord bug patterns that should never repeat.\n",
        "rules.toml": (
            "[[rule]]\n"
            "id = \"no_todo_in_src\"\n"
            "description = \"Avoid TODO/FIXME in production code\"\n"
            "severity = \"review\"\n"
            "type = \"regex\"\n"
            "pattern = '(?m)^\\s*(#|//|/\\*|\\*)\\s*(TODO|FIXME)'\n"
            "include = [\"src/**\", \"app/**\"]\n"
        ),
        "proofs.toml": (
            "[[proof]]\n"
            "name = \"unit_tests\"\n"
            "command = \"PYTHONPATH=src python3 -m unittest discover -s tests -v\"\n"
            "required = false\n"
        ),
    }

    created: list[Path] = []
    for filename, body in templates.items():
        file_path = memory_root / filename
        if file_path.exists():
            continue
        file_path.write_text(body, encoding="utf-8")
        created.append(file_path)
    return created


def _load_rules(path: Path) -> list[Rule]:
    if not path.exists():
        return []
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    rows = data.get("rule", [])
    output: list[Rule] = []
    for row in rows:
        output.append(
            Rule(
                id=str(row.get("id", "unnamed_rule")),
                description=str(row.get("description", "")),
                severity=str(row.get("severity", "review")),
                type=str(row.get("type", "regex")),
                pattern=str(row.get("pattern", "")),
                include=[str(item) for item in row.get("include", ["**/*"])],
            )
        )
    return output


def _load_proofs(path: Path) -> list[Proof]:
    if not path.exists():
        return []
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    rows = data.get("proof", [])
    output: list[Proof] = []
    for row in rows:
        output.append(
            Proof(
                name=str(row.get("name", "unnamed_proof")),
                command=str(row.get("command", "")),
                required=bool(row.get("required", False)),
            )
        )
    return output
