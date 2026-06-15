#!/usr/bin/env python3
"""Lethalite des collisions par hauteur de vehicule, separee pieton vs cycliste.

Le jeu enrichi SAAQ ne contient que des usagers vulnerables (pietons et
cyclistes) blesses gravement ou tues. La page automobile publie deja le ratio
mortels/graves par hauteur en *agregeant* les deux. Ce script desagrege par type
d'usager: le gradient est lisse et monotone pour les pietons, mais surtout
concentre sur les vehicules les plus hauts pour les cyclistes.

Sorties:
  - data/processed/dangerosite_automobile/ratio_mortels_graves_hauteur_vehicule_par_usager.csv
  - data/processed/dangerosite_automobile/ratio_mortels_graves_hauteur_capot_par_usager.csv
  - assets/dangerosite_automobile/pieton_cycliste_hauteur/01_ratio_mortels_graves_hauteur_vehicule_par_usager.svg
  - assets/dangerosite_automobile/pieton_cycliste_hauteur/02_ratio_mortels_graves_hauteur_capot_par_usager.svg
"""

from __future__ import annotations

import csv
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/dangerosite_automobile"
ASSETS = ROOT / "assets/dangerosite_automobile/pieton_cycliste_hauteur"

# Le CSV enrichi vit dans le depot d'analyse SAAQ, pas dans ce depot de site.
ENRICHED_CANDIDATES = [
    ROOT.parent / "SAAQ_accidents/data/processed/accidents_2012-2022_hauteur_capot_estimee.csv",
    Path("/Volumes/Extreme SSD/github_external/SAAQ_accidents/data/processed/accidents_2012-2022_hauteur_capot_estimee.csv"),
    ROOT / "data/processed/accidents_2012-2022_hauteur_capot_estimee.csv",
]

LIGHT_ACCIDENT_TYPES = {
    "Automobile",
    "VUS",
    "Camionnette",
    "Fourgonnette",
    "Véhicule léger non précisé",
}

USERS = ["Piéton", "Cycliste"]
VEH_ORDER = ["< 160 cm", "160-179 cm", ">= 180 cm"]
HOOD_ORDER = ["< 75 cm", "75-84 cm", "85-94 cm", "95-104 cm", ">= 105 cm"]

# couleurs reprises du reste de la page automobile
COLORS = {"Piéton": "#9d3f3f", "Cycliste": "#315f72"}


def find_enriched() -> Path:
    for path in ENRICHED_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError(
        "CSV enrichi introuvable. Cherche: "
        + " | ".join(str(p) for p in ENRICHED_CANDIDATES)
    )


def vehicle_bin(cm: float) -> str:
    if cm < 160:
        return "< 160 cm"
    if cm < 180:
        return "160-179 cm"
    return ">= 180 cm"


def collect(path: Path) -> dict[str, dict[str, dict[str, dict[str, int]]]]:
    """user -> {"vehicle"|"hood"} -> classe -> {"graves","mortels"}."""
    out = {
        u: {
            "vehicle": {k: {"graves": 0, "mortels": 0} for k in VEH_ORDER},
            "hood": {k: {"graves": 0, "mortels": 0} for k in HOOD_ORDER},
        }
        for u in USERS
    }
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            user = row["Type d'usager"]
            if user not in out:
                continue
            if row["Type de véhicule"] not in LIGHT_ACCIDENT_TYPES:
                continue
            nature = row["Nature des dommages"]
            if nature == "Mortels":
                key = "mortels"
            elif nature == "Graves":
                key = "graves"
            else:
                continue
            if row["hauteur_vehicule_mm"]:
                vb = vehicle_bin(float(row["hauteur_vehicule_mm"]) / 10)
                out[user]["vehicle"][vb][key] += 1
            hood = row["bucket_capot_estime"]
            if hood in out[user]["hood"]:
                out[user]["hood"][hood][key] += 1
    return out


