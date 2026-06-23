#!/usr/bin/env python3
"""Build the lightweight data payload used by the mobility observatory site."""

from __future__ import annotations

import csv
import json
import math
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
BIXI_ROOT = Path(os.environ.get("BIXI_SOURCE_ROOT", ROOT.parent / "bixi"))
SAAQ_ROOT = Path(os.environ.get("SAAQ_SOURCE_ROOT", ROOT.parent / "SAAQ_accidents"))
SENIOR_SAFETY = SAAQ_ROOT / "data" / "processed" / "senior_safety"
OUTPUT = ROOT / "data" / "site-data.js"

CSV_YEARS = [2022, 2023, 2024, 2025, 2026]
ROLLING_WINDOW_DAYS = 15
AVELO_ROLLING_WINDOW_DAYS = 15
LOCAL_TIMEZONE = ZoneInfo("America/Toronto")
CURRENT_LOCAL_DATE = date(2026, 6, 7)
BIXI_CITY_NAMES = {
    "Boucherville",
    "Deux-Montagnes",
    "Laval",
    "Longueuil",
    "Mont-Royal",
    "Montréal-Est",
    "Saint-Eustache",
    "Saint-Lambert",
    "Sainte-Julie",
    "Sherbrooke",
    "Terrebonne",
    "Westmount",
}
BIXI_CITY_GROUPS = {
    "Agglomération de Montréal": {
        "Mont-Royal",
        "Montréal-Est",
        "Westmount",
    },
}
BIXI_GROUPED_CITY_NAMES = {
    city for cities in BIXI_CITY_GROUPS.values() for city in cities
}
AVELO_SERIES_SPECS = [
    {
        "year": 2022,
        "label": "2022 publiée",
        "seasonStart": date(2022, 5, 1),
        "seasonEnd": date(2022, 10, 31),
        "totalTrips": 185_200,
        "peakDate": date(2022, 7, 8),
        "peakDailyTrips": 2_500,
        "stations": 40,
        "bikes": 400,
        "source": "RTC, bilan de la deuxième saison àVélo 2022.",
    },
    {
        "year": 2023,
        "label": "2023 publiée",
        "seasonStart": date(2023, 5, 1),
        "seasonEnd": date(2023, 10, 31),
        "totalTrips": 670_000,
        "peakDate": date(2023, 7, 8),
        "peakDailyTrips": 7_500,
        "feqTotalTrips": 62_000,
        "feqStart": date(2023, 7, 6),
        "feqEnd": date(2023, 7, 16),
        "stations": 74,
        "bikes": 780,
        "source": "RTC, résultats de la saison àVélo 2023.",
    },
    {
        "year": 2024,
        "label": "2024 publiée",
        "seasonStart": date(2024, 5, 1),
        "seasonEnd": date(2024, 10, 31),
        "totalTrips": 1_280_000,
        "peakDate": date(2024, 7, 4),
        "peakDailyTrips": 10_731,
        "feqTotalTrips": 103_000,
        "feqStart": date(2024, 7, 4),
        "feqEnd": date(2024, 7, 14),
        "stations": 115,
        "bikes": 1_300,
        "source": "RTC, bilan de la quatrième saison àVélo 2024.",
    },
    {
        "year": 2025,
        "label": "2025 calibrée",
        "seasonStart": date(2025, 4, 15),
        "seasonEnd": date(2025, 11, 15),
        "typicalDailyTrips": 9_950,
        "peakDate": date(2025, 7, 8),
        "peakDailyTrips": 19_000,
        "stations": 165,
        "bikes": 1_800,
        "source": "Scénarios àVélo calibrés: journée typique 2025 et pic FEQ 2025-07-08.",
    },
    {
        "year": 2026,
        "label": "2026 à date",
        "seasonStart": date(2026, 4, 15),
        "seasonEnd": date(2026, 11, 15),
        "partialEnd": CURRENT_LOCAL_DATE,
        "totalTrips": 2_700_000,
        "peakDate": date(2026, 7, 8),
        "peakDailyTrips": 22_500,
        "stations": 225,
        "bikes": 2_300,
        "source": "RTC, annonce de la sixième saison àVélo 2026; série tronquée à la date courante.",
    },
]
EXCLUDED_LANDMARK_NAMES = {"Jardin Jeanne-d'Arc"}
PUBLISHED_ANNUAL_TRIPS = [
    {
        "year": 2019,
        "trips": 5800000,
        "partial": False,
        "source": "BIXI Montreal bilan 2019",
    },
]
SOURCE_ATTRIBUTION = [
    {
        "label": "BIXI Montréal - données ouvertes et flux GBFS",
        "url": "https://bixi.com/fr/donnees-ouvertes/",
    },
    {
        "label": "BIXI Montréal - bilan 2019",
        "url": "https://www.newswire.ca/news-releases/bixi-montreal-presents-a-positive-financial-balance-sheet-for-2019-following-bixi-s-busiest-season-in-its-history-marie-elaine-farley-passes-the-torch-after-6-years-as-president-817987369.html",
    },
    {
        "label": "àVélo Québec - flux GBFS",
        "url": "https://quebec.publicbikesystem.net/customer/gbfs/v3.0/gbfs.json",
    },
    {
        "label": "RTC - résultats àVélo 2022-2023",
        "url": "https://www.rtcquebec.ca/medias/communiques/le-rtc-enregistre-sa-plus-forte-reprise-dachalandage-depuis-2019",
    },
    {
        "label": "RTC - bilan àVélo 2024",
        "url": "https://www.rtcquebec.ca/medias/communiques/pres-de-13-m-de-deplacements-pour-la-quatrieme-saison-davelo",
    },
    {
        "label": "RTC - saison àVélo 2026",
        "url": "https://www.rtcquebec.ca/medias/communiques/un-ajout-de-500-velos-et-60-stations-et-une-saison-prolongee-pour-avelo",
    },
    {
        "label": "Ville de Montréal - limites administratives de l'agglomération",
        "url": "https://donnees.montreal.ca/dataset/limites-administratives-agglomeration",
    },
    {
        "label": "Ville de Montréal - collisions routières géolocalisées 2012-2021",
        "url": "https://donnees.montreal.ca/dataset/collisions-routieres",
    },
    {
        "label": "Vision Zéro Montréal - collisions piétonnes graves et mortelles",
        "url": "https://visionzeromtl.com/",
    },
    {
        "label": "MSSS Québec - CHSLD/gériatrie et RPA privées",
        "url": "https://www.msss.gouv.qc.ca/",
    },
]

