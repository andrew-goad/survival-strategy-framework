"""Refresh the two offline HTML reading guides from their canonical Markdown with Pandoc."""
import os
from pathlib import Path
from portfolio_shell import apply_shell
import subprocess

ROOT = Path(__file__).resolve().parents[1]
GUIDES = {
    "RUNBOOK.md": ("Run the Survival Strategy Framework", "docs/showcase/index.html", "Framework home"),
    "labs/abs_challenges/forecast_study/DATA_ACCESS.md": (
        "Data behind Pittsburgh’s last challenge", "docs/showcase/abs-replay.html", "Play the Pittsburgh replay"
    ),
}

def render():
    for name, (title, back, label) in GUIDES.items():
        source = ROOT / name
        body = subprocess.check_output(
            ["pandoc", "--from=gfm", "--to=html5", "--wrap=none", "--no-highlight", str(source)],
            text=True, encoding="utf-8",
        )
        rel = lambda path: Path(os.path.relpath(ROOT / path, source.parent)).as_posix()
        stylesheet = rel("docs/showcase/reading-guide.css")
        page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Andrew R. Goad</title><link rel="stylesheet" href="{stylesheet}"></head>
<body><header><nav aria-label="Study navigation"><a href="{rel(back)}">{label}</a><a href="https://andrew-goad.github.io/">All six portfolios</a></nav></header>
<main>{body}</main><footer><a href="{source.name}" download>Download the Markdown guide</a></footer></body></html>
'''
        source.with_suffix(".html").write_text(apply_shell(page, source.with_suffix(".html").relative_to(ROOT).as_posix()), encoding="utf-8")
if __name__ == "__main__":
    render()
