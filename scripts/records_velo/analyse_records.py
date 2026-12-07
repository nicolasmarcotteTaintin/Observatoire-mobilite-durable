#!/usr/bin/env python3
"""Novembre 2026 : la douceur a-t-elle fait tomber des records de vélo à Montréal ?

Entrées (dossier brut, hors dépôt) :
  ecocompteurs_journalier_<annee>.csv   produits par fetch_ecocompteurs.py
  meteo.csv        ECCC climate-daily, station 7025251 (Montréal-Trudeau, 2013+)
  meteo_old.csv    ECCC climate-daily, station 7025250 (1941-2013), mois de novembre
  loc.json         table « Localisation des sites - Globale » (noms des compteurs)

Sorties : data/processed/records_velo/

Usage : python3 analyse_records.py <dossier_brut>
"""
import glob
import json
import sys
from pathlib import Path

import pandas as pd

RAW = Path(sys.argv[1])
OUT = Path(__file__).resolve().parents[2] / "data" / "processed" / "records_velo"
OUT.mkdir(parents=True, exist_ok=True)

YEARS = list(range(2021, 2027))          # panel principal
LAST_DAY = "12-06"                       # dernière journée publiée en 2026
# Compteurs écartés après inspection des séries
EXCLUS = {
    "100007390": "Métro Laurier : valeurs aberrantes (141 502 passages en nov. 2024, 3x les autres années)",
    "300020817": "REV St-Denis/Castelnau dir. nord : sous-comptage en 2026 (ratio nord/sud passé de 0,9 à 0,6)",
}

df = pd.concat(
    pd.read_csv(f, parse_dates=["date"], dtype={"id_compteur": str})
    for f in sorted(glob.glob(str(RAW / "ecocompteurs_journalier_*.csv")))
)
df["annee"] = df.date.dt.year
df["mois"] = df.date.dt.month
df["mmjj"] = df.date.dt.strftime("%m-%d")
noms = {r["instance"]: r["Nom Rue Global"]
        for r in json.load(open(RAW / "loc.json"))["result"]["records"]}


def panel(years):
    """Compteurs ayant >= 28 jours non nuls chaque mois de novembre des années données."""
    nov = df[(df.mois == 11) & (df.nb_passages > 0)]
    jours = nov.groupby(["id_compteur", "annee"]).date.nunique().unstack("annee").fillna(0)
    ok = jours[(jours[years] >= 28).all(axis=1)].index
    return [c for c in ok if c not in EXCLUS]


P = panel(YEARS)
P19 = panel(list(range(2019, 2027)))
p = df[df.id_compteur.isin(P) & df.annee.isin(YEARS)]

# --- météo -----------------------------------------------------------------
met = pd.read_csv(RAW / "meteo.csv", parse_dates=["LOCAL_DATE"])
met_old = pd.read_csv(RAW / "meteo_old.csv", parse_dates=["LOCAL_DATE"])
met_all = pd.concat([met_old, met], ignore_index=True)
nov_t = met_all[met_all.LOCAL_DATE.dt.month == 11].groupby(
    met_all.LOCAL_DATE.dt.year).MEAN_TEMPERATURE.agg(["mean", "count"])
nov_t = nov_t[nov_t["count"] >= 25]["mean"]
met["annee"] = met.LOCAL_DATE.dt.year
met["mmjj"] = met.LOCAL_DATE.dt.strftime("%m-%d")


def meteo(a, b):
    m = met[(met.mmjj >= a) & (met.mmjj <= b)].groupby("annee")
    return pd.DataFrame({
        "temp_moy": m.MEAN_TEMPERATURE.mean().round(1),
        "neige_cm": m.TOTAL_SNOW.sum().round(1),
    })


# --- fenêtres --------------------------------------------------------------
FENETRES = [
    ("novembre", "11-01", "11-30"),
    ("1-15 nov.", "11-01", "11-15"),
    ("16-30 nov.", "11-16", "11-30"),
    ("1-6 déc.", "12-01", LAST_DAY),
    ("1 nov.-6 déc.", "11-01", LAST_DAY),
]
rows = []
for nom, a, b in FENETRES:
    s = p[(p.mmjj >= a) & (p.mmjj <= b)].groupby("annee").nb_passages.sum()
    mt = meteo(a, b)
    for y in YEARS:
        rows.append({"fenetre": nom, "annee": y, "passages": int(s[y]),
                     "rang": int(s.rank(ascending=False)[y]),
                     "temp_moy_c": mt.temp_moy.get(y), "neige_cm": mt.neige_cm.get(y)})
fen = pd.DataFrame(rows)
fen.to_csv(OUT / "fenetres_par_annee.csv", index=False)

# --- journalier panel ------------------------------------------------------
jour = p.groupby("date").nb_passages.sum().rename("passages_panel").reset_index()
jour = jour.merge(
    met.rename(columns={"LOCAL_DATE": "date", "MEAN_TEMPERATURE": "temp_moy_c",
                        "MAX_TEMPERATURE": "temp_max_c", "TOTAL_PRECIPITATION": "precip_mm",
                        "TOTAL_SNOW": "neige_cm"})[
        ["date", "temp_moy_c", "temp_max_c", "precip_mm", "neige_cm"]],
    on="date", how="left")
