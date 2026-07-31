"""Dependency-free, deterministic SVG charts for aggregate outputs."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from html import escape
from pathlib import Path
from typing import Callable


def _horizontal_bars(
    rows: Iterable[Mapping[str, object]],
    *,
    label_key: str,
    value_key: str,
    title: str,
    subtitle: str,
    value_format: Callable[[float], str],
    color: str,
) -> str:
    data = [(str(row[label_key]), float(row[value_key])) for row in rows]
    data.sort(key=lambda item: (-item[1], item[0]))
    width = 920
    left = 190
    right = 115
    top = 118
    row_height = 58
    bottom = 72
    height = top + max(len(data), 1) * row_height + bottom
    plot_width = width - left - right
    max_value = max((value for _, value in data), default=1.0)
    scale_max = max_value * 1.12 if max_value > 0 else 1.0

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(subtitle)} Horizontal bars begin at zero.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{width / 2:.0f}" y="38" text-anchor="middle" font-family="Arial, sans-serif" font-size="25" font-weight="700" fill="#17324d">{escape(title)}</text>',
        f'<text x="{width / 2:.0f}" y="69" text-anchor="middle" font-family="Arial, sans-serif" font-size="14" fill="#596675">{escape(subtitle)}</text>',
        f'<line x1="{left}" y1="{top - 14}" x2="{left}" y2="{height - bottom + 8}" stroke="#8a96a3" stroke-width="1"/>',
    ]

    for index, (label, value) in enumerate(data):
        y = top + index * row_height
        bar_width = (value / scale_max) * plot_width
        parts.extend(
            [
                f'<text x="{left - 12}" y="{y + 20}" text-anchor="end" font-family="Arial, sans-serif" font-size="15" fill="#26313d">{escape(label)}</text>',
                f'<rect x="{left}" y="{y}" width="{bar_width:.2f}" height="28" rx="4" fill="{color}"/>',
                f'<text x="{left + bar_width + 9:.2f}" y="{y + 20}" font-family="Arial, sans-serif" font-size="14" fill="#26313d">{escape(value_format(value))}</text>',
            ]
        )

    parts.extend(
        [
            f'<text x="{left}" y="{height - 24}" font-family="Arial, sans-serif" font-size="12" fill="#596675">Scale starts at zero; values are inspection-event aggregates.</text>',
            "</svg>",
        ]
    )
    return "\n".join(parts) + "\n"


def write_borough_charts(
    rows: list[dict[str, object]], output_dir: Path, *, scope: str
) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    avg_path = output_dir / "average_score_by_borough.svg"
    avg_path.write_text(
        _horizontal_bars(
            rows,
            label_key="borough",
            value_key="average_score",
            title="Average inspection score by borough",
            subtitle=f"{scope}; descriptive association, lower scores are better",
            value_format=lambda value: f"{value:.2f}",
            color="#2e74b5",
        ),
        encoding="utf-8",
    )

    risk_path = output_dir / "score_28_plus_share_by_borough.svg"
    risk_path.write_text(
        _horizontal_bars(
            rows,
            label_key="borough",
            value_key="score_28_plus_rate",
            title="Share of inspection events scoring 28 or higher",
            subtitle=f"{scope}; descriptive association, not a restaurant forecast",
            value_format=lambda value: f"{value * 100:.2f}%",
            color="#b4473f",
        ),
        encoding="utf-8",
    )
    return [avg_path, risk_path]
