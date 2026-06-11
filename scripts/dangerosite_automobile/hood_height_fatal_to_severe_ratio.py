#!/usr/bin/env python3
"""Graph fatal/severe crash ratio by estimated hood-height class."""

from __future__ import annotations

import csv
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "data/processed/resume_hauteur_capot_estimee.csv"
OUT_CSV = ROOT / "data/processed/ratio_mortels_graves_hauteur_capot_estimee.csv"
OUT_SVG = ROOT / "output images/hood_height_safety/07_ratio_mortels_graves_par_hauteur_capot.svg"


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def svg_bar_chart(rows: list[dict[str, object]]) -> None:
    width, height = 1000, 1000
    left, right, top, bottom = 95, 35, 78, 118
    plot_w = width - left - right
    plot_h = height - top - bottom
    labels = [str(r["classe_hauteur_capot_estimee"]) for r in rows]
    values = [float(r["ratio_mortels_graves"]) for r in rows]
    vmax = max(values) * 1.25 if values else 1

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbfb"/>',
        f'<text x="{left}" y="38" font-family="Arial" font-size="23" font-weight="700" fill="#1b1b1b">Ratio mortels / graves par hauteur de capot estimée</text>',
        f'<text x="{left}" y="62" font-family="Arial" font-size="14" fill="#555">Mesure de létalité conditionnelle parmi les accidents graves et mortels appariés</text>',
        f'<text x="24" y="{top + plot_h / 2}" transform="rotate(-90 24 {top + plot_h / 2})" font-family="Arial" font-size="14" fill="#444">Mortels / Graves</text>',
        f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" stroke="#333"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" stroke="#333"/>',
    ]
    for i in range(6):
        y = top + plot_h - plot_h * i / 5
        val = vmax * i / 5
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="#e5e5e5"/>')
        parts.append(f'<text x="{left - 9}" y="{y + 4:.1f}" text-anchor="end" font-family="Arial" font-size="12" fill="#555">{val:.2f}</text>')

    bar_w = plot_w / max(len(labels), 1) * 0.55
    for i, (label, value) in enumerate(zip(labels, values)):
        x = left + plot_w * (i + 0.5) / len(labels) - bar_w / 2
        h = value / vmax * plot_h
        y = top + plot_h - h
        fill = "#9d3f3f" if label == ">= 105 cm" else "#315f72"
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="{fill}"/>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-family="Arial" font-size="13" fill="#222">{value:.3f}</text>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{top + plot_h + 28}" text-anchor="middle" font-family="Arial" font-size="13" fill="#333">{escape(label)}</text>')
    parts.append("</svg>")
    OUT_SVG.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    rows = []
    with SUMMARY.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            graves = int(row["graves"])
            mortels = int(row["mortels"])
            ratio = mortels / graves if graves else 0
            rows.append(
                {
                    "classe_hauteur_capot_estimee": row["bucket_capot_estime"],
                    "graves": graves,
                    "mortels": mortels,
                    "ratio_mortels_graves": round(ratio, 4),
                    "mortels_par_100_graves": round(ratio * 100, 2),
                }
            )
    write_csv(OUT_CSV, rows)
    svg_bar_chart(rows)
    print(f"CSV: {OUT_CSV}")
    print(f"Graphique: {OUT_SVG}")
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()