tardif = jour[jour.date.dt.strftime("%m-%d") >= "10-15"]
tardif.to_csv(OUT / "panel_journalier_15oct_31dec.csv", index=False)

# --- par compteur ----------------------------------------------------------
nov = p[p.mois == 11].groupby(["id_compteur", "annee"]).nb_passages.sum().unstack("annee")
nov.insert(0, "nom", nov.index.map(noms))
prec = nov[[y for y in YEARS if y != 2026]]
nov["record_nov_2026"] = nov[2026] > prec.max(axis=1)
nov["ratio_2026_2024"] = (nov[2026] / nov[2024]).round(2)
nov.sort_values(2026, ascending=False).to_csv(OUT / "novembre_par_compteur.csv")

# --- mensuel (contexte) ----------------------------------------------------
mens = p.groupby(["annee", "mois"]).nb_passages.sum().unstack("mois")
mens.to_csv(OUT / "panel_mensuel.csv")

# --- résumé ----------------------------------------------------------------
tot = jour.set_index("date").passages_panel


def apres(y, seuil, debut="11-16"):
    s = tot[str(y)]
    return int((s[s.index.strftime("%m-%d") >= debut] >= seuil).sum())


def dernier(y, seuil):
    s = tot[str(y)]
    s = s[s.index.strftime("%m-%d") <= LAST_DAY] if y == 2026 else s
    return str(s[s >= seuil].index.max().date())


q = df[df.id_compteur.isin(P19)]
top = tot[tot.index.month == 11].sort_values(ascending=False).head(5)
resume = {
    "donnees_jusquau": str(df.date.max().date()),
    "panel": {"annees": YEARS, "n_compteurs": len(P),
              "compteurs": {c: noms.get(c) for c in P}, "exclus": EXCLUS},
    "meteo_novembre": {
        "temp_moy_2026": round(float(nov_t[2026]), 2),
        "jours_valides_2026": int(met[(met.annee == 2026) & (met.mmjj >= "11-01") &
                                      (met.mmjj <= "11-30")].MEAN_TEMPERATURE.count()),
        "rang_depuis_1941": int(nov_t.rank(ascending=False)[2026]),
        "top5": {int(k): round(float(v), 2)
                 for k, v in nov_t.sort_values(ascending=False).head(5).items()},
    },
    "fenetres": {n: fen[fen.fenetre == n].set_index("annee").passages.to_dict()
                 for n, _, _ in FENETRES},
    "compteurs_record_novembre_2026": int(nov.record_nov_2026.sum()),
    "ratio_median_2026_2024": float(nov.ratio_2026_2024.median()),
    "top5_journees_novembre": {str(k.date()): int(v) for k, v in top.items()},
    "jours_20k_apres_15_nov": {y: apres(y, 20000) for y in YEARS},
    "dernier_jour_15k": {y: dernier(y, 15000) for y in YEARS},
    "panel_2019": {
        "n_compteurs": len(P19),
        "novembre": {int(k): int(v) for k, v in
                     q[q.mois == 11].groupby("annee").nb_passages.sum().items()},
        "dec_1_6": {int(k): int(v) for k, v in
                    q[(q.mmjj >= "12-01") & (q.mmjj <= LAST_DAY)]
                    .groupby("annee").nb_passages.sum().items()},
    },
}
json.dump(resume, open(OUT / "resume.json", "w"), ensure_ascii=False, indent=2)
print(json.dumps(resume, ensure_ascii=False, indent=2))

# --- figure ----------------------------------------------------------------
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:
    sys.exit(0)

fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), dpi=160)
BLEU, GRIS, ENCRE = "#2a78d6", "#b9c2cc", "#1f2933"
for ax, nomf, titre in [(axes[0], "novembre", "Novembre entier"),
                        (axes[1], "1-6 déc.", "1er au 6 décembre")]:
    d = fen[fen.fenetre == nomf]
    bars = ax.bar(d.annee.astype(str), d.passages / 1000,
                  color=[BLEU if y == 2026 else GRIS for y in d.annee], width=0.62)
    for b, (_, r) in zip(bars, d.iterrows()):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(),
                f"{r.passages / 1000:.0f} k\n{r.temp_moy_c:+.1f} °C".replace(".", ","),
                ha="center", va="bottom", fontsize=8.5, color=ENCRE)
    ax.set_title(titre, loc="left", fontsize=11, color=ENCRE, fontweight="bold")
    ax.set_ylim(0, d.passages.max() / 1000 * 1.22)
    ax.set_ylabel("Passages (milliers)", fontsize=9, color=ENCRE)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=9, colors=ENCRE)
fig.suptitle(f"Passages vélo, {len(P)} compteurs permanents de Montréal (panel constant) "
             "et température moyenne", x=0.01, ha="left", fontsize=12, color=ENCRE)
fig.text(0.01, 0.01, "Sources : Ville de Montréal (Éco-Compteur), Environnement et "
         "Changement climatique Canada (Montréal-Trudeau). Données au 6 déc. 2026.",
         fontsize=7.5, color="#52606d")
fig.tight_layout(rect=(0, 0.04, 1, 0.94))
fig.savefig(OUT / "novembre_decembre_par_annee.png")
