#!/usr/bin/env python3
"""Analyse vehicle front-height proxy vs pedestrian/cyclist crash severity.

The SAAQ crash extract identifies make/model/model-year, but it does not include
the crash year. cardata.wiki provides vehicle total height, not measured hood
leading-edge height. This script therefore keeps the proxy explicit in outputs.
"""

from __future__ import annotations

import csv
import math
import os
import re
import statistics
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ACCIDENTS = ROOT / "data/raw/accidents_2012-2022.csv"
CARDATA_DIR = ROOT / "data/external/cardata_wiki"
OUT_DIR = ROOT / "output images/hood_height_safety"
PROCESSED_DIR = ROOT / "data/processed"


MAKE_MAP = {
    "ACURA": "acura",
    "AUDI": "audi",
    "BMW": "bmw",
    "BUICK": "buick",
    "CADIL": "cadillac",
    "CHEVR": "chevrolet",
    "CHRYS": "chrysler",
    "DODGE": "dodge",
    "FIAT": "fiat",
    "FORD": "ford",
    "GMC": "gmc",
    "HONDA": "honda",
    "HUMME": "hummer",
    "HYUND": "hyundai",
    "INFIN": "infiniti",
    "ISUZU": "isuzu",
    "JAGUA": "jaguar",
    "JEEP": "jeep",
    "KIA": "kia",
    "LANDR": "land-rover",
    "LEXUS": "lexus",
    "LINCO": "lincoln",
    "MAZDA": "mazda",
    "MERCE": "mercedes-benz",
    "MERCU": "mercury",
    "MINI": "mini",
    "MITSU": "mitsubishi",
    "NISSA": "nissan",
    "OLDSM": "oldsmobile",
    "PONTI": "pontiac",
    "PORSC": "porsche",
    "RAM": "ram-trucks",
    "RENAU": "renault",
    "SATUR": "saturn",
    "SUBAR": "subaru",
    "SUZUK": "suzuki",
    "TESLA": "tesla",
    "TOYOT": "toyota",
    "VOLKS": "volkswagen",
    "VOLVO": "volvo",
}

HOOD_RATIO_BY_TYPE = {
    "Automobile": 0.52,
    "VUS": 0.57,
    "Camionnette": 0.61,
    "Fourgonnette": 0.59,
    "Véhicule léger non précisé": 0.55,
    "Camion": 0.64,
    "Tracteur routier": 0.66,
    "Autobus": 0.59,
    "Autobus scolaire": 0.59,
    "Minibus": 0.59,
}

HEIGHT_BUCKETS = [
    (0, 75, "< 75 cm"),
    (75, 85, "75-84 cm"),
    (85, 95, "85-94 cm"),
    (95, 105, "95-104 cm"),
    (105, 999, ">= 105 cm"),
]


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return re.sub(r"[^A-Z0-9]", "", value.upper())


def number(value: str) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except ValueError:
        return None


def median(values: list[float]) -> float | None:
    return statistics.median(values) if values else None


def bucket(value: float | None) -> str:
    if value is None:
        return "Non apparié"
    for low, high, label in HEIGHT_BUCKETS:
        if low <= value < high:
            return label
    return "Non apparié"


def load_cardata() -> dict[str, list[dict[str, object]]]:
    by_make: dict[str, list[dict[str, object]]] = defaultdict(list)
    for path in sorted(CARDATA_DIR.glob("*.csv")):
        with path.open(newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                h = number(row.get("heightMm", ""))
                if not h:
                    continue
                make_slug = path.stem
                model = row.get("model", "")
                by_make[make_slug].append(
                    {
                        "model": model,
                        "model_norm": norm(model),
                        "variant": row.get("variant", ""),
                        "year_from": number(row.get("yearFrom", "")),
                        "year_to": number(row.get("yearTo", "")),
                        "height_mm": h,
                        "body_type": row.get("bodyType", ""),
                    }
                )
    return by_make


def candidate_score(saaq_model: str, model_norm: str) -> int:
    m = norm(saaq_model)
    if not m:
        return 0
    if model_norm == m:
        return 100
    if model_norm.startswith(m):
        return 90
    if m in model_norm:
        return 75
    # SAAQ models are often five-character abbreviations.
    if len(m) >= 4 and any(part.startswith(m) for part in re.findall(r"[A-Z0-9]+", model_norm)):
        return 70
    return 0


def match_dimension(
    cardata: dict[str, list[dict[str, object]]], make: str, model: str, year: str
) -> tuple[float | None, str, str, int]:
    slug = MAKE_MAP.get(norm(make))
    if not slug:
        return None, "", "", 0

    model_year = number(year)
    best_score = 0
    candidates: list[dict[str, object]] = []
    for item in cardata.get(slug, []):
        score = candidate_score(model, str(item["model_norm"]))
        if score == 0:
            continue
        yf = item["year_from"]
        yt = item["year_to"]
        if model_year and yf and model_year < yf:
            continue
        if model_year and yt and model_year > yt:
            continue
        if model_year and yf and not yt:
            score += 5
        if model_year and yf and yt:
            score += 10
        if score > best_score:
            best_score = score
            candidates = [item]
        elif score == best_score:
            candidates.append(item)

    heights = [float(c["height_mm"]) for c in candidates]
    matched_models = Counter(str(c["model"]) for c in candidates)
    matched_body = Counter(str(c["body_type"]) for c in candidates if c["body_type"])
    return (
        median(heights),
        matched_models.most_common(1)[0][0] if matched_models else "",
        matched_body.most_common(1)[0][0] if matched_body else "",
        best_score,
    )


def pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3:
        return None
    mx = statistics.mean(xs)
    my = statistics.mean(ys)
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if sx == 0 or sy == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)


