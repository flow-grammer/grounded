from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

Severity = Literal["info", "review", "block"]
Verdict = Literal["PASS", "REVIEW", "BLOCK"]


@dataclass(slots=True)
class Finding:
    severity: Severity
    category: str
    message: str
    file: str | None = None
    rule_id: str | None = None

    def to_dict(self) -> dict[str, str]:
        raw = asdict(self)
        return {k: v for k, v in raw.items() if v is not None}


@dataclass(slots=True)
class ProofResult:
    name: str
    command: str
    required: bool
    ok: bool
    output: str

    def severity(self) -> Severity:
        if self.ok:
            return "info"
        return "block" if self.required else "review"


@dataclass(slots=True)
class Report:
    verdict: Verdict
    findings: list[Finding]
    changed_files: list[str]
    proofs: list[ProofResult]

    def to_dict(self) -> dict[str, object]:
        return {
            "verdict": self.verdict,
            "changed_files": self.changed_files,
            "findings": [finding.to_dict() for finding in self.findings],
            "proofs": [
                {
                    "name": p.name,
                    "command": p.command,
                    "required": p.required,
                    "ok": p.ok,
                    "output": p.output,
                }
                for p in self.proofs
            ],
        }
