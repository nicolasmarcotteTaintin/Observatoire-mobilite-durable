#!/usr/bin/env python3
"""Graph excess deaths by estimated hood-height class.

Reference class: < 75 cm. Expected deaths are computed by applying the fatal
share of the reference class to the number of severe/fatal crashes in each
height class.
"""

from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "data/processed/resume_hauteur_capot_estimee.csv"
OUT_CSV = ROOT / "data/processed/exces_morts_hauteur_capot_estimee.csv"
OUT_SVG = ROOT / "output images/hood_height_safety/06_exces_morts_vs_reference_bas.svg"


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def svg_bar_chart(rows: list[dict[str, object]]) -> None:
    width, height = 1000, 620
    left, right, top, bottom = 95, 35, 78, 118
    plot_w = width - left - right
    plot_h = height - top - bottom
    labels = [str(r["classe_hauteur_capot_estimee"]) for r in rows]
    values = [float(r["exces_morts_observes_vs_attendus"]) for r in rows]
    vmax = max(abs(v) for v in values) * 1.25 or 1
    zero_y = top + plot_h / 2

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbfb"/>',
        f'<text x="{left}" y="38" font-family="Arial" font-size="23" font-weight="700" fill="#1b1b1b">Excès de morts par hauteur de capot estimée</text>',
        f'<text x="{left}" y="62" font-family="Arial" font-size="14" fill="#555">Référence: taux mortel de la classe &lt; 75 cm</text>',
        f'<text x="24" y="{top + plot_h / 2}" transform="rotate(-90 24 {top + plot_h / 2})" font-family="Arial" font-size="14" fill="#444">Morts observés - morts attendus</text>',
        f'<line x1="{left}" y1="{zero_y:.1f}" x2="{left + plot_w}" y2="{zero_y:.1f}" stroke="#333"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" stroke="#333"/>',
    ]
    for i in range(-2, 3):
        value = vmax * i / 2
        y = zero_y - (value / vmax) * (plot_h / 2)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="#e5e5e5"/>')
        parts.append(f'<text x="{left - 9}" y="{y + 4:.1f}" text-anchor="end" font-family="Arial" font-size="12" fill="#555">{value:.0f}</text>')

    bar_w = plot_w / max(len(labels), 1) * 0.55
    for i, (label, value) in enumerate(zip(labels, values)):
        x = left + plot_w * (i + 0.5) / len(labels) - bar_w / 2
        h = abs(value) / vmax * (plot_h / 2)
        y = zero_y - h if value >= 0 else zero_y
        fill = "#9d3f3f" if value > 0 else "#315f72"
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="{fill}"/>')
        label_y = y - 8 if value >= 0 else y + h + 18
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{label_y:.1f}" text-anchor="middle" font-family="Arial" font-size="13" fill="#222">{value:+.1f}</text>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{top + plot_h + 30}" text-anchor="middle" font-family="Arial" font-size="13" fill="#333">{label}</text>')
    parts.append("</svg>")
    OUT_SVG.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    with SUMMARY.open(newline="", encoding="utf-8") as f:
        source_rows = list(csv.DictReader(f))

    ref = next(r for r in source_rows if r["bucket_capot_estime"] == "< 75 cm")
    ref_rate = int(ref["mortels"]) / int(ref["accidents_apparies"])

    rows = []
    for row in source_rows:
        crashes = int(row["accidents_apparies"])
        observed = int(row["mortels"])
        expected = crashes * ref_rate
        rows.append(
            {
                "classe_hauteur_capot_estimee": row["bucket_capot_estime"],
                "accidents_apparies": crashes,
                "morts_observes": observed,
                "morts_attendus_si_taux_ref_bas": round(expected, 2),
                "exces_morts_observes_vs_attendus": round(observed - expected, 2),
                "taux_mortel_pct": row["part_mortelle_pct"],
                "taux_reference_pct": round(ref_rate * 100, 2),
            }
        )

    write_csv(OUT_CSV, rows)
    svg_bar_chart(rows)
    print(f"CSV: {OUT_CSV}")
    print(f"Graphique: {OUT_SVG}")
    for row in rows:
        print(
            row["classe_hauteur_capot_estimee"],
            row["morts_observes"],
            row["morts_attendus_si_taux_ref_bas"],
            row["exces_morts_observes_vs_attendus"],
        )


if __name__ == "__main__":
    main()