ANIMATIONS = [
    {
        "id": "bixi-2026-04-30",
        "label": "BIXI 2026",
        "city": "montreal",
        "network": "BIXI Montreal",
        "description": "Journee type de printemps, extraite des donnees ouvertes 2026.",
        "html": "assets/animations/bixi_particules_2026-04-30.html",
        "js_source": BIXI_ROOT / "output/bixi_particules_2026-04-30.js",
    },
    {
        "id": "bixi-2025-06-11",
        "label": "Journée de grève STM",
        "city": "montreal",
        "network": "BIXI Montreal",
        "description": "Journee du 11 juin 2025, annotee comme greve STM dans le graphique annuel.",
        "html": "assets/animations/bixi_particules_2025-06-11.html",
        "js_source": BIXI_ROOT / "output/bixi_particules_2025-06-11.js",
    },
    {
        "id": "bixi-2025-07-30",
        "label": "Orchestre Métropolitain au pied du mont Royal",
        "city": "montreal",
        "network": "BIXI Montreal",
        "description": "Trajets BIXI du mercredi 30 juillet 2025, soirée de l'Orchestre Métropolitain au pied du mont Royal, filtrés aux stations avoisinantes du parc Jeanne-Mance.",
        "html": "assets/animations/bixi_particules_2025-07-30.html",
        "js_source": BIXI_ROOT / "output/bixi_particules_2025-07-30.js",
    },
    {
        "id": "longueuil-2025-06-11",
        "label": "Longueuil",
        "city": "longueuil",
        "network": "BIXI Longueuil",
        "description": "Trajets touchant le reseau BIXI de Longueuil le 11 juin 2025.",
        "html": "assets/animations/bixi_longueuil_particules_2025-06-11.html",
        "js_source": BIXI_ROOT / "output/bixi_longueuil_particules_2025-06-11.js",
    },
    {
        "id": "avelo-typique",
        "label": "Simulation type",
        "city": "quebec",
        "network": "aVelo Quebec",
        "description": "Simulation calibrée d'une journée typique àVélo à Québec; les déplacements ne sont pas des trajets observés individuellement.",
        "html": "assets/animations/avelo_particules_journee_typique.html",
        "js_source": BIXI_ROOT / "output/avelo_particules_journee_typique.js",
    },
    {
        "id": "avelo-feq-2025-07-08",
        "label": "Simulation FEQ",
        "city": "quebec",
        "network": "aVelo Quebec",
        "description": "Simulation calibrée du pic FEQ àVélo du 8 juillet 2025; les déplacements ne sont pas des trajets observés individuellement.",
        "html": "assets/animations/avelo_particules_feq_peak_2025-07-08.html",
        "js_source": BIXI_ROOT / "output/avelo_particules_feq_peak_2025-07-08.js",
    },
]


