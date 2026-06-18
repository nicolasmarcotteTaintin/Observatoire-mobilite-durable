from __future__ import annotations

import math
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"

MOVEMENT_COLS = [
    "NBLT",
    "NBT",
    "NBRT",
    "SBLT",
    "SBT",
    "SBRT",
    "EBLT",
    "EBT",
    "EBRT",
    "WBLT",
    "WBT",
    "WBRT",
]

VEHICLE_CODES = {0, 1, 2, 12, 14, 15, 16, 17}
HEAVY_CODES = {2, 14, 15, 16}
BUS_CODES = {12}

STATION_LABELS = {
    "3": "Saint-Jean-Baptiste / RDP",
    "6": "Anjou",
    "17": "Montréal-Nord / Charleroi",
    "28": "Décarie",
    "31": "Ontario Est / Ville-Marie",
    "50": "Hochelaga-Maisonneuve",
    "55": "Rivière-des-Prairies",
    "66": "Dorval / Aéroport",
    "80": "Saint-Joseph / Rosemont",
    "99": "Sainte-Anne-de-Bellevue",
    "103": "York-Roberval / Sud-Ouest",
}

STATION_VULNERABILITY = {
    "28": 64,
    "17": 90,
    "6": 68,
    "103": 77,
    "3": 78,
    "50": 84,
    "55": 78,
    "31": 70,
    "80": 60,
    "66": 25,
    "99": 20,
}


def norm_station_id(value: object) -> str:
    try:
        return str(int(float(value)))
    except (TypeError, ValueError):
        return str(value).strip().lstrip("0")


