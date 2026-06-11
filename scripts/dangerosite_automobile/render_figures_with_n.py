#!/usr/bin/env python3
"""Render automobile danger charts with category sample sizes."""

from __future__ import annotations

import csv
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/dangerosite_automobile"
ASSETS = ROOT / "assets/dangerosite_automobile"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fmt_n(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def render_bar_chart(
    path: Path,
    *,
    title: str,
    subtitle: str,
    y_label: str,
    labels: list[str],
    values: list[float],
    ns: list[int],
    height: int,
    highlight: str | None = None,
    highlight_max: bool = False,
) -> None:
    width = 1000
    left, right, top, bottom = 95, 35, 78 if height == 1000 else 70, 138 if height == 1000 else 120
    plot_w = width - left - right
    plot_h = height - top - bottom
    vmax = (max(values) if values else 1) * 1.25
    max_value = max(values) if values else 0
    label_y = top + plot_h + (28 if height == 1000 else 26)
    n_y = label_y + 22

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbfb"/>',
        f'<text x="{left}" y="38" font-family="Arial" font-size="23" font-weight="700" fill="#1b1b1b">{escape(title)}</text>',
        f'<text x="{left}" y="62" font-family="Arial" font-size="14" fill="#555">{escape(subtitle)}</text>',
        f'<text x="24" y="{top + plot_h / 2}" transform="rotate(-90 24 {top + plot_h / 2})" font-family="Arial" font-size="14" fill="#444">{escape(y_label)}</text>',
        f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" stroke="#333"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" stroke="#333"/>',
    ]

    for i in range(6):
        y = top + plot_h - plot_h * i / 5
        val = vmax * i / 5
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="#e5e5e5"/>')
        parts.append(f'<text x="{left - 9}" y="{y + 4:.1f}" text-anchor="end" font-family="Arial" font-size="12" fill="#555">{val:.2f}</text>')

    bar_w = plot_w / max(len(labels), 1) * (0.55 if len(labels) >= 5 else 0.48)
    for i, (label, value, n) in enumerate(zip(labels, values, ns)):
        x = left + plot_w * (i + 0.5) / len(labels) - bar_w / 2
        h = plot_h * value / vmax if vmax else 0
        y = top + plot_h - h
        is_highlight = label == highlight or (highlight_max and value == max_value)
        fill = "#9d3f3f" if is_highlight else "#315f72"
        value_text = f"{value:.3f}" if height == 1000 else f"{value:.2f}"
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="{fill}"/>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-family="Arial" font-size="13" fill="#222">{value_text}</text>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{label_y}" text-anchor="middle" font-family="Arial" font-size="13" fill="#333">{escape(label)}</text>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{n_y}" text-anchor="middle" font-family="Arial" font-size="12" fill="#666">n = {fmt_n(n)}</text>')

    parts.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts), encoding="utf-8")


def render_hood_ratio() -> None:
    rows = read_rows(DATA / "ratio_mortels_graves_hauteur_capot_estimee.csv")
    render_bar_chart(
        ASSETS / "hood_height_safety/07_ratio_mortels_graves_par_hauteur_capot.svg",
        title="Ratio mortels / graves par hauteur de capot estimee",
        subtitle="Mesure de letalite conditionnelle parmi les accidents graves et mortels apparies",
        y_label="Mortels / Graves",
        labels=[row["classe_hauteur_capot_estimee"] for row in rows],
        values=[float(row["ratio_mortels_graves"]) for row in rows],
        ns=[int(row["graves"]) + int(row["mortels"]) for row in rows],
        height=1000,
        highlight=">= 105 cm",
    )


def render_vehicle_ratio_3bins() -> None:
    rows = read_rows(DATA / "ratio_mortels_graves_hauteur_vehicule_3_categories.csv")
    render_bar_chart(
        ASSETS / "vehicle_height_safety/05_ratio_mortels_graves_par_hauteur_vehicule_3_categories.svg",
        title="Ratio mortels / graves par hauteur du vehicule",
        subtitle="3 categories de hauteur totale, accidents graves et mortels apparies",
        y_label="Mortels / Graves",
        labels=[row["classe_hauteur_vehicule"] for row in rows],
        values=[float(row["ratio_mortels_graves"]) for row in rows],
        ns=[int(row["graves"]) + int(row["mortels"]) for row in rows],
        height=1000,
        highlight_max=True,
    )


def render_hood_accident_vs_fleet() -> None:
    rows = read_rows(DATA / "comparaison_hauteur_capot_parc_AU_accidents_2012-2022.csv")
    render_bar_chart(
        ASSETS / "hood_height_safety/04_ratio_accidents_vs_parc_par_hauteur_capot.svg",
        title="Surrepresentation accidents vs parc par hauteur estimee",
        subtitle="n = accidents AU apparies par categorie",
        y_label="Ratio part accidents / part parc",
        labels=[row["classe_hauteur_capot_estimee"] for row in rows],
        values=[float(row["ratio_accidents_vs_parc"]) for row in rows],
        ns=[int(row["accidents_AU_apparies"]) for row in rows],
        height=600,
        highlight_max=False,
    )


def render_vehicle_mortality_vs_fleet() -> None:
    rows = read_rows(DATA / "comparaison_mortalite_hauteur_vehicule_parc_AU_2012-2022.csv")
    render_bar_chart(
        ASSETS / "vehicle_height_safety/02_ratio_mortalite_vs_parc_par_hauteur_vehicule.svg",
        title="Surrepresentation mortalite vs parc par hauteur vehicule",
        subtitle="n = morts AU apparies par categorie",
        y_label="Ratio part morts / part parc",
        labels=[row["classe_hauteur_vehicule"] for row in rows],
        values=[float(row["ratio_morts_vs_parc"]) for row in rows],
        ns=[int(row["morts_AU_apparies"]) for row in rows],
        height=600,
        highlight=">= 180 cm",
    )


def main() -> None:
    render_hood_ratio()
    render_vehicle_ratio_3bins()
    render_hood_accident_vs_fleet()
    render_vehicle_mortality_vs_fleet()


if __name__ == "__main__":
    main()
