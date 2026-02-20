from __future__ import annotations

import json

from grounded.models import Report


def render_text(report: Report) -> str:
    lines: list[str] = []
    lines.append(f"Verdict: {report.verdict}")
    lines.append(f"Changed files: {len(report.changed_files)}")
    lines.append("")

    if report.findings:
        lines.append("Findings:")
        for finding in report.findings:
            location = f" ({finding.file})" if finding.file else ""
            rule = f" [{finding.rule_id}]" if finding.rule_id else ""
            lines.append(f"- {finding.severity.upper()} {finding.category}{location}{rule}: {finding.message}")
    else:
        lines.append("Findings:")
        lines.append("- None")

    if report.proofs:
        lines.append("")
        lines.append("Proofs:")
        for proof in report.proofs:
            status = "PASS" if proof.ok else "FAIL"
            required = "required" if proof.required else "optional"
            lines.append(f"- {proof.name}: {status} ({required})")

    return "\n".join(lines)


def render_json(report: Report) -> str:
    return json.dumps(report.to_dict(), indent=2)
