#!/usr/bin/env python3
"""Compare estimated hood-height classes in crashes vs the registered AU fleet."""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

from hood_height_public_safety import HEIGHT_BUCKETS, bucket, load_cardata, match_dimension
from classify_light_fleet_suv_auto import classify_from_height, rule_category


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
OUT_DIR = ROOT / "output images/hood_height_safety"
ACCIDENTS_ENRICHED = PROCESSED / "accidents_2012-2022_hauteur_capot_estimee.csv"
YEARS = list(range(2012, 2023))

LIGHT_ACCIDENT_TYPES = {
    "Automobile",
    "VUS",
    "Camionnette",
    "Fourgonnette",
    "Véhicule léger non précisé",
}

HOOD_RATIO_BY_CLASS = {
    "Automobile": 0.52,
    "VUS": 0.57,
    "Pickup": 0.61,
    "Fourgonnette": 0.59,
    "Inconnu": 0.55,
}


def pct(value: float) -> str:
    return f"{value * 100:.2f}"


def hood_ratio(make: str, model: str, height_mm: float | None) -> tuple[str, float]:
    category = rule_category(make, model)
    if not category:
        category = classify_from_height(height_mm)
    if not category:
        category = "Inconnu"
    return category, HOOD_RATIO_BY_CLASS.get(category, 0.55)


def read_fleet_counts_by_model() -> dict[int, Counter[tuple[str, str, str]]]:
    yearly: dict[int, Counter[tuple[str, str, str]]] = {}
    for year in YEARS:
        counts: Counter[tuple[str, str, str]] = Counter()
        path = RAW / f"Vehicule_En_Circulation_{year}.csv"
        with path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header = next(reader)
            typ_i = header.index("TYP_VEH_CATEG_USA")
            make_i = header.index("MARQ_VEH")
            model_i = header.index("MODEL_VEH")
            year_i = header.index("ANNEE_MOD")
            for row in reader:
                if len(row) <= year_i or row[typ_i] != "AU":
                    continue
                counts[(row[make_i], row[model_i], row[year_i])] += 1
        yearly[year] = counts
        print(f"{year}: {sum(counts.values()):,} vehicules AU agreges", flush=True)
    return yearly


def fleet_height_buckets() -> tuple[dict[int, Counter[str]], Counter[str]]:
    cache = PROCESSED / "parc_AU_hauteur_capot_estimee_2012-2022_annuel.csv"
    if cache.exists():
        yearly: dict[int, Counter[str]] = defaultdict(Counter)
        diagnostics: Counter[str] = Counter()
        with cache.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                yearly[int(row["annee"])][row["classe_hauteur_capot_estimee"]] = int(row["vehicules"])
        print(f"Cache charge: {cache}", flush=True)
        return dict(yearly), diagnostics

    cardata = load_cardata()
    model_counts = read_fleet_counts_by_model()
    match_cache: dict[tuple[str, str, str], tuple[str, str, str]] = {}
    yearly_buckets: dict[int, Counter[str]] = defaultdict(Counter)
    diagnostics: Counter[str] = Counter()

    for year in YEARS:
        for (make, model, model_year), count in model_counts[year].items():
            key = (make, model, model_year)
            if key not in match_cache:
                height_mm, _, _, score = match_dimension(cardata, make, model, model_year)
                if height_mm:
                    _, ratio = hood_ratio(make, model, height_mm)
                    hood_cm = height_mm / 10 * ratio
                    match_cache[key] = (bucket(hood_cm), "apparie", str(score))
                else:
                    match_cache[key] = ("Non apparié", "non_apparie", str(score))
            bucket_label, status, _ = match_cache[key]
            yearly_buckets[year][bucket_label] += count
            diagnostics[status] += count
        print(f"{year}: classes de hauteur calculees", flush=True)

    rows = []
    ordered = [b[2] for b in HEIGHT_BUCKETS] + ["Non apparié"]
    for year in YEARS:
        total = sum(yearly_buckets[year].values())
        for label in ordered:
            count = yearly_buckets[year].get(label, 0)
            rows.append(
                {
                    "annee": year,
                    "classe_hauteur_capot_estimee": label,
                    "vehicules": count,
                    "part_AU_pct": pct(count / total) if total else "0.00",
                }
            )
    write_csv(
        cache,
        ["annee", "classe_hauteur_capot_estimee", "vehicules", "part_AU_pct"],
        rows,
    )
    return dict(yearly_buckets), diagnostics