def odds_ratio(rows: list[dict[str, object]]) -> float | None:
    high = [r for r in rows if r["hood_cm"] is not None and float(r["hood_cm"]) >= 100]
    low = [r for r in rows if r["hood_cm"] is not None and float(r["hood_cm"]) < 85]
    if not high or not low:
        return None
    a = sum(1 for r in high if r["fatal"])
    b = len(high) - a
    c = sum(1 for r in low if r["fatal"])
    d = len(low) - c
    return ((a + 0.5) / (b + 0.5)) / ((c + 0.5) / (d + 0.5))


def svg_bar_chart(path: Path, title: str, labels: list[str], values: list[float], y_label: str) -> None:
    width, height = 980, 620
    left, right, top, bottom = 95, 35, 70, 110
    plot_w = width - left - right
    plot_h = height - top - bottom
    vmax = max(values) if values else 1
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fafafa"/>',
        f'<text x="{left}" y="38" font-family="Arial" font-size="24" font-weight="700" fill="#1b1b1b">{title}</text>',
        f'<text x="24" y="{top + plot_h / 2}" transform="rotate(-90 24 {top + plot_h / 2})" font-family="Arial" font-size="14" fill="#444">{y_label}</text>',
        f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" stroke="#333"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" stroke="#333"/>',
    ]
    for i in range(6):
        y = top + plot_h - plot_h * i / 5
        val = vmax * i / 5
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="#e2e2e2"/>')
        parts.append(f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="Arial" font-size="12" fill="#555">{val:.0f}</text>')
    bar_w = plot_w / max(len(values), 1) * 0.62
    for i, (label, value) in enumerate(zip(labels, values)):
        x = left + plot_w * (i + 0.5) / len(values) - bar_w / 2
        h = plot_h * value / vmax if vmax else 0
        y = top + plot_h - h
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="#2f6f73"/>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 7:.1f}" text-anchor="middle" font-family="Arial" font-size="13" fill="#222">{value:.1f}</text>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{top + plot_h + 28}" text-anchor="middle" font-family="Arial" font-size="13" fill="#333">{label}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def svg_stacked_counts(path: Path, title: str, labels: list[str], grave: list[int], fatal: list[int]) -> None:
    width, height = 980, 620
    left, right, top, bottom = 95, 35, 70, 115
    plot_w = width - left - right
    plot_h = height - top - bottom
    totals = [g + f for g, f in zip(grave, fatal)]
    vmax = max(totals) if totals else 1
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fafafa"/>',
        f'<text x="{left}" y="38" font-family="Arial" font-size="24" font-weight="700" fill="#1b1b1b">{title}</text>',
        f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" stroke="#333"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" stroke="#333"/>',
        f'<rect x="{left + plot_w - 170}" y="24" width="16" height="16" fill="#84a98c"/><text x="{left + plot_w - 148}" y="37" font-family="Arial" font-size="13">Graves</text>',
        f'<rect x="{left + plot_w - 85}" y="24" width="16" height="16" fill="#9d3f3f"/><text x="{left + plot_w - 63}" y="37" font-family="Arial" font-size="13">Mortels</text>',
    ]
    for i in range(6):
        y = top + plot_h - plot_h * i / 5
        val = vmax * i / 5
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="#e2e2e2"/>')
        parts.append(f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="Arial" font-size="12" fill="#555">{val:.0f}</text>')
    bar_w = plot_w / max(len(labels), 1) * 0.62
    for i, label in enumerate(labels):
        x = left + plot_w * (i + 0.5) / len(labels) - bar_w / 2
        gh = plot_h * grave[i] / vmax if vmax else 0
        fh = plot_h * fatal[i] / vmax if vmax else 0
        y_g = top + plot_h - gh
        y_f = y_g - fh
        parts.append(f'<rect x="{x:.1f}" y="{y_g:.1f}" width="{bar_w:.1f}" height="{gh:.1f}" fill="#84a98c"/>')
        parts.append(f'<rect x="{x:.1f}" y="{y_f:.1f}" width="{bar_w:.1f}" height="{fh:.1f}" fill="#9d3f3f"/>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{y_f - 7:.1f}" text-anchor="middle" font-family="Arial" font-size="13" fill="#222">{totals[i]}</text>')
        parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{top + plot_h + 28}" text-anchor="middle" font-family="Arial" font-size="13" fill="#333">{label}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    cardata = load_cardata()

    enriched: list[dict[str, object]] = []
    with ACCIDENTS.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            height_mm, matched_model, body_type, score = match_dimension(
                cardata, row["Marque"], row["Modèle"], row["Année de fabrication"]
            )
            ratio = HOOD_RATIO_BY_TYPE.get(row["Type de véhicule"], 0.56)
            hood_cm = (height_mm / 10 * ratio) if height_mm else None
            enriched.append(
                {
                    **row,
                    "cardata_model_match": matched_model,
                    "cardata_body_type": body_type,
                    "match_score": score,
                    "hauteur_vehicule_mm": round(height_mm, 1) if height_mm else "",
                    "hauteur_capot_estimee_cm": round(hood_cm, 1) if hood_cm else "",
                    "bucket_capot_estime": bucket(hood_cm),
                    "fatal": row["Nature des dommages"] == "Mortels",
                    "hood_cm": hood_cm,
                }
            )

    out_csv = PROCESSED_DIR / "accidents_2012-2022_hauteur_capot_estimee.csv"
    fieldnames = [k for k in enriched[0].keys() if k not in {"fatal", "hood_cm"}]
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in enriched:
            writer.writerow({k: row.get(k, "") for k in fieldnames})

    matched = [r for r in enriched if r["hood_cm"] is not None]
    labels = [b[2] for b in HEIGHT_BUCKETS]
    grave_counts = []
    fatal_counts = []
    fatal_pct = []
    summary_rows = []
    for label in labels:
        rows = [r for r in matched if r["bucket_capot_estime"] == label]
        fatal = sum(1 for r in rows if r["fatal"])
        grave = len(rows) - fatal
        grave_counts.append(grave)
        fatal_counts.append(fatal)
        pct = fatal / len(rows) * 100 if rows else 0
        fatal_pct.append(pct)
        summary_rows.append(
            {
                "bucket_capot_estime": label,
                "accidents_apparies": len(rows),
                "graves": grave,
                "mortels": fatal,
                "part_mortelle_pct": round(pct, 2),
            }
        )

    with (PROCESSED_DIR / "resume_hauteur_capot_estimee.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=summary_rows[0].keys())
        writer.writeheader()
        writer.writerows(summary_rows)

    svg_stacked_counts(
        OUT_DIR / "01_accidents_par_hauteur_capot_estimee.svg",
        "Accidents graves et mortels par hauteur de capot estimee",
        labels,
        grave_counts,
        fatal_counts,
    )
    svg_bar_chart(
        OUT_DIR / "02_part_mortelle_par_hauteur_capot_estimee.svg",
        "Part mortelle selon la hauteur de capot estimee",
        labels,
        fatal_pct,
        "% mortels parmi graves + mortels",
    )

    type_counts = Counter(str(r["Type de véhicule"]) for r in matched)
    top_types = [t for t, _ in type_counts.most_common(8)]
    type_pct = []
    for t in top_types:
        rows = [r for r in matched if r["Type de véhicule"] == t]
        type_pct.append(sum(1 for r in rows if r["fatal"]) / len(rows) * 100)
    svg_bar_chart(
        OUT_DIR / "03_part_mortelle_par_type_vehicule.svg",
        "Part mortelle par type de vehicule apparie",
        top_types,
        type_pct,
        "% mortels parmi graves + mortels",
    )

    xs = [float(r["hood_cm"]) for r in matched]
    ys = [1.0 if r["fatal"] else 0.0 for r in matched]
    stats_path = PROCESSED_DIR / "stats_hauteur_capot_estimee.txt"
    stats_path.write_text(
        "\n".join(
            [
                "Analyse SAAQ 2012-2022 - pietons et cyclistes",
                f"Accidents total: {len(enriched)}",
                f"Accidents apparies a une hauteur vehicule cardata.wiki: {len(matched)} ({len(matched)/len(enriched)*100:.1f}%)",
                f"Correlation Pearson evenementielle hauteur_capot_estimee_cm vs mortel: {pearson(xs, ys):.3f}",
                f"Odds ratio mortel, >=100 cm vs <85 cm: {odds_ratio(matched):.2f}",
                "",
                "Limites:",
                "- Le fichier accidents ne contient pas l'annee de l'accident; les taux annuels par vehicules en circulation ne sont donc pas calcules ici.",
                "- cardata.wiki fournit la hauteur totale du vehicule. La hauteur de capot est une estimation derivee par type de vehicule.",
                "- L'appariement modele est approximatif lorsque les valeurs SAAQ sont abregees.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    print(stats_path.read_text(encoding="utf-8"))
    print(f"CSV enrichi: {out_csv}")
    print(f"Graphiques: {OUT_DIR}")


if __name__ == "__main__":
    main()
