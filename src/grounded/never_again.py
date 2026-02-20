from __future__ import annotations

from pathlib import Path
import re


def generate_rules_from_past_bugs(repo_root: Path) -> list[str]:
    past_bugs_path = repo_root / "project-memory" / "past-bugs.md"
    rules_path = repo_root / "project-memory" / "rules.toml"
    if not past_bugs_path.exists() or not rules_path.exists():
        return []

    bullets = _extract_bullets(past_bugs_path.read_text(encoding="utf-8"))
    if not bullets:
        return []

    existing = rules_path.read_text(encoding="utf-8")
    added_ids: list[str] = []
    blocks: list[str] = []

    for item in bullets:
        severity = "review"
        description = item
        if item.lower().startswith("[block]"):
            severity = "block"
            description = item[7:].strip()
        rule_id = _to_rule_id(description)
        if f'id = "{rule_id}"' in existing:
            continue
        pattern = _to_regex(description)
        block = (
            "\n[[rule]]\n"
            f'id = "{rule_id}"\n'
            f'description = "Never again: {description.replace("\"", "\\\"")}"\n'
            f'severity = "{severity}"\n'
            'type = "regex"\n'
            f"pattern = '{pattern}'\n"
            'include = ["src/**", "app/**"]\n'
        )
        blocks.append(block)
        added_ids.append(rule_id)

    if blocks:
        rules_path.write_text(existing.rstrip() + "\n" + "".join(blocks), encoding="utf-8")
    return added_ids


def _extract_bullets(text: str) -> list[str]:
    output: list[str] = []
    for line in text.splitlines():
        raw = line.strip()
        if raw.startswith("- "):
            value = raw[2:].strip()
            if value:
                output.append(value)
    return output


def _to_rule_id(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return f"never_again_{slug[:40]}"


def _to_regex(value: str) -> str:
    words = [re.escape(word) for word in value.split() if word]
    if not words:
        return ""
    return "(?i)" + ".*".join(words)
