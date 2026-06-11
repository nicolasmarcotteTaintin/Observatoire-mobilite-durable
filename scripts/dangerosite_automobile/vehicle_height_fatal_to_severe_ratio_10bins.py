#!/usr/bin/env python3
"""Graph fatal/severe crash ratio by total vehicle height, 10 categories."""

from __future__ import annotations

import csv
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ENRICHED = ROOT / "data/processed/accidents_2012-2022_hauteur_capot_estimee.csv"
OUT_DIR = ROOT / "output images/vehicle_height_safety"
OUT_CSV = ROOT / "data/processed/ratio_mortels_graves_hauteur_vehicule_10_categories.csv"
OUT_SVG = OUT_DIR / "04_ratio_mortels_graves_par_hauteur_vehicule_10_categories.svg"

LIGHT_ACCIDENT_TYPES = {
    "Automobile",
    "VUS",
    "Camionnette",
    "Fourgonnette",
    "Véhicule léger non précisé",
}

HEIGHT_BUCKETS_CM = [
    (0, 140, "< 140 cm"),
    (140, 145, "140-144 cm"),
    (145, 150, "145-149 cm"),
    (150, 155, "150-154 cm"),
    (155, 160, "155-159 cm"),
    (160, 165, "160-164 cm"),
    (165, 170, "165-169 cm"),
    (170, 175, "170-174 cm"),
    (175, 180, "175-179 cm"),
    (180, 999, ">= 180 cm"),
]


def bucket_vehicle_height(height_cm: float) -> str:
    for low, high, label in HEIGHT_BUCKETS_CM:
        if low <= height_cm < high:
            return label
    return "Non apparié"


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def svg_bar_chart(rows: list[dict[str, object]]) -> None:
    width, height = 1000, 1000
    left, right, top, bottom = 100, 35, 78, 145
    plot_w = width - left - right
    plot_h = height - top - bottom
    labels = [str(r["classe_hauteur_vehicule"]) for r in rows]
    values = [float(r["ratio_mortels_graves"]) for r in rows]
    vmax = max(values) * 1.25 if values else 1
    max_value = max(values) if values else 0

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbfb"/>',
        f'<text x="{left}" y="38" font-family="Arial" font-size="23" font-weight="700" fill="#1b1b1b">Ratio mortels / graves par hauteur du véhicule</text>',
        f'<text x="{left}" y="62" font-family="Arial" font-size="14" fill="#555">10 catégories de hauteur totale, accidents graves et mortels appariés</text>',
        f'<text x="26" y="{top + plot_h / 2}" transform="rotate(-90 26 {top + plot_h / 2})" font-family="Arial" font-size="14" fill="#444">Mortels / Graves</text>',
        f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" stroke="#333"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" stroke="#333"/>',
    ]
    for i in range(6):
        y = top + plot_h - plot_h * i / 5
        val = vmax * i / 5
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="#e5e5e5"/>')
        parts.append(f'<text x="{left - 9}" y="{y + 4:.1f}" text-anchor="end" font-family="Arial" font-size="12" fill="#555">{val:.2f}</text>')

    bar_w = plot_w / max(len(labels), 1) * 0.58
    for i, (label, value) in enumerate(zip(labels, values)):
        x = left + plot_w * (i + 0.5) / len(labels) - bar_w / 2
        h = value / vmax * plot_h
        y = top + plot_h - h
        fill = "#9d3f3f" if value == max_value else "#315f72"
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="{fill}"/>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-family="Arial" font-size="11" fill="#222">{value:.3f}</text>')
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{top + plot_h + 34}" text-anchor="middle" '
            f'font-family="Arial" font-size="11" fill="#333" transform="rotate(-35 {x + bar_w / 2:.1f} {top + plot_h + 34})">{escape(label)}</text>'
        )
    parts.append("</svg>")
    OUT_SVG.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    counts = {label: {"graves": 0, "mortels": 0} for _, _, label in HEIGHT_BUCKETS_CM}

    with ENRICHED.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["Type de véhicule"] not in LIGHT_ACCIDENT_TYPES:
                continue
            if not row["hauteur_vehicule_mm"]:
                continue
            label = bucket_vehicle_height(float(row["hauteur_vehicule_mm"]) / 10)
            if label not in counts:
                continue
            if row["Nature des dommages"] == "Mortels":
                counts[label]["mortels"] += 1
            elif row["Nature des dommages"] == "Graves":
                counts[label]["graves"] += 1

    rows = []
    for _, _, label in HEIGHT_BUCKETS_CM:
        graves = counts[label]["graves"]
        mortels = counts[label]["mortels"]
        ratio = mortels / graves if graves else 0
        rows.append(
            {
                "classe_hauteur_vehicule": label,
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
