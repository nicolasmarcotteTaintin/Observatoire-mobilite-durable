from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"


STATION_NAME_OVERRIDES = {
    "3": "Saint-Jean-Baptiste",
    "6": "Anjou",
    "17": "Montreal-Nord / Charleroi",
    "28": "Echangeur Decarie",
    "31": "Ontario Est / Ville-Marie",
    "50": "Hochelaga-Maisonneuve",
    "55": "Riviere-des-Prairies",
    "66": "Aeroport de Montreal / Dorval",
    "80": "Saint-Joseph / Rosemont",
    "99": "Sainte-Anne-de-Bellevue",
    "103": "York-Roberval / Sud-Ouest",
}

VULNERABILITY_NOTES = {
    "3": "Riviere-des-Prairies: poches de defavorisation, populations immigrantes/racisees, proximite routiere et industrielle par secteurs.",
    "6": "Anjou: exposition routiere/industrielle; vulnérabilité sociale variable selon secteurs.",
    "17": "Montreal-Nord: quartier prioritaire pour pauvreté, racisation, enfants et maladies chroniques; axe Pie-IX/Henri-Bourassa.",
    "28": "Decarie: corridor autoroutier; voisin de secteurs denses et socialement mixtes, dont CDN/NDG.",
    "31": "Ville-Marie / centre-ville est: forte densite, itinérance, ilots de chaleur, logements locatifs.",
    "50": "Hochelaga-Maisonneuve: défavorisation matérielle historique, industrie/port/trafic lourd.",
    "55": "Riviere-des-Prairies / est de l'ile: secteurs racises et axes routiers/industriels.",
    "66": "Dorval / aeroport: station de comparaison ouest et influence aeroportuaire potentielle.",
    "80": "Rosemont / Saint-Joseph: secteur residentiel dense; vulnerabilites localisees et trafic urbain.",
    "99": "Sainte-Anne-de-Bellevue: moins prioritaire socialement dans ce cadrage, mais utile comme comparaison ouest.",
    "103": "Sud-Ouest: vulnerabilites localisees, axes routiers et secteurs industriels/ferroviaires.",
}


def norm_station_id(value: object) -> str:
    try:
        return str(int(float(value)))
    except (TypeError, ValueError):
        text = str(value).strip()
        return text.lstrip("0") or text


def load_stations() -> pd.DataFrame:
    stations = pd.read_csv(DATA / "rsqa_stations.csv", encoding="utf-8-sig")
    stations = stations.rename(columns={"numero_station": "station_id"})
    stations["station_id"] = stations["station_id"].map(norm_station_id)
    return stations[
        [
            "station_id",
            "statut",
            "nom",
            "adresse",
            "arrondissement_ville",
            "latitude",
            "longitude",
        ]
    ].dropna(subset=["station_id"])


def load_mqa_events() -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = []
    totals = []
    for year in (2023, 2024, 2025):
        df = pd.read_csv(DATA / f"mqa_{year}.csv", encoding="utf-8-sig")
        date_col = df.columns[0]
        df = df.rename(columns={date_col: "date"})
        df = df[df["date"].astype(str).str.match(r"\d{4}-\d{2}-\d{2}", na=False)]
        station_cols = [c for c in df.columns if c not in {"date", "Smog"}]
        for station_id in station_cols:
            mask = df[station_id].astype(str).str.lower().eq("x")
            for date in df.loc[mask, "date"]:
                rows.append({"year": year, "date": date, "station_id": norm_station_id(station_id)})
        totals.append(
            {
                "year": year,
                "mqa_dates": int(len(df)),
                "smog_dates": int(df["Smog"].astype(str).str.lower().isin(["x", "smog", "oui"]).sum()),
            }
        )
    events = pd.DataFrame(rows)
    annual = pd.DataFrame(totals)
    return events, annual


def summarize_mqa(events: pd.DataFrame, stations: pd.DataFrame) -> pd.DataFrame:
    summary = (
        events.groupby("station_id")
        .agg(mqa_station_days=("date", "count"), years=("year", lambda s: ",".join(map(str, sorted(s.unique())))))
        .reset_index()
    )
    out = summary.merge(stations, on="station_id", how="left")
    out["station_name"] = out["station_id"].map(STATION_NAME_OVERRIDES).fillna(out["nom"])
    out["vulnerability_reading"] = out["station_id"].map(VULNERABILITY_NOTES).fillna("")
    return out.sort_values(["mqa_station_days", "station_id"], ascending=[False, True])


