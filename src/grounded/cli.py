from __future__ import annotations

import argparse
from pathlib import Path

from grounded.checks import get_changed_files, run_checks
from grounded.install import (
    SUPPORTED_AGENTS,
    find_repo_root,
    install_agent_files,
    install_global_git_template_hook,
    install_pre_commit_hook,
    install_workflow,
    resolve_agents,
)
from grounded.memory import load_memory, scaffold_memory
from grounded.models import Report
from grounded.never_again import generate_rules_from_past_bugs
from grounded.reporting import render_json, render_text


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()
    if args.command == "init":
        return _run_init(Path(args.path).resolve())
    if args.command == "check":
        return _run_check(Path(args.path).resolve(), output_json=args.json)
    if args.command == "install":
        return _run_install(
            Path(args.path).resolve(),
            scope=args.scope,
            raw_agents=args.agents,
            with_workflow=not args.no_workflow,
            with_agent_files=not args.no_agent_files,
            with_global_git_template=args.global_git_template,
        )
    if args.command == "never-again":
        return _run_never_again(Path(args.path).resolve())
    parser.print_help()
    return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="grounded", description="Memory + proof checks for AI-generated code")
    subparsers = parser.add_subparsers(dest="command")

    init_parser = subparsers.add_parser("init", help="Create project-memory starter files")
    init_parser.add_argument("--path", default=".", help="Repository path")

    check_parser = subparsers.add_parser("check", help="Run checks and print verdict")
    check_parser.add_argument("--path", default=".", help="Repository path")
    check_parser.add_argument("--json", action="store_true", help="Print JSON output")

    install_parser = subparsers.add_parser("install", help="Install hooks, agent files, and CI workflow")
    install_parser.add_argument("--path", default=".", help="Repository path")
    install_parser.add_argument("--scope", choices=["repo", "global"], default="repo", help="Install scope")
    install_parser.add_argument(
        "--agents",
        default="all",
        help=f"Comma-separated agents ({', '.join(SUPPORTED_AGENTS)}, all)",
    )
    install_parser.add_argument("--no-workflow", action="store_true", help="Skip GitHub workflow setup")
    install_parser.add_argument("--no-agent-files", action="store_true", help="Skip AGENTS/CLAUDE/CODEX injection")
    install_parser.add_argument(
        "--global-git-template",
        action="store_true",
        help="Install Grounded pre-commit in ~/.git-templates/hooks/pre-commit",
    )

    never_again_parser = subparsers.add_parser("never-again", help="Generate rules from past-bugs.md")
    never_again_parser.add_argument("--path", default=".", help="Repository path")
    return parser


def _run_init(repo_root: Path) -> int:
    created = scaffold_memory(repo_root)
    if created:
        print("Created:")
        for path in created:
            print(f"- {path.relative_to(repo_root).as_posix()}")
    else:
        print("project-memory already initialized")
    return 0


def _run_check(repo_root: Path, output_json: bool) -> int:
    memory = load_memory(repo_root)
    changed_files = get_changed_files(repo_root)
    findings, proofs = run_checks(repo_root, changed_files, memory)

    verdict = "PASS"
    if any(f.severity == "block" for f in findings):
        verdict = "BLOCK"
    elif any(f.severity == "review" for f in findings):
        verdict = "REVIEW"

    report = Report(verdict=verdict, findings=findings, changed_files=changed_files, proofs=proofs)
    print(render_json(report) if output_json else render_text(report))

    if verdict == "BLOCK":
        return 2
    if verdict == "REVIEW":
        return 1
    return 0


def _run_install(
    path: Path,
    scope: str,
    raw_agents: str,
    with_workflow: bool,
    with_agent_files: bool,
    with_global_git_template: bool,
) -> int:
    if scope == "global":
        repo_root = path
    else:
        repo_root = find_repo_root(path)
        scaffold_memory(repo_root)

    agents = resolve_agents(raw_agents)
    if not agents:
        print("No valid agents selected. Nothing to install.")
        return 1

    if scope == "repo":
        hook_path = install_pre_commit_hook(repo_root)
        if hook_path is None:
            print("No .git directory found. Skipped hook install.")
        else:
            print(f"Installed pre-commit hook: {hook_path.relative_to(repo_root).as_posix()}")

    if with_agent_files:
        touched = install_agent_files(repo_root, agents=agents, scope=scope)
        if touched:
            print("Updated agent instruction files:")
            for file_path in touched:
                if scope == "repo":
                    display = file_path.relative_to(repo_root).as_posix()
                else:
                    display = file_path.as_posix()
                print(f"- {display}")
        else:
            print("Agent instruction files already up to date")

    if scope == "repo" and with_workflow:
        workflow_path = install_workflow(repo_root)
        print(f"Installed workflow: {workflow_path.relative_to(repo_root).as_posix()}")
    elif scope == "global" and with_workflow:
        print("Skipped workflow install for global scope")

    if with_global_git_template:
        template_hook = install_global_git_template_hook()
        print(f"Installed global template hook: {template_hook.as_posix()}")
        print("To apply this template to new repos, run:")
        print("git config --global init.templatedir ~/.git-templates")
        print("For existing repos, run grounded install --scope repo in each repo")

    if scope == "global":
        print(f"Grounded global install complete for agents: {', '.join(agents)}")
    else:
        print(f"Grounded repo install complete for agents: {', '.join(agents)}")
    return 0


def _run_never_again(repo_root: Path) -> int:
    created = generate_rules_from_past_bugs(repo_root)
    if not created:
        print("No new never-again rules generated")
        return 0
    print("Generated never-again rules:")
    for rule_id in created:
        print(f"- {rule_id}")
    return 0
