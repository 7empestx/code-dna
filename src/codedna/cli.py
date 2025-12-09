"""
Code DNA Command Line Interface.

Usage:
    codedna analyze <path>           Analyze a file or directory
    codedna compare <path1> <path2>  Compare two files
    codedna anomalies <path>         Find unusual code patterns
    codedna insights <path>          Get AI-powered insights
"""

import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

from codedna import __version__

console = Console()


def print_banner():
    """Print the Code DNA banner."""
    banner = """
[bold blue]╔═══════════════════════════════════════════════╗
║             [white]CODE DNA[/white] [dim]v{version}[/dim]              ║
║   [dim]Extract the genetic fingerprint of code[/dim]   ║
╚═══════════════════════════════════════════════╝[/bold blue]
""".format(version=__version__)
    console.print(banner)


@click.group()
@click.version_option(version=__version__)
def main():
    """Code DNA - Programming Language Analysis Platform."""
    pass


@main.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--language", "-l", default=None, help="Programming language (auto-detected if not specified)")
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
@click.option("--verbose", "-v", is_flag=True, help="Show detailed metrics")
def analyze(path: str, language: Optional[str], output_json: bool, verbose: bool):
    """Analyze a file or directory and generate fingerprint."""
    print_banner()

    path_obj = Path(path)

    try:
        from codedna.analysis import analyze_file, analyze_code
        from codedna.parsers import get_parser_for_file

        if path_obj.is_file():
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                progress.add_task("Analyzing...", total=None)
                fingerprint = analyze_file(path_obj)

            if output_json:
                console.print(fingerprint.to_json())
            else:
                _print_fingerprint(fingerprint, verbose)

        elif path_obj.is_dir():
            # Analyze directory
            files = list(path_obj.rglob("*.py"))
            if not files:
                console.print("[yellow]No Python files found in directory[/yellow]")
                return

            console.print(f"Found [bold]{len(files)}[/bold] Python files\n")

            fingerprints = []
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task("Analyzing files...", total=len(files))
                for file in files:
                    try:
                        fp = analyze_file(file)
                        fingerprints.append(fp)
                    except Exception as e:
                        console.print(f"[red]Error analyzing {file}: {e}[/red]")
                    progress.advance(task)

            _print_directory_summary(fingerprints, verbose)

    except ImportError as e:
        console.print(f"[red]Missing dependency: {e}[/red]")
        console.print("Install with: pip install tree-sitter tree-sitter-python")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@main.command()