def count_csv_trips(path: Path) -> int:
    with path.open("rb") as handle:
        line_count = 0
        while chunk := handle.read(1024 * 1024):
            line_count += chunk.count(b"\n")
    return max(0, line_count - 1)


def load_rolling_averages() -> tuple[list[dict], list[dict]]:
    series = []
    city_counts_by_year: dict[str, dict[int, int]] = {}
    for year in CSV_YEARS:
        path = BIXI_ROOT / f"data/DonneesOuvertes{year}.csv"
        counts_by_date = {}
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                touched_cities = {
                    row.get("STARTSTATIONARRONDISSEMENT", "").strip(),
                    row.get("ENDSTATIONARRONDISSEMENT", "").strip(),
                } & BIXI_CITY_NAMES
                for group_name, group_cities in BIXI_CITY_GROUPS.items():
                    if touched_cities & group_cities:
                        city_counts_by_year.setdefault(group_name, {})
                        city_counts_by_year[group_name][year] = city_counts_by_year[group_name].get(year, 0) + 1
                touched_cities -= BIXI_GROUPED_CITY_NAMES
                for city in touched_cities:
                    city_counts_by_year.setdefault(city, {})
                    city_counts_by_year[city][year] = city_counts_by_year[city].get(year, 0) + 1

                value = row.get("STARTTIMEMS")
                if not value:
                    continue
                try:
                    timestamp_ms = int(float(value))
                except ValueError:
                    continue
                local_dt = datetime.fromtimestamp(
                    timestamp_ms / 1000,
                    timezone.utc,
                ).astimezone(LOCAL_TIMEZONE)
                if local_dt.year != year:
                    continue
                local_date = local_dt.date()
                counts_by_date[local_date] = counts_by_date.get(local_date, 0) + 1

        if not counts_by_date:
            continue

        start_date = datetime(year, 1, 1).date()
        last_date = min(max(counts_by_date), datetime(year, 12, 31).date())
        days = (last_date - start_date).days + 1
        daily_counts = [
            counts_by_date.get(
                datetime.fromordinal(start_date.toordinal() + offset).date(),
                0,
            )
            for offset in range(days)
        ]
        points = []
        for index, trips in enumerate(daily_counts):
            window = daily_counts[max(0, index - ROLLING_WINDOW_DAYS + 1) : index + 1]
            rolling = sum(window) / len(window)
            date = datetime.fromordinal(start_date.toordinal() + index).date()
            points.append(
                {
                    "day": index + 1,
                    "date": date.isoformat(),
                    "trips": trips,
                    "rollingAvg": round(rolling, 1),
                }
            )

        series.append(
            {
                "year": year,
                "label": f"{year}",
                "partial": last_date.month != 12 or last_date.day != 31,
                "lastDate": last_date.isoformat(),
                "windowDays": ROLLING_WINDOW_DAYS,
                "points": points,
            }
        )
    city_annual = []
    for city in sorted(city_counts_by_year):
        rows = [
            {
                "year": year,
                "trips": trips,
                "partial": year == 2026,
                "source": f"data/DonneesOuvertes{year}.csv",
            }
            for year, trips in sorted(city_counts_by_year[city].items())
            if trips > 0
        ]
        if rows:
            city_annual.append({"city": city, "rows": rows})

    return series, city_annual


