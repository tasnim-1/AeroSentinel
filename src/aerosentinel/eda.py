"""Phase 3 — Analyse exploratoire.

Toutes les phrases du rapport sont générées à partir des chiffres calculés
(aucune conclusion écrite « à la main » qui pourrait contredire les données).
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import analytics as an
from .config import CARRIER_NAMES, DEFAULT_PATHS, Paths, SYNTHETIC_BANNER
from .io_utils import load_table, md_table

DAYS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
MONTHS = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]
COLOR = "#1f4e79"


def _save(fig, paths: Paths, name: str) -> str:
    paths.figures.mkdir(parents=True, exist_ok=True)
    out = paths.figures / name
    fig.tight_layout()
    fig.savefig(out, dpi=140)
    plt.close(fig)
    return f"figures/{name}"


def _bar(ax, labels, values, title, ylabel="Taux de retard ≥ 15 min (%)", color=COLOR):
    ax.bar(labels, np.asarray(values) * 100, color=color)
    ax.set_title(title, fontsize=11, loc="left")
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)


def run_eda(paths: Paths = DEFAULT_PATHS) -> dict:
    paths.ensure()
    df = load_table(paths.processed / "flights_integrated")
    figs, L = {}, ["# Rapport d'analyse exploratoire — Phase 3", ""]
    if paths.is_synthetic:
        L += [f"> {SYNTHETIC_BANNER}", ""]

    k = an.overall_kpis(df)
    L += ["## 1. Indicateurs globaux", "",
          f"- Vols au départ des 5 aéroports : **{k['flights_total']:,}** "
          f"(dont {k['flights_completed']:,} réalisés)",
          f"- Taux de retard à l'arrivée ≥ 15 min : **{k['delay_rate']:.1%}**",
          f"- Retard moyen : **{k['avg_arr_delay']:.1f} min** ; 90ᵉ percentile : **{k['p90_arr_delay']:.0f} min**",
          f"- Annulations : **{k['cancel_rate']:.2%}** ; déroutements : **{k['diversion_rate']:.2%}**", ""]

    # --- aéroports --------------------------------------------------------
    ap = an.by_airport(df)
    fig, ax = plt.subplots(figsize=(6, 3.4))
    _bar(ax, ap["airport"], ap["delay_rate"], "Retards par aéroport d'origine")
    figs["airports"] = _save(fig, paths, "eda_airports.png")
    worst, best = ap.iloc[0], ap.iloc[-1]
    L += ["## 2. Aéroports", "", f"![]({figs['airports']})", "",
          f"**{worst['airport']}** a le taux de retard le plus élevé ({worst['delay_rate']:.1%}), "
          f"**{best['airport']}** le plus faible ({best['delay_rate']:.1%}).", "", md_table(ap), ""]

    # --- compagnies -------------------------------------------------------
    cr = an.by_carrier(df, min_flights=200)
    if len(cr):
        fig, ax = plt.subplots(figsize=(6.5, 3.4))
        _bar(ax, cr["carrier"], cr["delay_rate"], "Retards par compagnie (≥ 200 vols)")
        figs["carriers"] = _save(fig, paths, "eda_carriers.png")
        L += ["## 3. Compagnies", "", f"![]({figs['carriers']})", "",
              f"Parmi les compagnies de plus de 200 vols, **{cr.iloc[0]['carrier_name']}** est la plus affectée "
              f"({cr.iloc[0]['delay_rate']:.1%}) et **{cr.iloc[-1]['carrier_name']}** la moins affectée "
              f"({cr.iloc[-1]['delay_rate']:.1%}).", "", md_table(cr), ""]

    # --- temps ----------------------------------------------------------
    hr, wd, mo = an.by_hour(df), an.by_weekday(df), an.by_month(df)
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.4))
    _bar(axes[0], hr["hour"], hr["delay_rate"], "Par heure de départ (locale)")
    _bar(axes[1], [DAYS[i] for i in wd["weekday"]], wd["delay_rate"], "Par jour de semaine")
    _bar(axes[2], [MONTHS[i - 1] for i in mo["month"]], mo["delay_rate"], "Par mois")
    figs["time"] = _save(fig, paths, "eda_time.png")
    hmap = an.hour_weekday_heatmap(df)
    fig, ax = plt.subplots(figsize=(9, 3.4))
    im = ax.imshow(hmap.values * 100, aspect="auto", cmap="YlOrRd")
    ax.set_xticks(range(len(hmap.columns)), hmap.columns)
    ax.set_yticks(range(len(hmap.index)), [DAYS[i] for i in hmap.index])
    ax.set_title("Taux de retard (%) — jour × heure de départ", loc="left", fontsize=11)
    fig.colorbar(im, ax=ax)
    figs["heatmap"] = _save(fig, paths, "eda_heatmap.png")
    h_top = hr.sort_values("delay_rate", ascending=False).iloc[0]
    m_top = mo.sort_values("delay_rate", ascending=False).iloc[0]
    d_top = wd.sort_values("delay_rate", ascending=False).iloc[0]
    L += ["## 4. Temps : heures, jours, saisons", "", f"![]({figs['time']})", "",
          f"![]({figs['heatmap']})", "",
          f"Le créneau le plus à risque est **{int(h_top['hour'])} h** ({h_top['delay_rate']:.1%}), "
          f"le jour **{DAYS[int(d_top['weekday'])]}** ({d_top['delay_rate']:.1%}) et le mois "
          f"**{MONTHS[int(m_top['month']) - 1]}** ({m_top['delay_rate']:.1%}).", ""]

    # --- météo --------------------------------------------------------
    if "obs_precipitation" in df.columns:
        pi = an.precipitation_impact(df)
        gi = an.gust_impact(df)
        fig, axes = plt.subplots(1, 2, figsize=(11, 3.4))
        _bar(axes[0], pi["bin"].astype(str), pi["delay_rate"], "Selon les précipitations observées")
        _bar(axes[1], gi["bin"].astype(str), gi["delay_rate"], "Selon les rafales observées")
        figs["weather"] = _save(fig, paths, "eda_weather.png")
        corr = an.weather_delay_correlations(df)
        L += ["## 5. Météo et retards (observations — analyse rétrospective)", "",
              f"![]({figs['weather']})", "", "### Précipitations", "", md_table(pi), "",
              "### Rafales", "", md_table(gi), ""]
        if len(corr):
            top = corr.iloc[0]
            L += ["### Corrélations de Spearman avec le retard à l'arrivée (minutes)", "",
                  md_table(corr), "",
                  f"La variable la plus associée est **{top['variable']}** "
                  f"(ρ = {top['spearman_vs_arr_delay']:.3f}). "
                  "*Association descriptive, pas une preuve de causalité.*", ""]

    # --- causes déclarées -------------------------------------------------
    cb = an.cause_breakdown(df)
    if len(cb) and cb["minutes"].sum() > 0:
        L += ["## 6. Causes déclarées (BTS, descriptif uniquement)", "",
              "Ces causes sont connues **après** le vol : elles ne servent pas de variables du modèle.", "",
              md_table(cb), ""]

    # --- extrêmes -------------------------------------------------------
    ex = an.extreme_delays(df, 10)
    L += ["## 7. Situations extrêmes", "", md_table(ex), ""]

    (paths.reports / "eda_report.md").write_text("\n".join(L), encoding="utf-8")
    return {"figures": figs, "kpis": k}