@click.argument("path1", type=click.Path(exists=True))
@click.argument("path2", type=click.Path(exists=True))
def compare(path1: str, path2: str):
    """Compare two files and show similarity."""
    print_banner()

    try:
        from codedna.analysis import analyze_file
        from codedna.analysis.similarity import compare_fingerprints

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task("Analyzing files...", total=None)
            fp1 = analyze_file(path1)
            fp2 = analyze_file(path2)

        result = compare_fingerprints(fp1, fp2)

        # Print comparison results
        console.print()
        console.print(Panel(
            f"[bold]Similarity Score: [green]{result.cosine_similarity:.1%}[/green][/bold]\n"
            f"Euclidean Distance: {result.euclidean_distance:.2f}",
            title="Comparison Results",
        ))

        # Top differences
        console.print("\n[bold]Top Feature Differences:[/bold]")
        table = Table(show_header=True)
        table.add_column("Feature", style="cyan")
        table.add_column("Difference", justify="right")

        for feature, diff in result.top_differences(10):
            color = "green" if abs(diff) < 0.1 else "yellow" if abs(diff) < 0.3 else "red"
            table.add_row(feature, f"[{color}]{diff:+.2f}[/{color}]")

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@main.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--threshold", "-t", default=2.0, help="Anomaly threshold (z-score)")
def anomalies(path: str, threshold: float):
    """Find files with unusual code patterns."""
    print_banner()

    try:
        from codedna.analysis import analyze_file
        from codedna.analysis.similarity import find_anomalies

        path_obj = Path(path)
        files = list(path_obj.rglob("*.py")) if path_obj.is_dir() else [path_obj]

        if not files:
            console.print("[yellow]No Python files found[/yellow]")
            return

        console.print(f"Analyzing [bold]{len(files)}[/bold] files for anomalies...\n")

        fingerprints = []
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Analyzing...", total=len(files))
            for file in files:
                try:
                    fp = analyze_file(file)
                    fingerprints.append(fp)
                except Exception:
                    pass
                progress.advance(task)

        if len(fingerprints) < 3:
            console.print("[yellow]Need at least 3 files for anomaly detection[/yellow]")
            return

        anomalies_found = find_anomalies(fingerprints, threshold)

        if not anomalies_found:
            console.print("[green]No anomalies detected![/green]")
        else:
            console.print(f"\n[bold red]Found {len(anomalies_found)} anomalies:[/bold red]\n")
            table = Table(show_header=True)
            table.add_column("File", style="cyan")
            table.add_column("Anomaly Score", justify="right")
            table.add_column("Status")

            for fp, score in anomalies_found:
                status = "[red]High[/red]" if score > 3 else "[yellow]Moderate[/yellow]"
                table.add_row(
                    fp.file_path or "<unknown>",
                    f"{score:.2f}",
                    status,
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@main.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--api-key", envvar="ANTHROPIC_API_KEY", help="Anthropic API key")
def insights(path: str, api_key: Optional[str]):
    """Get AI-powered insights about code."""
    print_banner()

    if not api_key:
        console.print("[yellow]Note: Set ANTHROPIC_API_KEY for AI insights[/yellow]")
        console.print("Falling back to basic analysis...\n")

    try:
        from codedna.analysis import analyze_file
        from codedna.ai import generate_insights

        path_obj = Path(path)

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task("Analyzing code...", total=None)
            fingerprint = analyze_file(path_obj)
            source_code = path_obj.read_text(encoding="utf-8")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task("Generating insights...", total=None)
            code_insights = generate_insights(fingerprint, source_code, api_key)

        # Print insights
        console.print()
        console.print(Panel(code_insights.summary, title="Summary", border_style="blue"))

        if code_insights.style_analysis:
            console.print(Panel(
                code_insights.style_analysis,
                title="Style Analysis",
                border_style="cyan",
            ))

        if code_insights.complexity_analysis:
            console.print(Panel(
                code_insights.complexity_analysis,
                title="Complexity Analysis",
                border_style="magenta",
            ))

        if code_insights.recommendations:
            console.print("\n[bold]Recommendations:[/bold]")
            for i, rec in enumerate(code_insights.recommendations, 1):
                console.print(f"  {i}. {rec}")

        if code_insights.patterns_detected:
            console.print("\n[bold]Patterns Detected:[/bold]")
            for pattern in code_insights.patterns_detected:
                console.print(f"  • {pattern}")

        if code_insights.potential_issues:
            console.print("\n[bold yellow]Potential Issues:[/bold yellow]")
            for issue in code_insights.potential_issues:
                console.print(f"  ⚠ {issue}")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


def _print_fingerprint(fingerprint, verbose: bool = False):
    """Print fingerprint details."""
    summary = fingerprint.summary()

    # Header
    console.print(Panel(
        f"[bold]{summary['file']}[/bold]\n"
        f"Language: {summary['language']} | Lines: {summary['lines']}",
        title="Code DNA Analysis",
        border_style="blue",
    ))

    # Structure
    if "structure" in summary:
        s = summary["structure"]
        table = Table(title="Structure", show_header=False, box=None)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right")
        table.add_row("Functions", str(s["functions"]))
        table.add_row("Classes", str(s["classes"]))
        table.add_row("Max Depth", str(s["max_depth"]))
        table.add_row("Control Flow Nodes", str(s["complexity_nodes"]))
        console.print(table)

    # Naming
    if "naming" in summary:
        n = summary["naming"]
        table = Table(title="Naming", show_header=False, box=None)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right")
        table.add_row("Style", n["style"])
        table.add_row("Consistency", n["consistency"])
        table.add_row("Avg Length", n["avg_length"])
        console.print(table)

    # Complexity
    if "complexity" in summary:
        c = summary["complexity"]
        grade_color = {"A": "green", "B": "green", "C": "yellow", "D": "red", "F": "red"}
        color = grade_color.get(c["grade"], "white")

        table = Table(title="Complexity", show_header=False, box=None)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right")
        table.add_row("Cyclomatic (avg)", c["cyclomatic_avg"])
        table.add_row("Cognitive (avg)", c["cognitive_avg"])
        table.add_row("Maintainability", c["maintainability"])
        table.add_row("Grade", f"[{color}]{c['grade']}[/{color}]")
        console.print(table)

    # Style
    if "style" in summary:
        st = summary["style"]
        table = Table(title="Style", show_header=False, box=None)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right")
        table.add_row("Avg Line Length", st["avg_line_length"])
        table.add_row("Type Hints", "Yes" if st["uses_type_hints"] else "No")
        table.add_row("Docstring Coverage", st["docstring_coverage"])
        console.print(table)

    if verbose and fingerprint.complexity:
        # Per-function breakdown
        if fingerprint.complexity.function_complexities:
            console.print("\n[bold]Function Complexity Breakdown:[/bold]")
            table = Table(show_header=True)
            table.add_column("Function", style="cyan")
            table.add_column("Lines", justify="right")
            table.add_column("Cyclomatic", justify="right")
            table.add_column("Cognitive", justify="right")

            for fc in sorted(
                fingerprint.complexity.function_complexities,
                key=lambda x: x.cyclomatic,
                reverse=True,
            )[:10]:
                cyc_color = "green" if fc.cyclomatic <= 5 else "yellow" if fc.cyclomatic <= 10 else "red"
                table.add_row(
                    fc.name,
                    str(fc.line_count),
                    f"[{cyc_color}]{fc.cyclomatic}[/{cyc_color}]",
                    str(fc.cognitive),
                )

            console.print(table)


def _print_directory_summary(fingerprints, verbose: bool = False):
    """Print summary for a directory analysis."""
    if not fingerprints:
        console.print("[yellow]No files analyzed[/yellow]")
        return

    total_lines = sum(fp.line_count for fp in fingerprints)
    total_functions = sum(
        fp.structural.function_count for fp in fingerprints if fp.structural
    )
    total_classes = sum(
        fp.structural.class_count for fp in fingerprints if fp.structural
    )

    avg_maintainability = sum(
        fp.complexity.maintainability_index
        for fp in fingerprints
        if fp.complexity
    ) / len([fp for fp in fingerprints if fp.complexity])

    console.print(Panel(
        f"[bold]Files Analyzed:[/bold] {len(fingerprints)}\n"
        f"[bold]Total Lines:[/bold] {total_lines:,}\n"
        f"[bold]Total Functions:[/bold] {total_functions}\n"
        f"[bold]Total Classes:[/bold] {total_classes}\n"
        f"[bold]Avg Maintainability:[/bold] {avg_maintainability:.0f}/100",
        title="Directory Summary",
        border_style="blue",
    ))

    # Show files with lowest maintainability
    sorted_fps = sorted(
        [fp for fp in fingerprints if fp.complexity],
        key=lambda x: x.complexity.maintainability_index,
    )

    if sorted_fps:
        console.print("\n[bold]Files Needing Attention:[/bold]")
        table = Table(show_header=True)
        table.add_column("File", style="cyan")
        table.add_column("Maintainability", justify="right")
        table.add_column("Complexity", justify="right")

        for fp in sorted_fps[:5]:
            mi = fp.complexity.maintainability_index
            mi_color = "green" if mi >= 60 else "yellow" if mi >= 40 else "red"
            table.add_row(
                Path(fp.file_path).name if fp.file_path else "<unknown>",
                f"[{mi_color}]{mi:.0f}[/{mi_color}]",
                f"{fp.complexity.avg_cyclomatic:.1f}",
            )

        console.print(table)


if __name__ == "__main__":
    main()