def summarize_today_iqa(stations: pd.DataFrame) -> pd.DataFrame:
    iqa = pd.read_csv(DATA / "iqa_by_station_today.csv", encoding="utf-8-sig")
    iqa["station_id"] = iqa["stationId"].map(norm_station_id)
    iqa["classe_iqa"] = pd.cut(
        iqa["valeur"],
        bins=[0, 25, 50, float("inf")],
        labels=["Bon", "Acceptable", "Mauvais"],
        right=True,
        include_lowest=True,
    )
    latest = (
        iqa.sort_values(["date", "heure"])
        .groupby("station_id", as_index=False)
        .tail(1)
        .merge(stations, on="station_id", how="left")
    )
    latest["station_name"] = latest["station_id"].map(STATION_NAME_OVERRIDES).fillna(latest["nom"])
    return latest.sort_values("valeur", ascending=False)


def summarize_nomade() -> tuple[pd.DataFrame, pd.DataFrame]:
    multi = pd.read_csv(DATA / "nomade_multi_polluants_2023_2024.csv", encoding="utf-8-sig")
    cols = ["O3", "NO", "NO2", "SO2", "CO", "PM2.5", "BC1_370nm", "BC6_880nm", "PUF"]
    for col in cols:
        multi[col] = pd.to_numeric(multi[col], errors="coerce")

    stats = (
        multi[cols]
        .agg(["count", "mean", "median", "max", lambda s: s.quantile(0.95)])
        .rename(index={"<lambda>": "p95"})
        .T.reset_index()
        .rename(columns={"index": "pollutant"})
    )
    stats["pm25_hours_over_15_pct"] = None
    pm25_valid = multi["PM2.5"].dropna()
    pm25_share = float((pm25_valid > 15).mean() * 100) if len(pm25_valid) else None
    stats.loc[stats["pollutant"].eq("PM2.5"), "pm25_hours_over_15_pct"] = pm25_share

    metals = pd.read_csv(DATA / "nomade_metaux_2023_2024.csv", encoding="utf-8-sig")
    metals["concentration_ng_m3"] = pd.to_numeric(metals["concentration_ng_m3"], errors="coerce")
    metal_summary = (
        metals.groupby(["fraction", "métaux"], as_index=False)
        .agg(
            n=("concentration_ng_m3", "count"),
            mean_ng_m3=("concentration_ng_m3", "mean"),
            max_ng_m3=("concentration_ng_m3", "max"),
            detections=("statut", lambda s: int((s.astype(str) == "mesure").sum())),
        )
        .sort_values(["fraction", "mean_ng_m3"], ascending=[True, False])
    )
    return stats, metal_summary


