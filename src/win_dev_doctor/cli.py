"""CLI entrypoint for win-dev-doctor (`wdd`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from win_dev_doctor import __version__
from win_dev_doctor.checks.caches import clean_cache_dir, format_bytes, scan_caches
from win_dev_doctor.checks.path_health import inspect_path
from win_dev_doctor.checks.ports import kill_port, list_listening_ports
from win_dev_doctor.fixer import apply_fixes, rollback_last_fix
from win_dev_doctor.mcp_setup import CLIENTS, configure_client, detect_installed_clients
from win_dev_doctor.models import CheckResult, Status
from win_dev_doctor.registry import discover_checks
from win_dev_doctor.reporter import render_html_report, render_markdown_report

app = typer.Typer(
    name="wdd",
    help="Fast, modular CLI doctor for Windows developers.",
    no_args_is_help=True,
    rich_markup_mode="rich",
)

console = Console()

STATUS_BADGE: dict[Status, str] = {
    Status.OK: "[bold green]OK[/bold green]",
    Status.INFO: "[bold cyan]INFO[/bold cyan]",
    Status.WARN: "[bold yellow]WARN[/bold yellow]",
    Status.FAIL: "[bold red]FAIL[/bold red]",
}


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"win-dev-doctor {__version__}")
        raise typer.Exit()


@app.callback()
def _root_callback(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            "-V",
            callback=_version_callback,
            is_eager=True,
            help="Show version and exit.",
        ),
    ] = False,
) -> None:
    """Fast, modular CLI doctor for Windows developers."""


@app.command()
def check(
    only: Annotated[
        str | None,
        typer.Option(
            "--only",
            help="Comma-separated list of check IDs to run (e.g. path,long-paths,git).",
        ),
    ] = None,
    verbose: Annotated[
        bool,
        typer.Option("--verbose", "-v", help="Show detailed findings and fix hints."),
    ] = False,
    quiet: Annotated[
        bool,
        typer.Option("--quiet", "-q", help="Show only warnings and failures."),
    ] = False,
    json_out: Annotated[
        bool,
        typer.Option("--json", help="Emit machine-readable JSON output."),
    ] = False,
    strict: Annotated[
        bool,
        typer.Option("--strict", help="Exit with code 1 if any check warns or fails."),
    ] = False,
) -> None:
    """Run all Windows developer health checks."""
    selected = only.split(",") if only else None
    checks = discover_checks(selected)
    if not checks:
        console.print("[red]No matching checks found.[/red] Run `wdd list` to see available IDs.")
        raise typer.Exit(code=1)

    results: list[CheckResult] = [chk.run() for chk in checks]
    counts = {s: sum(1 for r in results if r.status == s) for s in Status}
    failed = counts[Status.FAIL] > 0 or (strict and counts[Status.WARN] > 0)

    if json_out:
        console.print_json(json.dumps([r.to_dict() for r in results], indent=2))
        if strict and failed:
            raise typer.Exit(code=1)
        return

    table = Table(title=f"win-dev-doctor v{__version__}", show_lines=False, expand=True)
    table.add_column("Status", width=6, no_wrap=True)
    table.add_column("Check", style="bold", width=26, no_wrap=True)
    table.add_column("Summary")

    for res in results:
        if quiet and res.status not in (Status.WARN, Status.FAIL):
            continue
        table.add_row(STATUS_BADGE[res.status], res.name, res.summary)

    console.print(table)

    actionable = [
        r
        for r in results
        if (verbose and (r.details or r.fix_hint)) or r.status in (Status.WARN, Status.FAIL)
    ]
    if actionable:
        console.print()
        for res in actionable:
            lines: list[str] = []
            for item in res.details:
                lines.append(f"  - {item}")
            if res.fix_hint:
                lines.append(f"  [bold]Fix:[/bold] {res.fix_hint}")
            if lines:
                console.print(
                    Panel(
                        "\n".join(lines),
                        title=f"{STATUS_BADGE[res.status]} {res.name} ({res.check_id})",
                        border_style="yellow" if res.status == Status.WARN else "cyan",
                    )
                )

    console.print(
        f"\nSummary: [green]{counts[Status.OK]} ok[/green], "
        f"[cyan]{counts[Status.INFO]} info[/cyan], "
        f"[yellow]{counts[Status.WARN]} warn[/yellow], "
        f"[red]{counts[Status.FAIL]} fail[/red]"
    )

    if failed:
        raise typer.Exit(code=1)


@app.command("list")
def list_checks() -> None:
    """List all auto-discovered diagnostic checks."""
    checks = discover_checks()
    table = Table(title="Available Checks", expand=True)
    table.add_column("ID", style="bold cyan", no_wrap=True)
    table.add_column("Category", style="magenta", no_wrap=True)
    table.add_column("Name", style="bold")
    table.add_column("Description")

    for chk in checks:
        table.add_row(chk.id, chk.category, chk.name, chk.description)

    console.print(table)


@app.command()
def ports(
    all_ports: Annotated[
        bool,
        typer.Option("--all", "-a", help="Show all listening TCP ports, not just common dev ports."),
    ] = False,
    port: Annotated[
        int | None,
        typer.Option("--port", "-p", help="Filter by a specific port number."),
    ] = None,
    json_out: Annotated[
        bool,
        typer.Option("--json", help="Emit JSON output."),
    ] = False,
) -> None:
    """Inspect active listening TCP ports and owning processes."""
    dev_only = not all_ports and port is None
    entries = list_listening_ports(dev_only=dev_only, port_filter=port)

    if json_out:
        payload = [
            {
                "port": e.port,
                "address": e.address,
                "pid": e.pid,
                "process": e.process_name,
                "exe": e.exe,
            }
            for e in entries
        ]
        console.print_json(json.dumps(payload, indent=2))
        return

    if not entries:
        scope = f"port {port}" if port is not None else ("any port" if all_ports else "common dev ports")
        console.print(f"[green]No listening processes found on {scope}.[/green]")
        if dev_only:
            console.print("Tip: pass `--all` to inspect every listening TCP port.")
        return

    title = "Listening TCP Ports" if all_ports or port else "Listening Dev Ports (use --all for all)"
    table = Table(title=title, expand=True)
    table.add_column("Port", style="bold cyan", justify="right", no_wrap=True)
    table.add_column("Bind", no_wrap=True)
    table.add_column("PID", justify="right", no_wrap=True)
    table.add_column("Process", style="bold")
    table.add_column("Executable", overflow="fold")

    for e in entries:
        table.add_row(str(e.port), e.address, str(e.pid), e.process_name, e.exe or "-")

    console.print(table)


@app.command()
def kill(
    port: Annotated[
        int,
        typer.Argument(help="TCP port number whose listening process should be terminated."),
    ],
    force: Annotated[
        bool,
        typer.Option("--force", "-f", help="Force-kill immediately instead of graceful terminate."),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip confirmation prompt."),
    ] = False,
) -> None:
    """Terminate the process listening on a given TCP port."""
    matches = list_listening_ports(port_filter=port)
    if not matches:
        console.print(f"[yellow]Nothing is listening on port {port}.[/yellow]")
        raise typer.Exit(code=0)

    unique_procs = {(m.pid, m.process_name) for m in matches}
    proc_summary = ", ".join(f"{name} (PID {pid})" for pid, name in sorted(unique_procs))

    if not yes:
        confirmed = typer.confirm(f"Kill {proc_summary} on port {port}?", default=True)
        if not confirmed:
            console.print("Aborted.")
            raise typer.Exit(code=0)

    killed, errors = kill_port(port, force=force)
    for item in killed:
        console.print(f"[green]Killed[/green] {item.process_name} (PID {item.pid}) on port {item.port}")
    for err in errors:
        console.print(f"[red]Error:[/red] {err}")

    if errors:
        raise typer.Exit(code=1)


@app.command("path")
def path_cmd(
    show_all: Annotated[
        bool,
        typer.Option("--all", "-a", help="Print every PATH entry in order."),
    ] = False,
    fix: Annotated[
        bool,
        typer.Option("--fix", help="Back up and remove missing/duplicate entries from user PATH."),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip confirmation prompt when using --fix."),
    ] = False,
    json_out: Annotated[
        bool,
        typer.Option("--json", help="Emit JSON output."),
    ] = False,
) -> None:
    """Analyze Windows PATH for missing directories, duplicates, and shadowed binaries."""
    if fix:
        _run_fix_flow(dry_run=False, yes=yes, fix_path=True, fix_git=False)
        return

    report = inspect_path()

    if json_out:
        console.print_json(
            json.dumps(
                {
                    "total_entries": len(report.entries),
                    "missing": report.missing,
                    "duplicates": report.duplicates,
                    "shadows": report.shadows,
                    "entries": report.entries if show_all else [],
                },
                indent=2,
            )
        )
        return

    console.print(f"[bold]PATH entries:[/bold] {len(report.entries)}")

    if report.missing:
        console.print(f"\n[bold yellow]Missing directories ({len(report.missing)}):[/bold yellow]")
        for item in report.missing:
            console.print(f"  - {item}")
    else:
        console.print("[green]No missing directories.[/green]")

    if report.duplicates:
        console.print(f"\n[bold yellow]Duplicate entries ({len(report.duplicates)}):[/bold yellow]")
        for item in report.duplicates:
            console.print(f"  - {item}")
    else:
        console.print("[green]No duplicate entries.[/green]")

    if report.shadows:
        console.print(f"\n[bold yellow]Shadowed binaries ({len(report.shadows)}):[/bold yellow]")
        for binary, locations in report.shadows.items():
            console.print(f"  - [bold]{binary}[/bold]:")
            for idx, loc in enumerate(locations):
                tag = "[green](active)[/green]" if idx == 0 else "[dim](shadowed)[/dim]"
                console.print(f"      {loc} {tag}")
    else:
        console.print("[green]No shadowed dev binaries detected.[/green]")

    if show_all:
        console.print("\n[bold]All PATH entries (in resolution order):[/bold]")
        for idx, entry in enumerate(report.entries, start=1):
            console.print(f"  {idx:>2}. {entry}")


@app.command()
def clean(
    target: Annotated[
        str | None,
        typer.Option("--target", "-t", help="Comma-separated cache IDs to clean (e.g. pip,uv,npm)."),
    ] = None,
    older_than: Annotated[
        int | None,
        typer.Option(
            "--older-than",
            min=0,
            help="Only clean cache files/directories not modified in the last N days.",
        ),
    ] = None,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Preview reclaimable space without deleting anything."),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Delete without confirmation prompt."),
    ] = False,
) -> None:
    """Measure and safely clean Windows developer package caches."""
    caches = scan_caches(older_than_days=older_than)
    if target:
        wanted = {t.strip().lower() for t in target.split(",") if t.strip()}
        caches = [c for c in caches if c.id.lower() in wanted]

    if not caches:
        console.print("[green]No matching non-empty developer caches found.[/green]")
        return

    table = Table(title="Developer Caches", expand=True)
    table.add_column("ID", style="bold cyan", no_wrap=True)
    table.add_column("Cache", style="bold")
    table.add_column("Size", justify="right", style="yellow", no_wrap=True)
    table.add_column("Path", overflow="fold")

    total_bytes = 0
    for item in caches:
        total_bytes += item.size_bytes
        table.add_row(item.id, item.name, format_bytes(item.size_bytes), str(item.path))

    console.print(table)
    console.print(f"\nTotal reclaimable: [bold yellow]{format_bytes(total_bytes)}[/bold yellow]")

    if dry_run:
        console.print("[cyan]Dry run — no files were deleted.[/cyan]")
        return

    if not yes:
        prompt = f"Clean {len(caches)} cache folder(s) (~{format_bytes(total_bytes)})?"
        confirmed = typer.confirm(prompt, default=False)
        if not confirmed:
            console.print("Aborted.")
            raise typer.Exit(code=0)

    total_reclaimed = 0
    total_failed = 0
    for item in caches:
        reclaimed, failed = clean_cache_dir(item.path, older_than_days=older_than)
        total_reclaimed += reclaimed
        total_failed += failed
        note = f" ({failed} locked/skipped)" if failed else ""
        console.print(f"  [green]Cleaned[/green] {item.id}: freed {format_bytes(reclaimed)}{note}")

    console.print(f"\n[bold green]Done![/bold green] Reclaimed {format_bytes(total_reclaimed)}.")
    if total_failed:
        console.print(f"[yellow]{total_failed} item(s) were in use and safely skipped.[/yellow]")


@app.command()
def report(
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write report to a file instead of stdout."),
    ] = None,
    fmt: Annotated[
        str | None,
        typer.Option("--format", "-f", help="Report format: md or html (auto-detected from -o extension)."),
    ] = None,
    redact: Annotated[
        bool,
        typer.Option("--redact/--no-redact", help="Mask local username in paths for safe sharing."),
    ] = True,
    only: Annotated[
        str | None,
        typer.Option(
            "--only",
            help="Comma-separated list of check IDs to run (e.g. path,long-paths,git).",
        ),
    ] = None,
) -> None:
    """Generate a shareable Markdown or standalone HTML diagnostic report."""
    chosen = (fmt or "").strip().lower()
    if not chosen:
        is_html = output is not None and output.suffix.lower() in {".html", ".htm"}
        chosen = "html" if is_html else "md"

    if chosen not in {"md", "html"}:
        console.print(f"[red]Unsupported format '{chosen}'. Use 'md' or 'html'.[/red]")
        raise typer.Exit(code=2)

    checks = discover_checks(selected_ids=only.split(",") if only else None)
    if not checks:
        console.print("[red]No matching checks found.[/red] Run `wdd list` to see available IDs.")
        raise typer.Exit(code=1)
    results = [chk.run() for chk in checks]
    rendered = (
        render_html_report(results, redact=redact)
        if chosen == "html"
        else render_markdown_report(results, redact=redact)
    )

    if output is not None:
        output.write_text(rendered, encoding="utf-8")
        console.print(f"[green]Report written to[/green] {output}")
    else:
        typer.echo(rendered)


def _run_fix_flow(*, dry_run: bool, yes: bool, fix_path: bool, fix_git: bool) -> None:
    preview = apply_fixes(dry_run=True, fix_path=fix_path, fix_git=fix_git)
    path_plan = preview.path_plan
    git_plan = preview.git_plan

    has_path = bool(path_plan and path_plan.has_changes)
    has_git = bool(git_plan and git_plan.has_changes)
    if not has_path and not has_git:
        console.print("[green]Nothing to fix — user PATH and Git settings already look clean.[/green]")
        return

    if path_plan and path_plan.has_changes:
        console.print("[bold yellow]User PATH cleanup:[/bold yellow]")
        for item in path_plan.removed_missing:
            console.print(f"  - remove missing: {item}")
        for item in path_plan.removed_duplicates:
            console.print(f"  - remove duplicate: {item}")

    if git_plan and git_plan.has_changes:
        console.print("[bold yellow]Git global config:[/bold yellow]")
        for key, (old_val, new_val) in git_plan.changes.items():
            console.print(f"  - {key}: `{old_val or 'unset'}` -> `{new_val}`")

    if dry_run:
        console.print("\n[cyan]Dry run — no changes were applied.[/cyan]")
        return

    if not yes:
        confirmed = typer.confirm("Apply these changes (a backup will be saved first)?", default=True)
        if not confirmed:
            console.print("Aborted.")
            raise typer.Exit(code=0)

    result = apply_fixes(dry_run=False, fix_path=fix_path, fix_git=fix_git)
    if result.backup_file:
        console.print(f"[dim]Backup saved:[/dim] {result.backup_file}")
    console.print("[bold green]Fixes applied.[/bold green] Run `wdd fix --rollback` to undo.")


@app.command()
def fix(
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Preview PATH and Git fixes without applying them."),
    ] = False,
    rollback: Annotated[
        bool,
        typer.Option("--rollback", help="Restore the most recent PATH/Git backup."),
    ] = False,
    no_path: Annotated[
        bool,
        typer.Option("--no-path", help="Skip user PATH cleanup."),
    ] = False,
    no_git: Annotated[
        bool,
        typer.Option("--no-git", help="Skip Git config updates."),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Apply fixes without confirmation prompt."),
    ] = False,
) -> None:
    """Safely fix user PATH and Git Windows settings with automatic backup and rollback."""
    if rollback:
        restored = rollback_last_fix()
        if restored is None:
            console.print("[yellow]No backups found to roll back.[/yellow]")
            raise typer.Exit(code=1)
        console.print(f"[green]Restored backup:[/green] {restored}")
        return

    _run_fix_flow(dry_run=dry_run, yes=yes, fix_path=not no_path, fix_git=not no_git)


@app.command()
def setup(
    client: Annotated[
        str | None,
        typer.Option(
            "--client",
            "-c",
            help="Comma-separated clients (claude-desktop, claude-code, cursor, vscode) or 'all'.",
        ),
    ] = None,
    runner: Annotated[
        str,
        typer.Option("--runner", help="MCP launch command: 'uvx' (default) or 'wdd'."),
    ] = "uvx",
    remove: Annotated[
        bool,
        typer.Option("--remove", help="Remove win-dev-doctor from the selected client configs."),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Preview config changes without writing files."),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Apply changes without confirmation prompt."),
    ] = False,
) -> None:
    """Register win-dev-doctor in Claude Desktop, Claude Code, Cursor, or VS Code MCP config."""
    mode = runner.strip().lower()
    if mode not in {"uvx", "wdd"}:
        console.print(f"[red]Invalid runner '{runner}'. Choose 'uvx' or 'wdd'.[/red]")
        raise typer.Exit(code=2)
    use_uvx = mode == "uvx"

    if client:
        raw = [c.strip().lower() for c in client.split(",") if c.strip()]
        if "all" in raw:
            targets = list(CLIENTS.keys())
        else:
            unknown = [c for c in raw if c not in CLIENTS]
            if unknown:
                console.print(
                    f"[red]Unknown client(s): {', '.join(unknown)}. "
                    f"Available: {', '.join(CLIENTS.keys())}[/red]"
                )
                raise typer.Exit(code=2)
            targets = raw
    else:
        targets = detect_installed_clients()
        if not targets:
            console.print(
                "[yellow]No existing AI client configs detected.[/yellow] "
                "Specify one explicitly, e.g. `wdd setup --client claude-code` or `--client all`."
            )
            return

    previews = [configure_client(cid, use_uvx=use_uvx, remove=remove, dry_run=True) for cid in targets]
    pending = [p for p in previews if p.status in {"added", "updated", "removed"}]
    errors = [p for p in previews if p.status == "error"]

    for item in previews:
        console.print(f"  [cyan]{item.status}[/cyan]: {item.client_name} -> {item.config_path}")
        if item.error:
            console.print(f"    [red]{item.error}[/red]")

    if errors and not pending:
        raise typer.Exit(code=1)

    if not pending:
        console.print("[green]All selected MCP configs are already up to date.[/green]")
        return

    if dry_run:
        console.print("\n[cyan]Dry run — no files were modified.[/cyan]")
        return

    if not yes:
        confirmed = typer.confirm(f"Update {len(pending)} MCP config file(s)?", default=True)
        if not confirmed:
            console.print("Aborted.")
            raise typer.Exit(code=0)

    for item in pending:
        applied = configure_client(item.client_id, use_uvx=use_uvx, remove=remove, dry_run=False)
        note = f" (backup: {applied.backup_path.name})" if applied.backup_path else ""
        console.print(f"[green]{applied.status.title()}[/green] {applied.client_name}{note}")

    if errors:
        raise typer.Exit(code=1)


@app.command()
def mcp() -> None:
    """Start a stdio MCP (Model Context Protocol) server for Claude Code / Cursor / AI agents."""
    from win_dev_doctor.mcp_server import serve_stdio

    serve_stdio()


def main() -> None:
    app()
