#!/usr/bin/env python3
"""Figure : passages journaliers et cumulés du panel, du 16 novembre au 6 décembre.

Lit data/processed/records_velo/panel_journalier_15oct_31dec.csv
(produit par analyse_records.py). Usage : python3 figure_fin_saison.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

D = Path(__file__).resolve().parents[2] / "data" / "processed" / "records_velo"
DEBUT, FIN = "11-16", "12-06"
BLEU, FONCE, GRIS, ENCRE, DOUX = "#2a78d6", "#52606d", "#c5ccd3", "#1f2933", "#52606d"

j = pd.read_csv(D / "panel_journalier_15oct_31dec.csv", parse_dates=["date"])
j["mmjj"] = j.date.dt.strftime("%m-%d")
j = j[(j.mmjj >= DEBUT) & (j.mmjj <= FIN)]
j["annee"] = j.date.dt.year
jours = sorted(j.mmjj.unique())
x = range(len(jours))
tab = j.pivot(index="mmjj", columns="annee", values="passages_panel").loc[jours]
tab.to_csv(D / "panel_16nov_6dec_par_annee.csv")

fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=160)
panneaux = [(tab / 1000, "Passages par jour (milliers)"),
            (tab.cumsum() / 1000, "Passages cumulés depuis le 16 novembre (milliers)")]
for ax, (d, titre) in zip(axes, panneaux):
    for y in d.columns:
        if y in (2024, 2026):
            continue
        ax.plot(x, d[y], color=GRIS, lw=1.3, zorder=1)
    ax.plot(x, d[2024], color=FONCE, lw=1.8, zorder=2)
    ax.plot(x, d[2026], color=BLEU, lw=2.6, zorder=3)
    ax.set_title(titre, loc="left", fontsize=10.5, color=ENCRE, fontweight="bold")
    ticks = [i for i, m in enumerate(jours) if m in ("11-16", "11-20", "11-25", "11-30", "12-06")]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{int(jours[i][3:])} {'nov.' if jours[i][:2] == '11' else 'déc.'}"
                        for i in ticks])
    ax.set_xlim(-0.3, len(jours) + 2.6)
    ax.set_ylim(0, None)
    ax.grid(axis="y", color="#e6eaee", lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(labelsize=9, colors=DOUX, length=0)

# étiquettes directes
a0, a1 = axes
n = len(jours) - 1
a0.annotate("2026", (17, tab[2026].iloc[17] / 1000), xytext=(0, 7), textcoords="offset points",
            ha="center", fontsize=10, fontweight="bold", color=ENCRE)
a0.annotate("2024", (3, tab[2024].iloc[3] / 1000), xytext=(8, 2), textcoords="offset points",
            ha="left", fontsize=9.5, color=ENCRE)
a0.annotate("2021, 2022,\n2023, 2025", (n, tab[[2021, 2022, 2023, 2025]].iloc[-1].mean() / 1000),
            xytext=(6, 0), textcoords="offset points", va="center", fontsize=8.5, color=DOUX)
cum = tab.cumsum() / 1000
fin = cum.iloc[-1].sort_values()
pos, prec = {}, -1e9
for y, v in fin.items():            # écarte les étiquettes qui se chevauchent
    pos[y] = max(v, prec + 17)
    prec = pos[y]
for y, v in fin.items():
    gras = y == 2026
    a1.annotate(f"{y} : {v:.0f} k", (n, v), xytext=(n + 0.4, pos[y]), textcoords="data",
                va="center", fontsize=10 if gras else 8.5,
                fontweight="bold" if gras else "normal",
                color=ENCRE if y in (2024, 2026) else DOUX)

fig.suptitle("Du 16 novembre au 6 décembre : 2026 devant toutes les années depuis 2021",
             x=0.01, ha="left", fontsize=12.5, color=ENCRE, fontweight="bold")
fig.text(0.01, 0.905, "Passages vélo, 19 compteurs permanents de Montréal (panel constant)",
         fontsize=9.5, color=DOUX)
fig.text(0.01, 0.012, "Sources : Ville de Montréal (Éco-Compteur). Données au 6 décembre 2026, "
         "dernière journée publiée.", fontsize=7.5, color=DOUX)
fig.tight_layout(rect=(0, 0.035, 1, 0.89))
fig.savefig(D / "fin_saison_16nov_6dec.png")
print((tab.sum()).to_dict())