def build_avelo_daily_counts(spec: dict) -> list[int]:
    year = spec["year"]
    start_date = date(year, 1, 1)
    end_date = spec.get("partialEnd", date(year, 12, 31))
    season_start = spec["seasonStart"]
    season_end = spec["seasonEnd"]
    season_days = max(1, (season_end - season_start).days)
    peak_date = spec["peakDate"]
    peak_daily_trips = spec["peakDailyTrips"]
    baseline = spec.get("typicalDailyTrips") or spec["totalTrips"] / (
        (season_end - season_start).days + 1
    )
    daily_counts = []

    for offset in range((end_date - start_date).days + 1):
        current_date = date.fromordinal(start_date.toordinal() + offset)
        if current_date < season_start or current_date > season_end:
            daily_counts.append(0)
            continue

        phase = (current_date - season_start).days / season_days
        seasonality = 0.55 + 0.65 * (math.sin(math.pi * phase) ** 0.85)
        weekly = 1 + 0.08 * math.sin((2 * math.pi * current_date.timetuple().tm_yday) / 7)
        weather_like = 1 + 0.07 * math.sin(
            (2 * math.pi * current_date.timetuple().tm_yday) / 29 + 0.7
        )
        peak_distance = (current_date - peak_date).days
        peak_bump = max(0, peak_daily_trips - baseline) * math.exp(
            -((peak_distance / 4.2) ** 2)
        )
        trips = baseline * seasonality * weekly * weather_like + peak_bump
        daily_counts.append(max(0, min(peak_daily_trips, round(trips))))

    if "totalTrips" in spec and "partialEnd" not in spec:
        daily_counts = scale_avelo_counts_to_total(daily_counts, spec)

    return daily_counts


def scale_avelo_counts_to_total(daily_counts: list[int], spec: dict) -> list[int]:
    target_total = spec["totalTrips"]
    peak_index = (spec["peakDate"] - date(spec["year"], 1, 1)).days
    season_indexes = [
        index
        for index in range(len(daily_counts))
        if spec["seasonStart"]
        <= date.fromordinal(date(spec["year"], 1, 1).toordinal() + index)
        <= spec["seasonEnd"]
    ]
    fixed_peak = min(spec["peakDailyTrips"], target_total)
    adjustable_indexes = [index for index in season_indexes if index != peak_index]
    adjustable_sum = sum(daily_counts[index] for index in adjustable_indexes)
    scale = (target_total - fixed_peak) / adjustable_sum if adjustable_sum else 1

    scaled = [0] * len(daily_counts)
    scaled[peak_index] = fixed_peak
    fractions = []
    for index in adjustable_indexes:
        raw_value = daily_counts[index] * scale
        value = min(spec["peakDailyTrips"] - 1, max(0, math.floor(raw_value)))
        scaled[index] = value
        fractions.append((raw_value - value, index))

    remainder = target_total - sum(scaled)
    for _fraction, index in sorted(fractions, reverse=True):
        if remainder <= 0:
            break
        if scaled[index] < spec["peakDailyTrips"] - 1:
            scaled[index] += 1
            remainder -= 1

    return scaled


def load_avelo_rolling_averages() -> list[dict]:
    series = []
    for spec in AVELO_SERIES_SPECS:
        year = spec["year"]
        start_date = date(year, 1, 1)
        daily_counts = build_avelo_daily_counts(spec)
        points = []
        for index, trips in enumerate(daily_counts):
            window = daily_counts[max(0, index - AVELO_ROLLING_WINDOW_DAYS + 1) : index + 1]
            rolling = sum(window) / len(window)
            current_date = date.fromordinal(start_date.toordinal() + index)
            points.append(
                {
                    "day": index + 1,
                    "date": current_date.isoformat(),
                    "trips": trips,
                    "rollingAvg": round(rolling, 1),
                }
            )

        series.append(
            {
                "year": year,
                "label": spec["label"],
                "partial": "partialEnd" in spec,
                "calibrated": True,
                "lastDate": date.fromordinal(start_date.toordinal() + len(daily_counts) - 1).isoformat(),
                "windowDays": AVELO_ROLLING_WINDOW_DAYS,
                "seasonStart": spec["seasonStart"].isoformat(),
                "seasonEnd": spec["seasonEnd"].isoformat(),
                "totalTrips": sum(daily_counts),
                "announcedSeasonTrips": spec.get("totalTrips"),
                "typicalDailyTrips": spec.get("typicalDailyTrips"),
                "peakDate": spec["peakDate"].isoformat(),
                "peakDailyTrips": spec["peakDailyTrips"],
                "feqTotalTrips": spec.get("feqTotalTrips"),
                "stations": spec.get("stations"),
                "bikes": spec.get("bikes"),
                "source": spec["source"],
                "points": points,
            }
        )
    return series


