#!/usr/bin/env python3
"""Figure en barres : passages du panel et température moyenne, 16 novembre au 6 décembre.

Lit data/processed/records_velo/panel_journalier_15oct_31dec.csv
(produit par analyse_records.py). Usage : python3 figure_barres_fin_saison.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

D = Path(__file__).resolve().parents[2] / "data" / "processed" / "records_velo"
BLEU, GRIS, ENCRE = "#2a78d6", "#b9c2cc", "#1f2933"

j = pd.read_csv(D / "panel_journalier_15oct_31dec.csv", parse_dates=["date"])
j["mmjj"] = j.date.dt.strftime("%m-%d")
j = j[(j.mmjj >= "11-16") & (j.mmjj <= "12-06")]
d = j.groupby(j.date.dt.year).agg(passages=("passages_panel", "sum"),
                                  temp_moy_c=("temp_moy_c", "mean"),
                                  neige_cm=("neige_cm", "sum")).round(1)
d.index.name = "annee"
d.to_csv(D / "total_16nov_6dec_par_annee.csv")
print(d)

fig, ax = plt.subplots(figsize=(6.6, 4.4), dpi=160)
bars = ax.bar(d.index.astype(str), d.passages / 1000,
              color=[BLEU if y == 2026 else GRIS for y in d.index], width=0.62)
for b, (_, r) in zip(bars, d.iterrows()):
    ax.text(b.get_x() + b.get_width() / 2, b.get_height(),
            f"{r.passages / 1000:.0f} k\n{r.temp_moy_c:+.1f} °C".replace(".", ","),
            ha="center", va="bottom", fontsize=8.5, color=ENCRE)
ax.set_title("16 novembre au 6 décembre", loc="left", fontsize=11, color=ENCRE,
             fontweight="bold")
ax.set_ylim(0, d.passages.max() / 1000 * 1.22)
ax.set_ylabel("Passages (milliers)", fontsize=9, color=ENCRE)
ax.spines[["top", "right"]].set_visible(False)
ax.tick_params(labelsize=9, colors=ENCRE)
fig.suptitle("Passages vélo, 19 compteurs permanents de Montréal\n"
             "(panel constant) et température moyenne",
             x=0.02, ha="left", fontsize=11.5, color=ENCRE)
fig.text(0.02, 0.012, "Sources : Ville de Montréal (Éco-Compteur), Environnement et Changement "
         "climatique Canada\n(Montréal-Trudeau). Données au 6 déc. 2026.",
         fontsize=7, color="#52606d")
fig.tight_layout(rect=(0, 0.06, 1, 0.97))
fig.savefig(D / "barres_16nov_6dec_par_annee.png")
