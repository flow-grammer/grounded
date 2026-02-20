from __future__ import annotations

from fnmatch import fnmatch
from pathlib import Path
import re
import subprocess

from grounded.memory import MemoryConfig
from grounded.models import Finding, ProofResult

_CODE_EXTENSIONS = {
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".php",
    ".rb",
    ".c",
    ".cc",
    ".cpp",
    ".h",
    ".hpp",
}

_SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"(?i)api[_-]?key\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}['\"]"),
]


def get_changed_files(repo_root: Path) -> list[str]:
    staged = _run_git_diff(repo_root, ["git", "diff", "--name-only", "--cached"])
    unstaged = _run_git_diff(repo_root, ["git", "diff", "--name-only"])
    changed = sorted({*staged, *unstaged})
    if changed:
        return changed

    output: list[str] = []
    for path in repo_root.rglob("*"):
        if not path.is_file():
            continue
        if ".git" in path.parts:
            continue
        output.append(path.relative_to(repo_root).as_posix())
    return output


def run_checks(repo_root: Path, changed_files: list[str], memory: MemoryConfig) -> tuple[list[Finding], list[ProofResult]]:
    findings: list[Finding] = []

    findings.extend(_memory_presence_findings(memory))
    findings.extend(_rule_findings(repo_root, changed_files, memory))
    findings.extend(_secret_findings(repo_root, changed_files))
    findings.extend(_test_coverage_findings(changed_files))

    proofs = _run_proofs(repo_root, memory)
    for proof in proofs:
        if proof.ok:
            continue
        findings.append(
            Finding(
                severity=proof.severity(),
                category="proof",
                message=f"Proof failed: {proof.name}",
                rule_id=proof.name,
            )
        )
    return findings, proofs


def _run_git_diff(repo_root: Path, command: list[str]) -> list[str]:
    try:
        result = subprocess.run(
            command,
            cwd=repo_root,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except FileNotFoundError:
        return []
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _memory_presence_findings(memory: MemoryConfig) -> list[Finding]:
    findings: list[Finding] = []
    if not memory.decisions_present:
        findings.append(
            Finding(
                severity="review",
                category="memory",
                message="Missing project-memory/decisions.md",
                file="project-memory/decisions.md",
            )
        )
    if not memory.glossary_present:
        findings.append(
            Finding(
                severity="info",
                category="memory",
                message="Missing project-memory/glossary.md",
                file="project-memory/glossary.md",
            )
        )
    if not memory.past_bugs_present:
        findings.append(
            Finding(
                severity="info",
                category="memory",
                message="Missing project-memory/past-bugs.md",
                file="project-memory/past-bugs.md",
            )
        )
    return findings


def _rule_findings(repo_root: Path, changed_files: list[str], memory: MemoryConfig) -> list[Finding]:
    findings: list[Finding] = []
    for rule in memory.rules:
        if rule.type != "regex" or not rule.pattern:
            continue
        pattern = re.compile(rule.pattern)
        for relative in changed_files:
            if not _matches_any(relative, rule.include):
                continue
            file_path = repo_root / relative
            if not file_path.exists() or not file_path.is_file():
                continue
            text = _safe_read_text(file_path)
            if text is None:
                continue
            if pattern.search(text):
                findings.append(
                    Finding(
                        severity=_normalize_severity(rule.severity),
                        category="rule",
                        message=rule.description or f"Rule matched: {rule.id}",
                        file=relative,
                        rule_id=rule.id,
                    )
                )
    return findings


def _secret_findings(repo_root: Path, changed_files: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for relative in changed_files:
        file_path = repo_root / relative
        if not file_path.exists() or not file_path.is_file():
            continue
        if file_path.suffix and file_path.suffix not in _CODE_EXTENSIONS and "env" not in relative.lower():
            continue
        text = _safe_read_text(file_path)
        if text is None:
            continue
        for pattern in _SECRET_PATTERNS:
            if pattern.search(text):
                findings.append(
                    Finding(
                        severity="block",
                        category="security",
                        message="Possible secret detected",
                        file=relative,
                        rule_id="secret_pattern",
                    )
                )
                break
    return findings


def _test_coverage_findings(changed_files: list[str]) -> list[Finding]:
    source_changed = any(path.startswith(("src/", "app/")) and _is_code_file(path) for path in changed_files)
    tests_changed = any("test" in path.lower() for path in changed_files)
    if source_changed and not tests_changed:
        return [
            Finding(
                severity="review",
                category="quality",
                message="Source code changed without related test changes",
                rule_id="missing_test_change",
            )
        ]
    return []


def _run_proofs(repo_root: Path, memory: MemoryConfig) -> list[ProofResult]:
    output: list[ProofResult] = []
    for proof in memory.proofs:
        if not proof.command.strip():
            continue
        result = subprocess.run(
            proof.command,
            cwd=repo_root,
            shell=True,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        output.append(
            ProofResult(
                name=proof.name,
                command=proof.command,
                required=proof.required,
                ok=result.returncode == 0,
                output=result.stdout.strip()[-2000:],
            )
        )
    return output


def _normalize_severity(value: str) -> str:
    normalized = value.lower().strip()
    if normalized in {"info", "review", "block"}:
        return normalized
    return "review"


def _matches_any(relative_path: str, patterns: list[str]) -> bool:
    for pattern in patterns:
        if fnmatch(relative_path, pattern):
            return True
    return False


def _safe_read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def _is_code_file(path: str) -> bool:
    return Path(path).suffix in _CODE_EXTENSIONS
