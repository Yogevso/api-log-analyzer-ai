"""CLI entry point for api-log-analyzer-ai."""

from __future__ import annotations

import sys

import click

from api_log_analyzer.parser import parse_input
from api_log_analyzer.normalizer import normalize, normalize_batch
from api_log_analyzer.prompt_builder import build_prompt, build_batch_prompt
from api_log_analyzer.ai_engine import analyze, analyze_batch
from api_log_analyzer.pattern_detector import detect_patterns
from api_log_analyzer.formatter import format_result


def _read_input(file: str | None, use_stdin: bool) -> str:
    """Read raw input from file or stdin."""
    if file:
        with open(file, encoding="utf-8") as f:
            return f.read()
    if use_stdin or not sys.stdin.isatty():
        return sys.stdin.read()
    click.echo("Error: provide a file argument or use --stdin.", err=True)
    raise SystemExit(1)


class DefaultGroup(click.Group):
    """A Click group that falls through to a default command.

    If the first argument is not a known subcommand and looks like a file
    path, we treat the invocation as ``analyze <file> [options]``.
    """

    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        # If the first positional arg is not a registered command, inject "analyze"
        if args and args[0] not in self.commands and not args[0].startswith("-"):
            args = ["analyze"] + args
        return super().parse_args(ctx, args)


@click.group(cls=DefaultGroup)
def main() -> None:
    """Analyze API failures and suggest fixes.

    \b
    Examples:
        analyze-failure failure.json
        analyze-failure analyze failure.json
        analyze-failure batch failures.json
        echo '{"status_code": 403}' | analyze-failure analyze --stdin
    """


@main.command()
@click.argument("file", required=False, type=click.Path(exists=True))
@click.option("--stdin", "use_stdin", is_flag=True, help="Read input from stdin.")
@click.option("--verbose", is_flag=True, help="Show verbose output including the prompt.")
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["text", "json"]),
    default="text",
    help="Output format.",
)
def analyze_cmd(
    file: str | None,
    use_stdin: bool,
    verbose: bool,
    output_format: str,
) -> None:
    """Analyze a single API failure.

    \b
    Examples:
        analyze-failure failure.json
        analyze-failure analyze --stdin < failure.json
    """
    raw = _read_input(file, use_stdin)
    if not raw.strip():
        click.echo("Error: empty input.", err=True)
        raise SystemExit(1)

    parsed = parse_input(raw)
    failure = normalize(parsed)
    prompt = build_prompt(failure)

    if verbose:
        click.echo("--- Prompt ---")
        click.echo(prompt)
        click.echo("--- End Prompt ---\n")

    result = analyze(prompt)
    output = format_result(result, fmt=output_format)
    click.echo(output)


# Register under the name "analyze" (not "analyze-cmd")
analyze_cmd.name = "analyze"


@main.command()
@click.argument("file", required=False, type=click.Path(exists=True))
@click.option("--stdin", "use_stdin", is_flag=True, help="Read input from stdin.")
@click.option("--verbose", is_flag=True, help="Show verbose output including the prompt.")
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["text", "json"]),
    default="text",
    help="Output format.",
)
def batch(
    file: str | None,
    use_stdin: bool,
    verbose: bool,
    output_format: str,
) -> None:
    """Analyze multiple failures together and detect patterns.

    Accepts a JSON file with a "failures" array (e.g. api-contract-tester output)
    and identifies cross-cutting patterns and systemic root causes.

    \b
    Examples:
        analyze-failure batch failures.json
        analyze-failure batch --stdin < failures.json
    """
    raw = _read_input(file, use_stdin)
    if not raw.strip():
        click.echo("Error: empty input.", err=True)
        raise SystemExit(1)

    parsed = parse_input(raw)
    failures = normalize_batch(parsed)

    if len(failures) < 2:
        click.echo("Note: only 1 failure found — falling back to single analysis.\n", err=True)

    # Detect patterns deterministically
    patterns = detect_patterns(failures)

    # Build batch prompt with pattern context
    prompt = build_batch_prompt(failures, patterns)

    if verbose:
        click.echo("--- Prompt ---")
        click.echo(prompt)
        click.echo("--- End Prompt ---\n")
        if patterns:
            click.echo(f"--- {len(patterns)} pattern(s) detected ---\n")

    result = analyze_batch(prompt, patterns)
    output = format_result(result, fmt=output_format)
    click.echo(output)


if __name__ == "__main__":
    main()
