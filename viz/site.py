"""Fill the template and draw the hero strip."""
from __future__ import annotations

import html
import os
import re
from pathlib import Path

import pandas as pd

from . import config as C


def _bin_color(v: float) -> str:
    for edge, col in zip(C.PREV_BINS, C.PREV_COLORS):
        if v < edge:
            return col
    return C.PREV_COLORS[-1]


def hero_strip(sy: pd.DataFrame, y0: int, y1: int) -> str:
    """Show state obesity rates for the earliest and latest years. Each year has a row
    of squares, one per state and DC, sorted by obesity rate."""
    ob = sy[sy["measure"] == C.MEASURE_OB]
    size, gap, left, row_h = 12, 2, 44, 30
    n = len(C.STATES)
    width = left + n * (size + gap) + 8
    parts = [f'<svg class="hero-strip" viewBox="0 0 {width} {row_h * 2 + 6}" role="img" '
             f'aria-label="Each square is one state, colored by its adult obesity rate, in {y0} and {y1}.">']
    for i, yr in enumerate([y0, y1]):
        y = i * row_h + 4
        d = ob[ob["year"] == yr].sort_values("value")
        parts.append(f'<text x="0" y="{y + size - 2}" class="hs-year">{yr}</text>')
        for j, r in enumerate(d.itertuples(index=False)):
            x = left + j * (size + gap)
            parts.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2" fill="{_bin_color(r.value)}">'
                         f'<title>{html.escape(r.state)}: {r.value:.1f}%</title></rect>')
        for k in range(len(d), n):  # Add squares for states without estimates.
            x = left + k * (size + gap)
            parts.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2" fill="{C.NODATA}">'
                         f'<title>No estimate</title></rect>')
    parts.append("</svg>")
    return "".join(parts)


def legend_html() -> str:
    items = "".join(f'<span class="lg-item"><i style="background:{c}"></i>{html.escape(l)}</span>'
                    for c, l in zip(C.PREV_COLORS, C.PREV_LABELS))
    items += f'<span class="lg-item"><i style="background:{C.NODATA}"></i>No estimate</span>'
    return f'<div class="legend-row">{items}</div>'


PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")


def render(template: Path, out: Path, values: dict) -> None:
    text = template.read_text(encoding="utf-8")
    missing = sorted({m for m in PLACEHOLDER.findall(text) if m not in values})
    if missing:
        raise KeyError(f"Template placeholders without a value: {missing}")
    out.write_text(PLACEHOLDER.sub(lambda m: str(values[m.group(1)]), text), encoding="utf-8")


def repo_url() -> str:
    repo = os.environ.get("GITHUB_REPOSITORY")
    return f"https://github.com/{repo}" if repo else "https://github.com/"