def to_markdown_table(df: pd.DataFrame, cols: list[str], n: int | None = None) -> str:
    view = df[cols].copy()
    if n is not None:
        view = view.head(n)
    for col in view.select_dtypes("number").columns:
        view[col] = view[col].map(
            lambda x: f"{int(x)}" if pd.notna(x) and float(x).is_integer() else (f"{x:.1f}" if pd.notna(x) else "")
        )
    headers = list(view.columns)
    rows = []
    for _, row in view.iterrows():
        rows.append([str(row[col]) if pd.notna(row[col]) else "" for col in headers])
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(cell.replace("|", "/") for cell in row) + " |")
    return "\n".join(lines)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    stations = load_stations()
    events, annual = load_mqa_events()
    mqa_summary = summarize_mqa(events, stations)
    today = summarize_today_iqa(stations)
    nomade_stats, metal_summary = summarize_nomade()

    mqa_summary.to_csv(OUT / "mqa_station_summary_2023_2025.csv", index=False)
    annual.to_csv(OUT / "mqa_annual_counts_2023_2025.csv", index=False)
    today.to_csv(OUT / "iqa_station_latest_2026-06-18.csv", index=False)
    nomade_stats.to_csv(OUT / "nomade_multi_polluants_summary.csv", index=False)
    metal_summary.to_csv(OUT / "nomade_metaux_summary.csv", index=False)

    report = f"""# Analyse exploratoire - qualite de l'air et vulnerabilites a Montreal

Date de production: 2026-06-18.

## Message principal

Les donnees RSQA recentes montrent que les episodes de mauvaise qualite de l'air ne sont pas uniformes. Les stations qui ressortent le plus souvent dans les fichiers 2023-2025 sont situees dans ou pres de secteurs ou la vulnerabilite sociale peut etre importante: Montreal-Nord / Charleroi, Hochelaga-Maisonneuve, Riviere-des-Prairies, le Sud-Ouest et l'est de l'ile. Cela ne prouve pas a lui seul une causalite socio-raciale, mais c'est un signal de justice environnementale suffisant pour prioriser ces secteurs dans une analyse spatiale fine.

## Episodes de mauvaise qualite de l'air

{to_markdown_table(annual, ["year", "mqa_dates", "smog_dates"])}

### Stations avec le plus de jours-stations MQA, 2023-2025

{to_markdown_table(mqa_summary, ["station_id", "station_name", "arrondissement_ville", "mqa_station_days", "years"], 12)}

## IQA du 18 juin 2026

Le fichier temps reel telecharge le 18 juin 2026 indique surtout des valeurs bonnes a acceptables; aucune station dans l'extrait le plus recent n'est classee mauvaise selon le seuil RSQA de 51+.

{to_markdown_table(today, ["station_id", "station_name", "pollutant", "valeur", "classe_iqa", "heure"], 12)}

## Station nomade Montreal-Est, 2023-2024

La station nomade est importante parce qu'elle documente un secteur industriel de l'est de l'ile avec des enjeux de cumul d'expositions. Les statistiques ci-dessous sont horaires, apres exclusion des valeurs non numeriques.

{to_markdown_table(nomade_stats, ["pollutant", "count", "mean", "median", "max", "p95", "pm25_hours_over_15_pct"])}

### Metaux les plus presents, station nomade

{to_markdown_table(metal_summary, ["fraction", "métaux", "n", "mean_ng_m3", "max_ng_m3", "detections"], 15)}

## Lecture justice environnementale

Priorites hautes:

- Montreal-Nord / Charleroi: ressort fortement dans les episodes MQA et concentre des vulnerabilites sociales connues, dont pauvreté, racisation, jeunes et maladies chroniques.
- Hochelaga-Maisonneuve / Mercier-Est / Maisonneuve: cumul plausible port-industrie-camionnage-axes routiers, avec defavorisation materielle.
- Saint-Michel / Parc-Extension / Cote-des-Neiges: secteurs fortement immigrants/racises et a revenus plus faibles, mais moins directement couverts par les stations MQA de ce fichier; ils devraient etre ajoutes par une couche d'exposition modelisee ou par proximite routiere.
- Riviere-des-Prairies / est de l'ile: plusieurs stations ouvertes captent des episodes, dans un territoire ou se croisent poches de defavorisation, infrastructures routieres et activites industrielles.
- Montreal-Est: la station nomade mesure directement PM2.5, NO2, PUF, carbone noir et metaux; elle devrait etre croisee avec donnees de sante publique, logement et ecoles/garderies.

## Limites

- Les stations RSQA sont des points de mesure; elles ne donnent pas une exposition individuelle ni une moyenne par quartier.
- Les fichiers MQA 2023-2025 listent des dates/postes, pas toutes les concentrations horaires historiques.
- La lecture sociale ci-dessus est une priorisation. Pour quantifier l'inequite, il faut joindre les stations et/ou surfaces d'exposition a des secteurs de recensement 2021: faible revenu, minorites visibles/personnes racisees, age 0-14, age 65+, logement locatif, proximite routiere et ilots de chaleur.

## Prochaine etape recommandee

Construire une grille ou des secteurs de recensement autour des stations, joindre les variables Statistique Canada 2021 et calculer un indice de cumul: exposition air + vulnerabilite sociale + sensibilite sanitaire. Ce serait le niveau necessaire pour parler rigoureusement d'inegalites environnementales intra-urbaines.
"""
    (OUT / "rapport_qualite_air_vulnerabilites.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