def haversine_km(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    radius = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def load_station_meta() -> pd.DataFrame:
    stations = pd.read_csv(DATA / "rsqa_stations.csv", encoding="utf-8-sig")
    stations = stations.rename(columns={"numero_station": "station_id"})
    stations["station_id"] = stations["station_id"].map(norm_station_id)
    stations["station_label"] = stations["station_id"].map(STATION_LABELS).fillna(stations["nom"])
    return stations[
        ["station_id", "station_label", "nom", "statut", "arrondissement_ville", "latitude", "longitude"]
    ].dropna(subset=["latitude", "longitude"])


def load_pm25() -> tuple[pd.DataFrame, pd.DataFrame]:
    frames = []
    for year in (2023, 2024, 2025):
        df = pd.read_csv(DATA / f"rsqa_multi_polluants_{year}.csv", encoding="utf-8-sig", low_memory=False)
        df["year"] = year
        df["station_id"] = df["NO_POSTE"].map(norm_station_id)
        df["datetime"] = pd.to_datetime(df["DATE_HEURE"], format="%d-%m-%Y %H:%M", errors="coerce")
        for col in ["PM2.5", "NO2", "NO", "BC1_370nm", "BC6_880nm", "PUF", "O3"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        frames.append(df)
    all_df = pd.concat(frames, ignore_index=True)

    valid = all_df.dropna(subset=["PM2.5"]).copy()
    valid["date"] = valid["datetime"].dt.date
    valid["hour"] = valid["datetime"].dt.hour

    station_summary = (
        valid.groupby("station_id")
        .agg(
            pm25_hours=("PM2.5", "count"),
            pm25_mean=("PM2.5", "mean"),
            pm25_median=("PM2.5", "median"),
            pm25_p95=("PM2.5", lambda s: s.quantile(0.95)),
            pm25_max=("PM2.5", "max"),
            pm25_hours_gt_15_pct=("PM2.5", lambda s: (s > 15).mean() * 100),
            no2_mean=("NO2", "mean"),
            no2_p95=("NO2", lambda s: s.dropna().quantile(0.95) if s.notna().any() else float("nan")),
            bc6_mean=("BC6_880nm", "mean"),
            puf_mean=("PUF", "mean"),
        )
        .reset_index()
    )

    daily = (
        valid.groupby(["station_id", "date"], as_index=False)
        .agg(pm25_daily_mean=("PM2.5", "mean"), hours=("PM2.5", "count"))
    )
    daily = daily[daily["hours"] >= 18]
    daily_summary = (
        daily.groupby("station_id")
        .agg(
            valid_days=("date", "count"),
            daily_pm25_gt_15_days=("pm25_daily_mean", lambda s: int((s > 15).sum())),
            daily_pm25_gt_25_days=("pm25_daily_mean", lambda s: int((s > 25).sum())),
            daily_pm25_p95=("pm25_daily_mean", lambda s: s.quantile(0.95)),
        )
        .reset_index()
    )
    station_summary = station_summary.merge(daily_summary, on="station_id", how="left")

    # Traffic signature from hourly co-variation at each station.
    correlations = []
    for station_id, g in valid.groupby("station_id"):
        row = {"station_id": station_id}
        for col in ["NO2", "NO", "BC6_880nm", "PUF"]:
            pair = g[["PM2.5", col]].dropna()
            row[f"pm25_corr_{col}"] = pair["PM2.5"].corr(pair[col]) if len(pair) >= 100 else float("nan")
        morning = g[g["hour"].between(6, 9)]["PM2.5"].mean()
        midday = g[g["hour"].between(11, 15)]["PM2.5"].mean()
        row["pm25_morning_minus_midday"] = morning - midday
        correlations.append(row)
    station_summary = station_summary.merge(pd.DataFrame(correlations), on="station_id", how="left")
    return station_summary, valid


def load_traffic() -> tuple[pd.DataFrame, pd.DataFrame]:
    usecols = [
        "Id_Reference",
        "Id_Intersection",
        "Nom_Intersection",
        "Date",
        "Code_Banque",
        "Description_Code_Banque",
        *MOVEMENT_COLS,
        "Longitude",
        "Latitude",
    ]
    traffic = pd.read_csv(
        DATA / "comptages_vehicules_pietons_2023_2025.csv",
        encoding="utf-8",
        usecols=usecols,
        low_memory=False,
    )
    for col in MOVEMENT_COLS + ["Longitude", "Latitude"]:
        traffic[col] = pd.to_numeric(traffic[col], errors="coerce")
    traffic["Code_Banque"] = pd.to_numeric(traffic["Code_Banque"], errors="coerce").astype("Int64")
    traffic["movement_total"] = traffic[MOVEMENT_COLS].sum(axis=1, skipna=True)
    traffic = traffic.dropna(subset=["Longitude", "Latitude", "Code_Banque"])
    traffic["vehicle_total"] = traffic["movement_total"].where(traffic["Code_Banque"].isin(VEHICLE_CODES), 0)
    traffic["heavy_total"] = traffic["movement_total"].where(traffic["Code_Banque"].isin(HEAVY_CODES), 0)
    traffic["bus_total"] = traffic["movement_total"].where(traffic["Code_Banque"].isin(BUS_CODES), 0)

    inter = (
        traffic.groupby(["Id_Intersection", "Nom_Intersection", "Longitude", "Latitude"], as_index=False)
        .agg(
            observed_vehicle_total=("vehicle_total", "sum"),
            observed_heavy_total=("heavy_total", "sum"),
            observed_bus_total=("bus_total", "sum"),
            count_rows=("Id_Reference", "count"),
            count_days=("Date", "nunique"),
        )
        .sort_values("observed_vehicle_total", ascending=False)
    )
    return traffic, inter


def traffic_near_stations(stations: pd.DataFrame, intersections: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, s in stations.iterrows():
        distances = []
        for _, i in intersections.iterrows():
            d = haversine_km(s["longitude"], s["latitude"], i["Longitude"], i["Latitude"])
            if d <= 1.0:
                distances.append((d, i))
        if not distances:
            nearest = intersections.assign(
                distance_km=intersections.apply(
                    lambda i: haversine_km(s["longitude"], s["latitude"], i["Longitude"], i["Latitude"]), axis=1
                )
            ).nsmallest(5, "distance_km")
            near = nearest
        else:
            near = pd.DataFrame([{**i.to_dict(), "distance_km": d} for d, i in distances])
        within = near[near["distance_km"] <= 1.0]
        vehicle_1km = float(within["observed_vehicle_total"].sum())
        heavy_1km = float(within["observed_heavy_total"].sum())
        bus_1km = float(within["observed_bus_total"].sum())
        intersection_days = float(within["count_days"].sum())
        intersection_count = int(len(within))
        rows.append(
            {
                "station_id": s["station_id"],
                "near_intersections_1km": intersection_count,
                "traffic_counted_intersection_days_1km": intersection_days,
                "traffic_vehicle_1km": vehicle_1km,
                "traffic_heavy_1km": heavy_1km,
                "traffic_bus_1km": bus_1km,
                "traffic_vehicle_per_intersection_1km": vehicle_1km / intersection_count
                if intersection_count
                else 0,
                "traffic_vehicle_per_intersection_day_1km": vehicle_1km / intersection_days
                if intersection_days
                else 0,
                "traffic_heavy_per_intersection_day_1km": heavy_1km / intersection_days if intersection_days else 0,
                "nearest_counted_intersection": near.sort_values("distance_km").iloc[0]["Nom_Intersection"],
                "nearest_counted_intersection_km": float(near.sort_values("distance_km").iloc[0]["distance_km"]),
                "top_near_intersections": "; ".join(
                    f"{r.Nom_Intersection} ({r.distance_km:.2f} km)"
                    for r in near.sort_values("observed_vehicle_total", ascending=False).head(3).itertuples()
                ),
            }
        )
    out = pd.DataFrame(rows)
    out["heavy_share_1km_pct"] = out["traffic_heavy_1km"] / out["traffic_vehicle_1km"].replace(0, pd.NA) * 100
    return out


def markdown_table(df: pd.DataFrame, cols: list[str], n: int | None = None) -> str:
    d = df[cols].copy()
    if n:
        d = d.head(n)
    for col in d.columns:
        def format_cell(x: object) -> str:
            if pd.isna(x):
                return ""
            if col == "station_id":
                try:
                    return str(int(float(x)))
                except (TypeError, ValueError):
                    return str(x)
            try:
                value = float(x)
            except (TypeError, ValueError):
                return str(x)
            if "pct" in col or "share" in col or "corr" in col:
                return f"{value:.1f}"
            if col in {"traffic_vehicle_1km", "traffic_heavy_1km", "traffic_bus_1km"}:
                return f"{value:,.0f}"
            if col == "vulnerability_score":
                return f"{value:.0f}"
            if "days" in col or "intersections" in col or col.endswith("_rank"):
                return f"{value:.0f}"
            if abs(value) >= 1000:
                return f"{value:,.0f}"
            return f"{value:.1f}"

        d[col] = d[col].map(format_cell)
    lines = ["| " + " | ".join(d.columns) + " |", "| " + " | ".join(["---"] * len(d.columns)) + " |"]
    for _, row in d.iterrows():
        lines.append("| " + " | ".join(str(row[c]).replace("|", "/") for c in d.columns) + " |")
    return "\n".join(lines)


def minmax_series(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce").fillna(0)
    lo = s.min()
    hi = s.max()
    if hi == lo:
        return pd.Series([0.0] * len(s), index=s.index)
    return (s - lo) / (hi - lo)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    stations = load_station_meta()
    pm25, hourly = load_pm25()
    _, intersections = load_traffic()
    traffic = traffic_near_stations(stations, intersections)

    results = (
        pm25.merge(stations, on="station_id", how="left")
        .merge(traffic, on="station_id", how="left")
        .sort_values("pm25_hours_gt_15_pct", ascending=False)
    )
    results["traffic_rank_1km"] = results["traffic_vehicle_1km"].rank(ascending=False, method="min")
    results["traffic_intensity_rank_1km"] = results["traffic_vehicle_per_intersection_day_1km"].rank(
        ascending=False, method="min"
    )
    results["pm25_rank_gt15"] = results["pm25_hours_gt_15_pct"].rank(ascending=False, method="min")
    results["vulnerability_score"] = results["station_id"].map(STATION_VULNERABILITY).fillna(50)
    results["traffic_pm25_priority_score"] = (
        0.35 * minmax_series(results["pm25_hours_gt_15_pct"])
        + 0.25
        * minmax_series(results["traffic_vehicle_per_intersection_day_1km"].map(lambda x: math.log1p(max(float(x), 0))))
        + 0.20
        * minmax_series(results["traffic_heavy_per_intersection_day_1km"].map(lambda x: math.log1p(max(float(x), 0))))
        + 0.20 * results["vulnerability_score"] / 100
    )

    results.to_csv(OUT / "pm25_trafic_station_summary.csv", index=False)
    intersections.head(200).to_csv(OUT / "traffic_top_intersections_observed_2023_2025.csv", index=False)

    corr_station_pm25_traffic = results[["pm25_hours_gt_15_pct", "traffic_vehicle_1km"]].dropna().corr().iloc[0, 1]
    corr_station_pm25_traffic_intensity = (
        results[["pm25_hours_gt_15_pct", "traffic_vehicle_per_intersection_day_1km"]]
        .dropna()
        .corr()
        .iloc[0, 1]
    )
    corr_station_no2_traffic = (
        results[["no2_mean", "traffic_vehicle_per_intersection_day_1km"]].dropna().corr().iloc[0, 1]
    )
    corr_station_pm25_heavy = (
        results[["pm25_hours_gt_15_pct", "traffic_heavy_per_intersection_day_1km"]]
        .dropna()
        .corr()
        .iloc[0, 1]
    )

    traffic_top = results.sort_values("traffic_vehicle_per_intersection_day_1km", ascending=False)
    priority = results.sort_values("traffic_pm25_priority_score", ascending=False)
    pm25_top = results.sort_values("pm25_hours_gt_15_pct", ascending=False)
    no2_top = results.sort_values("no2_mean", ascending=False)
    montreal_nord = results[results["station_id"] == "17"].iloc[0]
    decarie = results[results["station_id"] == "28"].iloc[0]

    report = f"""# Enquête PM2.5 et trafic à Montréal

Date: 2026-06-18

## Résumé

Les PM2.5 mesurés par le RSQA en 2023-2025 montrent des épisodes importants, mais leur relation station-par-station avec les comptages routiers de proximité doit être lue avec prudence. Le total brut de trafic peut gonfler fortement quand une station a beaucoup d'intersections comptées autour d'elle. Pour éviter cette distorsion, le classement prioritaire utilise maintenant une intensité normalisée: véhicules observés par point de comptage/jour.

Le signal le plus utile pour une lecture “particules fines + trafic” est donc:

- PM2.5: charge sanitaire et épisodes.
- NO2 / NO / carbone noir / PUF: signature de combustion et proximité au trafic.
- Comptages: pression routière observée autour des stations, normalisée quand on compare les secteurs.

## Corrélations exploratoires par station

- Corrélation PM2.5 heures > 15 µg/m3 vs trafic brut cumulé à 1 km: **{corr_station_pm25_traffic:.2f}**
- Corrélation PM2.5 heures > 15 µg/m3 vs trafic normalisé par point-jour: **{corr_station_pm25_traffic_intensity:.2f}**
- Corrélation PM2.5 heures > 15 µg/m3 vs véhicules lourds normalisés: **{corr_station_pm25_heavy:.2f}**
- Corrélation NO2 moyen vs trafic normalisé: **{corr_station_no2_traffic:.2f}**

Ces valeurs sont indicatives: les comptages ne couvrent pas toutes les rues, ni toutes les heures de l'année; ils sont des observations de périodes de pointe ou de journées types.

## Pourquoi Montréal-Nord paraissait 10 fois plus élevé

Le chiffre brut de Montréal-Nord / Charleroi additionne **{montreal_nord["traffic_vehicle_1km"]:,.0f} véhicules observés** autour de la station, mais ce total vient de **{montreal_nord["near_intersections_1km"]:.0f} intersections** et **{montreal_nord["traffic_counted_intersection_days_1km"]:.0f} point-jours** de comptage. La station est très proche du faisceau Pie-IX / Henri-Bourassa / accès au pont Pie-IX, où plusieurs intersections comptées sont très chargées.

Ce n'est donc pas un débit annuel comparable directement à Décarie ou aux autres secteurs. Une fois normalisé, Montréal-Nord est à **{montreal_nord["traffic_vehicle_per_intersection_day_1km"]:,.0f} véhicules par point-jour**, contre **{decarie["traffic_vehicle_per_intersection_day_1km"]:,.0f}** pour Décarie. L'écart reste important, mais il ressemble davantage à un signal de corridor très chargé qu'à un vrai facteur 10 généralisable.

## Stations où les PM2.5 ressortent le plus

{markdown_table(pm25_top, ["station_id", "station_label", "arrondissement_ville", "pm25_mean", "pm25_p95", "pm25_hours_gt_15_pct", "daily_pm25_gt_15_days", "no2_mean"], 5)}

## Top 5 des intensités routières normalisées

{markdown_table(traffic_top, ["station_id", "station_label", "arrondissement_ville", "traffic_vehicle_per_intersection_day_1km", "traffic_heavy_per_intersection_day_1km", "traffic_vehicle_1km", "near_intersections_1km", "traffic_counted_intersection_days_1km"], 5)}

## Top 5 prioritaire “PM2.5 + trafic + vulnérabilité”

{markdown_table(priority, ["station_id", "station_label", "arrondissement_ville", "pm25_hours_gt_15_pct", "traffic_vehicle_per_intersection_day_1km", "traffic_heavy_per_intersection_day_1km", "vulnerability_score", "traffic_pm25_priority_score"], 5)}

## Interprétation par secteur

1. **Montréal-Nord / Charleroi**: PM2.5 élevés, vulnérabilité sociale forte et faisceau routier Pie-IX / Henri-Bourassa. Le chiffre brut est gonflé par la densité de comptages, mais le signal normalisé reste élevé.
2. **Décarie / Mont-Royal / CDN-NDG**: PM2.5 les plus élevés et proximité d'un corridor autoroutier majeur. Le comptage municipal sous-estime probablement le trafic autoroutier réel.
3. **Anjou**: PM2.5 élevés et pression routière normalisée notable autour des Galeries d'Anjou / Jean-Talon.
4. **Hochelaga-Maisonneuve / Mercier-Est**: intensité routière et véhicules lourds très marqués dans les comptages disponibles; industrie, port et camionnage doivent être lus ensemble.
5. **Sud-Ouest / York-Roberval**: PM2.5 et vulnérabilité sociale ressortent; bon candidat pour une analyse par buffer autour des axes routiers et ferroviaires.

## Ce que les données permettent de dire

- Les PM2.5 sont un bon indicateur sanitaire, mais pas un traceur pur du trafic.
- Les totaux de trafic bruts sont des comptages cumulés; pour comparer les secteurs, l'indicateur normalisé est plus honnête.
- Pour attribuer au trafic, il faut regarder NO2, NO, carbone noir et PUF en plus des PM2.5.
- Les quartiers vulnérables doivent être priorisés quand ils combinent: PM2.5 élevés, axes routiers/camionnage, densité résidentielle, pauvreté/racisation, écoles/garderies/personnes âgées.

## Limites

- Les comptages de trafic sont faits à des intersections avec feux, sur certaines périodes; ils ne sont pas un débit annuel moyen complet.
- Les stations RSQA sont peu nombreuses; elles ne captent pas toute la variabilité intra-quartier.
- Les PM2.5 peuvent être dominés par des épisodes régionaux, notamment feux de forêt et météo de stagnation.

## Sources

- Ville de Montréal, RSQA - Multi-polluants en continu.
- Ville de Montréal, Comptages des véhicules, cyclistes et piétons.
- OMS, lignes directrices qualité de l'air 2021: PM2.5 et effets sanitaires.
"""
    (OUT / "rapport_pm25_trafic.md").write_text(report, encoding="utf-8")

    print(OUT / "rapport_pm25_trafic.md")
    print(OUT / "pm25_trafic_station_summary.csv")


if __name__ == "__main__":
    main()