def load_coverage() -> list[dict]:
    path = BIXI_ROOT / "output/bixi_stations_arrondissements.csv"
    rows = []
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            rows.append(
                {
                    "rankStationsPer10k": int(row["rank_stations_per_10k"]),
                    "arrondissement": row["arrondissement"],
                    "population2021": int(row["population_2021"]),
                    "stations": int(row["stations"]),
                    "stationsPer10k": float(row["stations_per_10k"]),
                    "residentsPerStation": float(row["residents_per_station"]),
                    "rankAvgWalk": int(row["rank_avg_walk"]),
                    "avgWalkMin": float(row["avg_walk_min"]),
                    "gridSamples": int(row["grid_samples"]),
                }
            )
    return rows


def csv_int(value: str | None) -> int:
    if value in (None, ""):
        return 0
    return int(float(value))


def csv_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


QC_ECO_CSV = ROOT / "data" / "processed" / "comptage_velo" / "comptage_velo_quebec_par_compteur.csv"
MOIS_ABBR = {
    1: "janv.", 2: "févr.", 3: "mars", 4: "avr.", 5: "mai", 6: "juin",
    7: "juill.", 8: "août", 9: "sept.", 10: "oct.", 11: "nov.", 12: "déc.",
}


def load_quebec_eco_counter() -> dict | None:
    """Comptages vélo mensuels du réseau permanent Eco-Counter de la Ville de Québec.

    Source : data/processed/comptage_velo/comptage_velo_quebec_par_compteur.csv
    (11 compteurs x N mois, extrait du tableau de bord public villedequebec.eco-counter.com).
    """
    if not QC_ECO_CSV.exists():
        return None
    rows = read_csv_rows(QC_ECO_CSV)
    if not rows:
        return None

    monthly_total: dict[tuple[int, int], int] = {}
    monthly_partial: dict[tuple[int, int], bool] = {}
    per_counter: dict[str, dict[tuple[int, int], int]] = {}
    for row in rows:
        year = csv_int(row["annee"])
        month = csv_int(row["mois"])
        value = csv_int(row["passages_velo"])
        name = row["compteur"]
        key = (year, month)
        monthly_total[key] = monthly_total.get(key, 0) + value
        monthly_partial[key] = monthly_partial.get(key, False) or (row.get("statut") == "partiel")
        per_counter.setdefault(name, {})[key] = value

    months = sorted(monthly_total)
    monthly = [
        {
            "year": y,
            "month": m,
            "label": f"{MOIS_ABBR[m]} {y}",
            "shortLabel": MOIS_ABBR[m],
            "total": monthly_total[(y, m)],
            "partial": monthly_partial[(y, m)],
            # Le 1er mois est une mise en service progressive (compteurs activés en cours de mois),
            # donc non représentatif pour le pic/creux saisonnier.
            "rampUp": (y, m) == months[0],
        }
        for (y, m) in months
    ]
    representative = [entry for entry in monthly if not entry["partial"] and not entry["rampUp"]]
    peak = max(representative, key=lambda entry: entry["total"]) if representative else None
    trough = min(representative, key=lambda entry: entry["total"]) if representative else None

    # Croissance à saison égale : dernier mois complet présent dans deux années consécutives.
    yoy_pairs = [
        (y, y + 1, m)
        for (y, m) in months
        if (y + 1, m) in monthly_total and not monthly_partial[(y, m)] and not monthly_partial[(y + 1, m)]
    ]
    growth = None
    if yoy_pairs:
        y0, y1, mm = yoy_pairs[-1]
        counters = []
        for name, series in per_counter.items():
            a = series.get((y0, mm))
            b = series.get((y1, mm))
            if a is None or b is None:
                continue
            counters.append({
                "name": name,
                "from": a,
                "to": b,
                "deltaAbs": b - a,
                "deltaPct": round((b - a) / a * 100, 1) if a else None,
            })
        counters.sort(key=lambda c: (c["deltaPct"] is None, -(c["deltaPct"] or 0)))
        net_from = sum(c["from"] for c in counters)
        net_to = sum(c["to"] for c in counters)
        growth = {
            "fromLabel": f"{MOIS_ABBR[mm]} {y0}",
            "toLabel": f"{MOIS_ABBR[mm]} {y1}",
            "networkFrom": net_from,
            "networkTo": net_to,
            "networkDeltaPct": round((net_to - net_from) / net_from * 100, 1) if net_from else None,
            "counters": counters,
        }

    return {
        "source": {
            "label": "Ville de Québec — tableau de bord Eco-Counter",
            "url": "https://villedequebec.eco-counter.com/",
        },
        "counterCount": len(per_counter),
        "since": monthly[0]["label"] if monthly else None,
        "cumulative": sum(monthly_total.values()),
        "peak": peak,
        "trough": trough,
        "monthly": monthly,
        "growth": growth,
    }