def to_rows(counts, dim, order, classe_field):
    rows = []
    for user in USERS:
        for classe in order:
            c = counts[user][dim][classe]
            graves, mortels = c["graves"], c["mortels"]
            ratio = mortels / graves if graves else 0.0
            rows.append(
                {
                    "type_usager": user,
                    classe_field: classe,
                    "graves": graves,
                    "mortels": mortels,
                    "ratio_mortels_graves": round(ratio, 4),
                    "mortels_par_100_graves": round(ratio * 100, 2),
                }
            )
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def fmt_n(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def render_grouped_bar(
    path: Path,
    *,
    title: str,
    subtitle: str,
    labels: list[str],
    series: dict[str, list[float]],
    ns: dict[str, list[int]],
) -> None:
    """Barres groupees: une couleur par type d'usager, n sous chaque barre."""
    width, height = 1000, 760
    left, right, top, bottom = 95, 35, 92, 132
    plot_w = width - left - right
    plot_h = height - top - bottom
    all_values = [v for vals in series.values() for v in vals]
    vmax = (max(all_values) if all_values else 1) * 1.25
    label_y = top + plot_h + 28
    n_y = label_y + 20

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbfb"/>',
        f'<text x="{left}" y="38" font-family="Arial" font-size="23" font-weight="700" fill="#1b1b1b">{escape(title)}</text>',
        f'<text x="{left}" y="62" font-family="Arial" font-size="14" fill="#555">{escape(subtitle)}</text>',
        f'<text x="24" y="{top + plot_h / 2}" transform="rotate(-90 24 {top + plot_h / 2})" font-family="Arial" font-size="14" fill="#444">Mortels / 100 graves</text>',
        f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" stroke="#333"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" stroke="#333"/>',
    ]

    for i in range(6):
        y = top + plot_h - plot_h * i / 5
        val = vmax * i / 5
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="#e5e5e5"/>')
        parts.append(f'<text x="{left - 9}" y="{y + 4:.1f}" text-anchor="end" font-family="Arial" font-size="12" fill="#555">{val:.0f}</text>')

    users = list(series.keys())
    n_groups = len(labels)
    group_w = plot_w / max(n_groups, 1)
    bar_w = group_w * 0.32
    gap = group_w * 0.06
    block_w = len(users) * bar_w + (len(users) - 1) * gap

    for gi, label in enumerate(labels):
        group_cx = left + group_w * (gi + 0.5)
        block_x0 = group_cx - block_w / 2
        for ui, user in enumerate(users):
            value = series[user][gi]
            n = ns[user][gi]
            x = block_x0 + ui * (bar_w + gap)
            h = plot_h * value / vmax if vmax else 0
            y = top + plot_h - h
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="{COLORS[user]}"/>')
            parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 7:.1f}" text-anchor="middle" font-family="Arial" font-size="13" fill="#222">{value:.1f}</text>')
            parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{n_y}" text-anchor="middle" font-family="Arial" font-size="11" fill="#777">n = {fmt_n(n)}</text>')
        parts.append(f'<text x="{group_cx:.1f}" y="{label_y}" text-anchor="middle" font-family="Arial" font-size="13" fill="#333">{escape(label)}</text>')

    # legende
    lx, ly = left, height - 30
    for ui, user in enumerate(users):
        ex = lx + ui * 170
        parts.append(f'<rect x="{ex}" y="{ly - 11}" width="14" height="14" fill="{COLORS[user]}"/>')
        parts.append(f'<text x="{ex + 20}" y="{ly}" font-family="Arial" font-size="13" fill="#333">{escape(user)}</text>')

    parts.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts), encoding="utf-8")


def series_from(counts, dim, order):
    series, ns = {}, {}
    for user in USERS:
        vals, counts_n = [], []
        for classe in order:
            c = counts[user][dim][classe]
            graves, mortels = c["graves"], c["mortels"]
            vals.append((mortels / graves * 100) if graves else 0.0)
            counts_n.append(graves + mortels)
        series[user] = vals
        ns[user] = counts_n
    return series, ns


def main() -> None:
    enriched = find_enriched()
    counts = collect(enriched)

    write_csv(
        DATA / "ratio_mortels_graves_hauteur_vehicule_par_usager.csv",
        to_rows(counts, "vehicle", VEH_ORDER, "classe_hauteur_vehicule"),
    )
    write_csv(
        DATA / "ratio_mortels_graves_hauteur_capot_par_usager.csv",
        to_rows(counts, "hood", HOOD_ORDER, "classe_hauteur_capot_estimee"),
    )

    veh_series, veh_ns = series_from(counts, "vehicle", VEH_ORDER)
    render_grouped_bar(
        ASSETS / "01_ratio_mortels_graves_hauteur_vehicule_par_usager.svg",
        title="Letalite pour les pietons et cyclistes selon la hauteur du vehicule",
        subtitle="Morts pour 100 blesses graves, collisions SAAQ 2012-2022 (vehicules legers)",
        labels=VEH_ORDER,
        series=veh_series,
        ns=veh_ns,
    )

    hood_series, hood_ns = series_from(counts, "hood", HOOD_ORDER)
    render_grouped_bar(
        ASSETS / "02_ratio_mortels_graves_hauteur_capot_par_usager.svg",
        title="Letalite pour les pietons et cyclistes selon la hauteur de capot",
        subtitle="Morts pour 100 blesses graves, collisions SAAQ 2012-2022 (vehicules legers)",
        labels=HOOD_ORDER,
        series=hood_series,
        ns=hood_ns,
    )

    print(f"Source: {enriched}")
    print(f"CSV: {DATA}")
    print(f"Figures: {ASSETS}")
    for user in USERS:
        print(f"\n[{user}] par hauteur du vehicule (morts/100 graves):")
        for classe, val, n in zip(VEH_ORDER, veh_series[user], veh_ns[user]):
            print(f"  {classe:12s} {val:5.1f}   (n={n})")


if __name__ == "__main__":
    main()
