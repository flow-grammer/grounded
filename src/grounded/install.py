from __future__ import annotations

from pathlib import Path
import re

SUPPORTED_AGENTS = ("opencode", "codex", "claude", "antigravity")


PRE_COMMIT_MANAGED_BLOCK = """# >>> GROUNDED START >>>
if command -v grounded >/dev/null 2>&1; then
  grounded check --json >/tmp/grounded-report.json
  status=$?
  if [ "$status" -eq 2 ]; then
    echo "Grounded verdict is BLOCK. Commit stopped."
    grounded check
    exit 1
  fi
  if [ "$status" -eq 1 ]; then
    echo "Grounded verdict is REVIEW. Commit allowed."
  fi
else
  echo "grounded command not found; skipping Grounded checks"
fi
# <<< GROUNDED END <<<
"""

AGENT_SNIPPET = """# >>> GROUNDED START >>>
Grounded is installed in this repository.

Before finalizing code changes:
1. Run `grounded check`.
2. If verdict is `BLOCK`, fix issues before commit/PR.
3. If verdict is `REVIEW`, call out findings explicitly in your response.

Use project context from `project-memory/` when planning and implementing changes.
# <<< GROUNDED END <<<
"""

WORKFLOW_CONTENT = """name: Grounded

on:
  pull_request:
  push:
    branches: [main, master]

jobs:
  grounded:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      pull-requests: write
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install Grounded
        run: |
          python -m pip install --upgrade pip
          pip install .

      - name: Init memory files
        run: grounded init

      - name: Run Grounded
        id: grounded
        run: |
          set +e
          grounded check --json > grounded-report.json
          status=$?
          cat grounded-report.json
          echo "status=$status" >> "$GITHUB_OUTPUT"
          exit 0

      - name: Comment verdict on PR
        if: github.event_name == 'pull_request'
        uses: actions/github-script@v7
        env:
          GROUNDED_STATUS: ${{ steps.grounded.outputs.status }}
        with:
          script: |
            const fs = require('fs')
            const report = JSON.parse(fs.readFileSync('grounded-report.json', 'utf8'))
            const status = Number(process.env.GROUNDED_STATUS || '0')
            const verdict = report.verdict || 'UNKNOWN'
            const findings = Array.isArray(report.findings) ? report.findings : []
            const top = findings.slice(0, 10).map((f) => `- ${f.severity?.toUpperCase?.() || 'INFO'} ${f.category || ''}: ${f.message || ''}`)
            const body = [
              `## Grounded Verdict: ${verdict}`,
              '',
              top.length ? top.join('\n') : '- No findings',
              '',
              'Run `grounded check` locally for full details.'
            ].join('\n')
            await github.rest.issues.createComment({
              owner: context.repo.owner,
              repo: context.repo.repo,
              issue_number: context.issue.number,
              body
            })

      - name: Fail on BLOCK verdict
        run: |
          if [ "${{ steps.grounded.outputs.status }}" = "2" ]; then
            echo "Grounded returned BLOCK"
            exit 1
          fi
"""


def find_repo_root(start: Path) -> Path:
    current = start.resolve()
    for candidate in [current, *current.parents]:
        if (candidate / ".git").exists():
            return candidate
    return current


def install_pre_commit_hook(repo_root: Path) -> Path | None:
    hooks_dir = repo_root / ".git" / "hooks"
    if not hooks_dir.exists():
        return None
    hooks_dir.mkdir(parents=True, exist_ok=True)
    hook_path = hooks_dir / "pre-commit"
    if hook_path.exists():
        content = hook_path.read_text(encoding="utf-8")
    else:
        content = "#!/usr/bin/env sh\nset -e\n"

    content = _replace_managed_block(content, PRE_COMMIT_MANAGED_BLOCK)
    hook_path.write_text(content, encoding="utf-8")
    hook_path.chmod(0o755)
    return hook_path


def resolve_agents(raw_agents: str) -> list[str]:
    tokens = [token.strip().lower() for token in raw_agents.split(",") if token.strip()]
    if not tokens or "all" in tokens:
        return list(SUPPORTED_AGENTS)

    output: list[str] = []
    for token in tokens:
        if token not in SUPPORTED_AGENTS:
            continue
        if token not in output:
            output.append(token)
    return output


def install_agent_files(repo_root: Path, agents: list[str], scope: str, home_dir: Path | None = None) -> list[Path]:
    created_or_updated: list[Path] = []
    targets = _agent_targets(repo_root, agents, scope, home_dir=home_dir)
    for path in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            content = path.read_text(encoding="utf-8")
        else:
            content = ""
        updated = _replace_managed_block(content, AGENT_SNIPPET)
        if updated != content:
            path.write_text(updated, encoding="utf-8")
            created_or_updated.append(path)
    return created_or_updated


def install_workflow(repo_root: Path) -> Path:
    workflow_path = repo_root / ".github" / "workflows" / "grounded.yml"
    workflow_path.parent.mkdir(parents=True, exist_ok=True)
    workflow_path.write_text(WORKFLOW_CONTENT, encoding="utf-8")
    return workflow_path


def install_global_git_template_hook(home_dir: Path | None = None) -> Path:
    home = home_dir or Path.home()
    hook_path = home / ".git-templates" / "hooks" / "pre-commit"
    hook_path.parent.mkdir(parents=True, exist_ok=True)
    if hook_path.exists():
        content = hook_path.read_text(encoding="utf-8")
    else:
        content = "#!/usr/bin/env sh\nset -e\n"

    content = _replace_managed_block(content, PRE_COMMIT_MANAGED_BLOCK)
    hook_path.write_text(content, encoding="utf-8")
    hook_path.chmod(0o755)
    return hook_path


def _replace_managed_block(content: str, block: str) -> str:
    pattern = re.compile(r"# >>> GROUNDED START >>>.*?# <<< GROUNDED END <<<\n?", re.S)
    clean = re.sub(pattern, "", content).rstrip()
    if clean:
        return f"{clean}\n\n{block}"
    return block


def _agent_targets(repo_root: Path, agents: list[str], scope: str, home_dir: Path | None = None) -> list[Path]:
    home = home_dir or Path.home()
    targets: list[Path] = []

    if scope == "global":
        mapping = {
            "opencode": [home / ".config" / "opencode" / "AGENTS.md"],
            "codex": [home / ".codex" / "AGENTS.md"],
            "claude": [home / ".claude" / "CLAUDE.md"],
            "antigravity": [home / ".antigravity" / "AGENTS.md"],
        }
    else:
        mapping = {
            "opencode": [repo_root / "AGENTS.md", repo_root / "OPENCODE.md"],
            "codex": [repo_root / "AGENTS.md", repo_root / "CODEX.md"],
            "claude": [repo_root / "AGENTS.md", repo_root / "CLAUDE.md"],
            "antigravity": [repo_root / "AGENTS.md", repo_root / "ANTIGRAVITY.md"],
        }

    for agent in agents:
        for path in mapping.get(agent, []):
            if path not in targets:
                targets.append(path)
    return targets