def accident_height_buckets() -> tuple[Counter[str], Counter[str]]:
    counts: Counter[str] = Counter()
    deaths: Counter[str] = Counter()
    with ACCIDENTS_ENRICHED.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["Type de véhicule"] not in LIGHT_ACCIDENT_TYPES:
                continue
            label = row["bucket_capot_estime"]
            if label == "Non apparié":
                continue
            counts[label] += 1
            if row["Nature des dommages"] == "Mortels":
                deaths[label] += 1
    return counts, deaths


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def svg_bar_chart(path: Path, title: str, labels: list[str], values: list[float], y_label: str) -> None:
    width, height = 1000, 600
    left, right, top, bottom = 95, 35, 70, 110
    plot_w = width - left - right
    plot_h = height - top - bottom
    vmax = (max(values) if values else 1) * 1.18
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbfb"/>',
        f'<text x="{left}" y="38" font-family="Arial" font-size="23" font-weight="700" fill="#1b1b1b">{title}</text>',
        f'<text x="24" y="{top + plot_h / 2}" transform="rotate(-90 24 {top + plot_h / 2})" font-family="Arial" font-size="14" fill="#444">{y_label}</text>',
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
        h = plot_h * value / vmax if vmax else 0
        y = top + plot_h - h
        fill = "#9d3f3f" if value > 1 else "#315f72"
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="{fill}"/>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-family="Arial" font-size="13" fill="#222">{value:.2f}</text>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{top + plot_h + 28}" text-anchor="middle" font-family="Arial" font-size="13" fill="#333">{label}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    fleet_yearly, diagnostics = fleet_height_buckets()
    accidents, deaths = accident_height_buckets()

    labels = [b[2] for b in HEIGHT_BUCKETS]
    fleet_totals = Counter()
    for counts in fleet_yearly.values():
        fleet_totals.update(counts)

    fleet_matched_total = sum(fleet_totals[label] for label in labels)
    accident_total = sum(accidents[label] for label in labels)

    rows = []
    for label in labels:
        fleet_vehicle_years = fleet_totals[label]
        fleet_avg = fleet_vehicle_years / len(YEARS)
        fleet_share = fleet_vehicle_years / fleet_matched_total if fleet_matched_total else 0
        accident_share = accidents[label] / accident_total if accident_total else 0
        ratio = accident_share / fleet_share if fleet_share else 0
        annual_rate = accidents[label] / fleet_vehicle_years * 100000 if fleet_vehicle_years else 0
        rows.append(
            {
                "classe_hauteur_capot_estimee": label,
                "parc_AU_moyen_apparie": round(fleet_avg),
                "part_parc_AU_apparie_pct": pct(fleet_share),
                "accidents_AU_apparies": accidents[label],
                "part_accidents_AU_apparies_pct": pct(accident_share),
                "ratio_accidents_vs_parc": round(ratio, 3),
                "accidents_annuels_par_100k_vehicules": round(annual_rate, 3),
            }
        )

    out_csv = PROCESSED / "comparaison_hauteur_capot_parc_AU_accidents_2012-2022.csv"
    write_csv(
        out_csv,
        [
            "classe_hauteur_capot_estimee",
            "parc_AU_moyen_apparie",
            "part_parc_AU_apparie_pct",
            "accidents_AU_apparies",
            "part_accidents_AU_apparies_pct",
            "ratio_accidents_vs_parc",
            "accidents_annuels_par_100k_vehicules",
        ],
        rows,
    )

    svg_bar_chart(
        OUT_DIR / "04_ratio_accidents_vs_parc_par_hauteur_capot.svg",
        "Surrepresentation accidents vs parc par hauteur estimee",
        labels,
        [float(r["ratio_accidents_vs_parc"]) for r in rows],
        "Ratio part accidents / part parc",
    )

    death_total = sum(deaths[label] for label in labels)
    mortality_rows = []
    for label in labels:
        fleet_vehicle_years = fleet_totals[label]
        fleet_avg = fleet_vehicle_years / len(YEARS)
        fleet_share = fleet_vehicle_years / fleet_matched_total if fleet_matched_total else 0
        death_share = deaths[label] / death_total if death_total else 0
        ratio = death_share / fleet_share if fleet_share else 0
        annual_rate = deaths[label] / fleet_vehicle_years * 100000 if fleet_vehicle_years else 0
        mortality_rows.append(
            {
                "classe_hauteur_capot_estimee": label,
                "parc_AU_moyen_apparie": round(fleet_avg),
                "part_parc_AU_apparie_pct": pct(fleet_share),
                "morts_AU_apparies": deaths[label],
                "part_morts_AU_apparies_pct": pct(death_share),
                "ratio_morts_vs_parc": round(ratio, 3),
                "morts_annuels_par_100k_vehicules": round(annual_rate, 3),
            }
        )

    mortality_csv = PROCESSED / "comparaison_mortalite_hauteur_capot_parc_AU_2012-2022.csv"
    write_csv(
        mortality_csv,
        [
            "classe_hauteur_capot_estimee",
            "parc_AU_moyen_apparie",
            "part_parc_AU_apparie_pct",
            "morts_AU_apparies",
            "part_morts_AU_apparies_pct",
            "ratio_morts_vs_parc",
            "morts_annuels_par_100k_vehicules",
        ],
        mortality_rows,
    )

    svg_bar_chart(
        OUT_DIR / "05_ratio_mortalite_vs_parc_par_hauteur_capot.svg",
        "Surrepresentation mortalite vs parc par hauteur estimee",
        labels,
        [float(r["ratio_morts_vs_parc"]) for r in mortality_rows],
        "Ratio part morts / part parc",
    )

    readme = OUT_DIR / "README_parc_vs_accidents.md"
    readme.write_text(
        "\n".join(
            [
                "# Parc AU vs accidents par hauteur de capot estimee",
                "",
                "Comparaison limitee aux vehicules `AU` du parc SAAQ et aux accidents de vehicules legers. Les classes de hauteur sont les memes que dans l'analyse de gravite.",
                "",
                f"- Vehicules-annees AU apparies a une classe de hauteur: {fleet_matched_total:,}",
                f"- Accidents de vehicules legers apparies a une classe de hauteur: {accident_total:,}",
                f"- Morts de vehicules legers apparies a une classe de hauteur: {death_total:,}",
                "",
                "Un ratio superieur a 1 signifie que la classe de hauteur est plus presente dans les accidents que dans le parc apparié.",
                "",
                "## Fichiers",
                "",
                f"- `{out_csv.relative_to(ROOT)}`",
                f"- `{mortality_csv.relative_to(ROOT)}`",
                "- `data/processed/parc_AU_hauteur_capot_estimee_2012-2022_annuel.csv`",
                "- `output images/hood_height_safety/04_ratio_accidents_vs_parc_par_hauteur_capot.svg`",
                "- `output images/hood_height_safety/05_ratio_mortalite_vs_parc_par_hauteur_capot.svg`",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    print(readme.read_text(encoding="utf-8"))
    if diagnostics:
        print("Diagnostics:", dict(diagnostics))


if __name__ == "__main__":
    main()