def load_pedestrian_safety() -> dict:
    radius_rows = read_csv_rows(SENIOR_SAFETY / "resume_rayons_lieux_aines_montreal.csv")
    type_rows = read_csv_rows(SENIOR_SAFETY / "resume_par_type_lieu_aines_250m.csv")
    axes_rows = read_csv_rows(SENIOR_SAFETY / "palmares_axes_rues_250m_lieux_aines.csv")
    places_rows = read_csv_rows(SENIOR_SAFETY / "top_lieux_aines_250m.csv")
    recent_rows = read_csv_rows(SENIOR_SAFETY / "vision_zero_recent_agrege_arrondissements.csv")
    monthly_2025_rows = read_csv_rows(SENIOR_SAFETY / "vision_zero_2025_totaux_mensuels.csv")

    radius = [
        {
            "radiusM": csv_int(row["rayon_m"]),
            "placesAnalyzed": csv_int(row["lieux_aines_analyses"]),
            "collisions": csv_int(row["collisions_vulnerables"]),
            "seriousFatal": csv_int(row["collisions_graves_mortelles"]),
            "deaths": csv_int(row["deces_vulnerables"]),
            "victims": csv_int(row["victimes_vulnerables"]),
            "shareCollisionsPct": csv_float(row["part_collisions_vulnerables_montreal_pct"]),
            "shareSeriousFatalPct": csv_float(row["part_graves_mortelles_montreal_pct"]),
        }
        for row in radius_rows
    ]
    radius_250 = next(row for row in radius if row["radiusM"] == 250)

    place_types = [
        {
            "type": row["type_lieu"],
            "places": csv_int(row["lieux_analyses"]),
            "collisions": csv_int(row["collisions_vulnerables_250m"]),
            "seriousFatal": csv_int(row["collisions_graves_mortelles_250m"]),
            "deaths": csv_int(row["deces_vulnerables_250m"]),
            "victims": csv_int(row["victimes_vulnerables_250m"]),
        }
        for row in type_rows
    ]

    axes = [
        {
            "street": row["rue"],
            "collisions": csv_int(row["collisions"]),
            "seriousFatal": csv_int(row["graves_mortelles"]),
            "deaths": csv_int(row["deces"]),
            "victims": csv_int(row["victimes"]),
            "heavyTrucks": csv_int(row["camions_lourds"]),
            "busMinibus": csv_int(row["autobus_minibus"]),
            "cars": csv_int(row["auto_leger"]),
            "city2012_2021": csv_int(row["collisions_ville_2012_2021"]),
            "visionZero2022_2024": csv_int(row["collisions_vz_2022_2024"]),
        }
        for row in axes_rows
        if row["rue"] != "(RUE NON PRÉCISÉE)"
    ][:10]

    places = [
        {
            "name": row["lieu_aines_nom"],
            "type": row["type_lieu"],
            "address": row["adresse"],
            "borough": row["clsc"],
            "municipality": row["municipalite"],
            "lat": csv_float(row["lat"]),
            "lon": csv_float(row["lon"]),
            "collisions": csv_int(row["collisions_vulnerables_250m"]),
            "seriousFatal": csv_int(row["collisions_graves_mortelles_250m"]),
            "deaths": csv_int(row["deces_vulnerables_250m"]),
            "victims": csv_int(row["victimes_vulnerables_250m"]),
            "heavyTrucks": csv_int(row["collisions_avec_camion_lourd_250m"]),
            "busMinibus": csv_int(row["collisions_avec_autobus_minibus_250m"]),
        }
        for row in places_rows[:10]
    ]

    recent = [
        {
            "borough": row["nom"],
            "year": csv_int(row["annee"]),
            "updatedMonth": row["mois_maj"],
            "seriousInjuries": csv_int(row["blessures_graves"]),
            "deaths": csv_int(row["deces"]),
            "seriousFatal": csv_int(row["graves_deces"]),
        }
        for row in recent_rows
        if row.get("type") == "Arrondissement"
    ][:12]

    monthly_2025 = [
        {
            "month": row["MOIS_TXT"],
            "seriousInjuries": csv_int(row["NB_COLL_BG_PIET"]),
            "deaths": csv_int(row["NB_COLL_D_PIET"]),
            "seriousFatal": csv_int(row["NB_COLL_TOT_PIET"]),
        }
        for row in monthly_2025_rows
        if row
    ]

    return {
        "scope": "Collisions piétonnes autour des CHSLD/gériatrie et RPA privées de Montréal.",
        "radius": radius,
        "summary250m": radius_250,
        "placeTypes": place_types,
        "topAxes": axes,
        "topPlaces": places,
        "recentBoroughs": recent,
        "monthly2025": monthly_2025,
        "methodology": {
            "mainRadiusM": 250,
            "historicalPeriod": "2012-2021",
            "recentPeriod": "2022-2024",
            "partialPeriod": "2025 mensuel",
            "placeSources": "MSSS M02 et K10",
        },
    }


