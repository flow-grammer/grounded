# Grounded

Grounded is a free, open-source, local-first CLI that adds a safety layer for vibe coding.

It checks AI-generated changes against:
- project memory (`project-memory/`)
- quality and security rules
- proof checks (tests/lint/custom commands)

Then it returns one simple verdict:
- `PASS`
- `REVIEW`
- `BLOCK`

## Demo

![Grounded demo](assets/grounded-demo.gif)

The demo shows one pass through `grounded init`, `grounded install`, and `grounded check`.

## Why

AI coding tools move fast, but teams still struggle with:
- context loss across sessions
- inconsistent code decisions
- security and quality drift
- high manual review burden

Grounded helps by making project context explicit and enforceable.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .

grounded init
grounded check
grounded install
```

`grounded install` is the one-time setup command. It installs repo hooks and agent instructions so checks run consistently in future sessions.

## Commands

| Command | What it does |
|---|---|
| `grounded init` | Creates `project-memory/` starter files |
| `grounded check` | Runs memory/security/quality/proof checks |
| `grounded check --json` | Prints machine-readable JSON report |
| `grounded install` | One-time setup for git hooks, agent files, and CI workflow |
| `grounded never-again` | Converts `past-bugs.md` bullets into enforceable rules |

## One-Time Install Behavior

Run this once per repository:

```bash
grounded install
```

Install options:

```bash
# repo scope (default), only for selected agent CLIs
grounded install --scope repo --agents opencode,codex

# global scope (writes agent instruction files to user config dirs)
grounded install --scope global --agents opencode,codex,claude,antigravity

# global scope + install default git template hook for new repos
grounded install --scope global --agents all --global-git-template

# skip CI workflow in repo mode
grounded install --scope repo --agents all --no-workflow
```

Supported values for `--agents`:

- `opencode`
- `codex`
- `claude`
- `antigravity`
- `all` (default)

It configures:

- `.git/hooks/pre-commit` to auto-run Grounded and block commits only on `BLOCK`
- `AGENTS.md`, `OPENCODE.md`, `CLAUDE.md`, `CODEX.md`, `ANTIGRAVITY.md` with Grounded instructions for agent sessions
- `.github/workflows/grounded.yml` to run checks in CI and comment verdict on PRs

This means tools that load repo instruction files (like OpenCode, Codex CLI, and other agentic IDE/CLI flows) pick up Grounded automatically every session in that repo.

Global mode writes these files:

- OpenCode: `~/.config/opencode/AGENTS.md`
- Codex CLI: `~/.codex/AGENTS.md`
- Claude CLI/Desktop agent tooling: `~/.claude/CLAUDE.md`
- Antigravity: `~/.antigravity/AGENTS.md`

If you add `--global-git-template`, Grounded also writes:

- `~/.git-templates/hooks/pre-commit`

Then set Git once so new repositories inherit the hook template:

```bash
git config --global init.templatedir ~/.git-templates
```

Note: existing repositories do not retroactively inherit template hooks. Run `grounded install --scope repo` in each existing repo.

## Project Memory Files

`grounded init` creates:

- `project-memory/decisions.md`
- `project-memory/glossary.md`
- `project-memory/past-bugs.md`
- `project-memory/rules.toml`
- `project-memory/proofs.toml`

## Rule Format (`rules.toml`)

```toml
[[rule]]
id = "no_todo_in_src"
description = "Avoid TODO/FIXME in production code"
severity = "review" # info|review|block
type = "regex"
pattern = '(?m)^\\s*(#|//|/\\*|\\*)\\s*(TODO|FIXME)'
include = ["src/**", "app/**"]
```

## Proof Format (`proofs.toml`)

```toml
[[proof]]
name = "unit_tests"
command = "PYTHONPATH=src python3 -m unittest discover -s tests -v"
required = false
```

Set `required = true` to turn a failing proof into a `BLOCK` verdict.

## Never Again Rules

Add bullet points in `project-memory/past-bugs.md`, then run:

```bash
grounded never-again
```

Grounded appends generated regex rules into `project-memory/rules.toml`.

- Use normal bullets for `review` severity.
- Prefix with `[block]` to create a `block` severity rule.

## Release

- Current release: `v0.1.0`
- Releases: `https://github.com/flow-grammer/grounded/releases`