def read_js_payload(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"window\.[A-Z_]+_DATA\s*=\s*", text)
    if not match:
        match = re.match(r"window\.[A-Z_]+\s*=\s*", text)
    if not match:
        raise ValueError(f"Cannot find JS data assignment in {path}")

    data, _ = json.JSONDecoder().raw_decode(text[match.end() :])
    return data


def parse_animation(path: Path) -> dict:
    data = read_js_payload(path)
    trips = data.get("trips", [])
    hour_bins = [0] * 24
    durations = []
    for trip in trips:
        if len(trip) < 6:
            continue
        start_second = max(0, min(86_399, int(trip[4])))
        end_second = max(start_second, min(86_400, int(trip[5])))
        hour_bins[start_second // 3600] += 1
        durations.append(end_second - start_second)

    peak_hour = max(range(24), key=lambda hour: hour_bins[hour]) if trips else None
    average_duration = (
        round(sum(durations) / len(durations) / 60, 1) if durations else None
    )

    metadata = {
        key: value
        for key, value in data.items()
        if key not in {"trips", "stations", "metro_stations"}
    }
    if "landmarks" in metadata:
        metadata["landmarks"] = [
            landmark
            for landmark in metadata["landmarks"]
            if landmark.get("name") not in EXCLUDED_LANDMARK_NAMES
        ]
    metadata["tripCountInExport"] = len(trips)
    metadata["averageDurationMin"] = average_duration
    metadata["peakHour"] = peak_hour
    metadata["stationCountInExport"] = len(data.get("stations", []))
    return metadata


def load_longueuil_stations() -> list[dict]:
    data = read_js_payload(BIXI_ROOT / "output/bixi_longueuil_particules_2025-06-11.js")
    stations = []
    for index, station in enumerate(data.get("stations", []), start=1):
        stations.append(
            {
                "id": f"longueuil-{index}",
                "name": station["name"],
                "lat": float(station["lat"]),
                "lon": float(station["lon"]),
                "capacity": 0,
                "bikes": None,
                "ebikes": None,
                "docks": None,
                "renting": None,
                "returning": None,
                "state": "reference",
            }
        )
    return stations


def load_stations() -> tuple[list[dict], dict]:
    info_path = BIXI_ROOT / "data/external/bixi_current/station_information.json"
    status_path = BIXI_ROOT / "data/external/bixi_current/station_status.json"

    info = json.loads(info_path.read_text(encoding="utf-8"))
    status = json.loads(status_path.read_text(encoding="utf-8"))
    status_by_id = {
        station["station_id"]: station for station in status["data"]["stations"]
    }

    stations = []
    for station in info["data"]["stations"]:
        station_status = status_by_id.get(station["station_id"], {})
        if station_status.get("is_installed") != 1:
            continue

        bikes = int(station_status.get("num_bikes_available", 0))
        ebikes = int(station_status.get("num_ebikes_available", 0))
        docks = int(station_status.get("num_docks_available", 0))
        capacity = int(station.get("capacity") or 0)
        if bikes == 0:
            state = "empty"
        elif bikes <= 2:
            state = "low"
        elif docks == 0:
            state = "full"
        else:
            state = "balanced"

        stations.append(
            {
                "id": station["station_id"],
                "name": station["name"],
                "lat": float(station["lat"]),
                "lon": float(station["lon"]),
                "capacity": capacity,
                "bikes": bikes,
                "ebikes": ebikes,
                "docks": docks,
                "renting": station_status.get("is_renting") == 1,
                "returning": station_status.get("is_returning") == 1,
                "state": state,
            }
        )

    summary = {
        "feedUpdatedUtc": datetime.fromtimestamp(
            int(info["last_updated"]), timezone.utc
        ).isoformat(),
        "statusUpdatedUtc": datetime.fromtimestamp(
            int(status["last_updated"]), timezone.utc
        ).isoformat(),
        "stationsInstalled": len(stations),
        "stationsInFeed": len(info["data"]["stations"]),
        "stationsRenting": sum(1 for station in stations if station["renting"]),
        "stationsReturning": sum(1 for station in stations if station["returning"]),
        "totalCapacity": sum(station["capacity"] for station in stations),
        "bikesAvailable": sum(station["bikes"] for station in stations),
        "ebikesAvailable": sum(station["ebikes"] for station in stations),
        "docksAvailable": sum(station["docks"] for station in stations),
        "emptyStations": sum(1 for station in stations if station["state"] == "empty"),
        "lowStations": sum(1 for station in stations if station["state"] == "low"),
    }
    return stations, summary


def main() -> None:
    annual_trips = [dict(row) for row in PUBLISHED_ANNUAL_TRIPS]
    for year in CSV_YEARS:
        path = BIXI_ROOT / f"data/DonneesOuvertes{year}.csv"
        annual_trips.append(
            {
                "year": year,
                "trips": count_csv_trips(path),
                "partial": year == 2026,
                "source": f"data/DonneesOuvertes{year}.csv",
            }
        )

    coverage = load_coverage()
    stations, station_summary = load_stations()
    longueuil_stations = load_longueuil_stations()
    seasonal_rolling, bixi_city_annual = load_rolling_averages()
    avelo_seasonal_rolling = load_avelo_rolling_averages()

    animations = []
    for spec in ANIMATIONS:
        animation = {key: value for key, value in spec.items() if key != "js_source"}
        animation.update(parse_animation(spec["js_source"]))
        animations.append(animation)

    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "sourceAttribution": SOURCE_ATTRIBUTION,
        "annualTrips": annual_trips,
        "bixiCityAnnual": bixi_city_annual,
        "seasonalRolling": seasonal_rolling,
        "aveloSeasonalRolling": avelo_seasonal_rolling,
        "coverage": coverage,
        "stations": stations,
        "stationSummary": station_summary,
        "stationNetworks": [
            {
                "id": "bixi-current",
                "label": "BIXI courant",
                "title": "Stations BIXI en service",
                "description": "Stations installees dans le flux GBFS courant, avec disponibilite velo/borne.",
                "hasAvailability": True,
                "summary": station_summary,
            },
            {
                "id": "longueuil",
                "label": "Longueuil",
                "title": "Stations BIXI Longueuil",
                "description": "Stations Longueuil extraites de l'export particules du 11 juin 2025.",
                "hasAvailability": False,
                "summary": {
                    "sourceDate": "2025-06-11",
                    "stationsInstalled": len(longueuil_stations),
                    "stationsInFeed": len(longueuil_stations),
                },
                "stations": longueuil_stations,
            },
        ],
        "animations": animations,
        "pedestrians": load_pedestrian_safety(),
        "quebecEcoCompteur": load_quebec_eco_counter(),
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        "window.OBS_VELO_DATA = "
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
