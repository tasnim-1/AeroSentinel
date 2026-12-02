"""AeroSentinel AI — dashboard Streamlit (Phase 9).

    streamlit run app/streamlit_app.py

Quatre espaces : Executive Overview · Flight & Weather Analytics ·
Predictive Intelligence · AI Decision Center.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from aerosentinel import analytics as an
from aerosentinel.agents import Orchestrator, ProjectContext
from aerosentinel.config import (AIRPORT_CODES, CARRIER_NAMES, DEFAULT_PATHS, Paths,
                                 SYNTHETIC_BANNER)
from aerosentinel.io_utils import load_table, table_exists
from aerosentinel.whatif import DISCLAIMER, simulate, sweep
from ui import (apply_theme, agent_panel, agent_profiles, hero, kpis, section,
                tool_chips, CYAN, ORANGE)

PATHS: Paths = DEFAULT_PATHS
DAYS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
MONTHS = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]
NAVY, ORANGE, GREEN = "#1f4e79", "#c55a11", "#2e7d32"
LEVEL_COLOR = {"Faible": GREEN, "Modéré": "#e0a100", "Élevé": "#c62828"}

st.set_page_config(page_title="AeroSentinel AI", page_icon="✈️", layout="wide",
                   initial_sidebar_state="expanded")
apply_theme()


# ---------------------------------------------------------------------------
# Chargement (mis en cache)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Chargement des données…")
def get_flights() -> pd.DataFrame:
    return load_table(PATHS.processed / "flights_integrated")


@st.cache_data(show_spinner="Chargement des features…")
def get_features() -> pd.DataFrame:
    return load_table(PATHS.processed / "features_dataset")


@st.cache_resource(show_spinner="Chargement du modèle…")
def get_context() -> ProjectContext:
    return ProjectContext(PATHS, flights=get_flights(),
                          features=get_features() if table_exists(PATHS.processed / "features_dataset") else None)


@st.cache_resource
def get_orchestrator() -> Orchestrator:
    return Orchestrator(get_context())


def report_text(name: str) -> str | None:
    f = PATHS.reports / name
    return f.read_text(encoding="utf-8") if f.exists() else None


def style(fig, height=340):
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=40, b=10), title_font_size=14,
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", font_color="#dce8f2",
        colorway=[CYAN, ORANGE, "#37d39b", "#8c9eff", "#ff5c6c"],
        hoverlabel=dict(bgcolor="#10283d", font_color="#e8f2fb"),
    )
    return fig


# ---------------------------------------------------------------------------
if not table_exists(PATHS.processed / "flights_integrated"):
    st.title("✈️ AeroSentinel AI")
    st.warning("Aucune donnée intégrée. Lance : `python scripts/run_pipeline.py` "
               "(ou `--synthetic` pour tester sans données réelles).")
    st.stop()

flights = get_flights()
synthetic = PATHS.is_synthetic

PAGES = ["Executive Overview", "Flight & Weather Analytics",
         "Predictive Intelligence", "AI Decision Center"]
PAGE_ICONS = {"Executive Overview": "📊", "Flight & Weather Analytics": "🌦️",
              "Predictive Intelligence": "🎯", "AI Decision Center": "🤖"}

with st.sidebar:
    st.markdown("## ✈️ AeroSentinel AI")
    st.caption("From flight data to intelligent decisions.")
    page = st.radio("Espace", PAGES, format_func=lambda p: f"{PAGE_ICONS[p]}  {p}",
                    label_visibility="collapsed")
    st.divider()
    airports_sel = st.multiselect("Aéroports", AIRPORT_CODES, default=AIRPORT_CODES)
    carriers_avail = sorted(flights["carrier"].dropna().unique())
    carriers_sel = st.multiselect("Compagnies", carriers_avail, default=carriers_avail,
                                  format_func=lambda c: f"{c} · {CARRIER_NAMES.get(c, c)}")
    dmin, dmax = flights["flight_date"].min().date(), flights["flight_date"].max().date()
    drange = st.date_input("Période", (dmin, dmax), min_value=dmin, max_value=dmax)
    st.divider()
    st.markdown('<div class="as-status"><b>SYSTÈME ACTIF</b><br>'
                '· Horizon de décision : 2 h<br>'
                '· Cible : retard à l’arrivée ≥ 15 min<br>'
                '· Validation : temporelle (test = nov–déc)<br>'
                '· Agents : Analyst + Advisor</div>', unsafe_allow_html=True)
    zmanifest = PATHS.reports / "zoho_export" / "manifest.json"
    if zmanifest.exists():
        try:
            zdata = json.loads(zmanifest.read_text(encoding="utf-8"))
            st.markdown(
                f'<div class="as-status"><b>ZOHO ANALYTICS</b><br>'
                f'· {len(zdata.get("tables", []))} tables agrégées prêtes<br>'
                f'· export : reports/zoho_export/<br>'
                f'· envoi : <code>python scripts/sync_zoho.py --push</code></div>',
                unsafe_allow_html=True,
            )
        except Exception:
            pass

if synthetic:
    st.error(SYNTHETIC_BANNER)

hero(
    "Airline Operations Command Center",
    "AeroSentinel AI",
    "À deux heures du départ : quel est le risque de retard à l’arrivée, quels facteurs l’expliquent, et quelle décision prendre ?",
    chips=[("2024 · 5 hubs", False), (f"{len(flights):,} vols intégrés", False),
           ("BTS + Open-Meteo", False), ("ML calibré · SHAP · 2 agents", False)]
    + ([("DONNÉES SYNTHÉTIQUES", True)] if synthetic else []),
)

mask = flights["origin"].isin(airports_sel) & flights["carrier"].isin(carriers_sel)
if isinstance(drange, tuple) and len(drange) == 2:
    mask &= flights["flight_date"].between(pd.Timestamp(drange[0]), pd.Timestamp(drange[1]))
fdf = flights[mask]
if fdf.empty:
    st.info("Aucun vol pour ces filtres.")
    st.stop()


# ---------------------------------------------------------------------------
# 1. Executive Overview
# ---------------------------------------------------------------------------
if page == "Executive Overview":
    section("01 / Pilotage", "Executive Overview",
            "Vue consolidée des opérations sur le périmètre sélectionné.")
    k = an.overall_kpis(fdf)
    kpis([
        ("Vols analysés", f"{k['flights_total']:,}", "vols réalisés", "cyan"),
        ("Retard ≥ 15 min", f"{k['delay_rate']:.1%}", "à l’arrivée", "orange"),
        ("Retard moyen", f"{k['avg_arr_delay']:.1f} min", "toutes destinations", "cyan"),
        ("Annulations", f"{k['cancel_rate']:.2%}", "part des vols", "red"),
        ("Déroutements", f"{k['diversion_rate']:.2%}", "part des vols", "green"),
    ])

    left, right = st.columns(2)
    mo = an.by_month(fdf)
    mo["mois"] = [MONTHS[i - 1] for i in mo["month"]]
    left.plotly_chart(style(px.line(mo, x="mois", y="delay_rate", markers=True,
                                    title="Taux de retard par mois", color_discrete_sequence=[NAVY])
                            .update_yaxes(tickformat=".0%", title=None).update_xaxes(title=None)),
                      use_container_width=True)
    ap = an.by_airport(fdf)
    right.plotly_chart(style(px.bar(ap, x="airport", y="delay_rate", title="Taux de retard par aéroport",
                                    color_discrete_sequence=[NAVY], text=ap["delay_rate"].map("{:.1%}".format))
                             .update_yaxes(tickformat=".0%", title=None).update_xaxes(title=None)),
                       use_container_width=True)
    hm = an.hour_weekday_heatmap(fdf)
    fig = go.Figure(go.Heatmap(z=hm.values, x=hm.columns, y=[DAYS[i] for i in hm.index],
                               colorscale="YlOrRd", colorbar=dict(tickformat=".0%")))
    fig.update_layout(title="Taux de retard — jour × heure locale de départ")
    st.plotly_chart(style(fig, 320), use_container_width=True)
    st.caption("Retard = arrivée ≥ 15 min après l'horaire programmé, sur les vols réalisés.")


# ---------------------------------------------------------------------------
# 2. Flight & Weather Analytics
# ---------------------------------------------------------------------------
elif page == "Flight & Weather Analytics":
    section("02 / Diagnostic", "Flight & Weather Analytics",
            "Où, quand et dans quelles conditions les retards apparaissent-ils ?")
    t1, t2, t3, t4 = st.tabs(["🏢 Compagnies", "🕐 Heures et jours", "🌦️ Météo", "⚡ Situations extrêmes"])
    with t1:
        cr = an.by_carrier(fdf, min_flights=100)
        cr["label"] = cr["carrier"] + " · " + cr["carrier_name"]
        st.plotly_chart(style(px.bar(cr, x="delay_rate", y="label", orientation="h",
                                     title="Taux de retard par compagnie (≥ 100 vols)",
                                     color_discrete_sequence=[NAVY]).update_xaxes(tickformat=".0%", title=None)
                              .update_yaxes(title=None, autorange="reversed")), use_container_width=True)
        st.dataframe(cr.drop(columns="label"), use_container_width=True, hide_index=True)
    with t2:
        hr = an.by_hour(fdf)
        st.plotly_chart(style(px.bar(hr, x="hour", y="delay_rate", title="Retards par heure de départ (locale)",
                                     color_discrete_sequence=[NAVY]).update_yaxes(tickformat=".0%", title=None)),
                        use_container_width=True)
        wd = an.by_weekday(fdf)
        wd["jour"] = [DAYS[i] for i in wd["weekday"]]
        st.plotly_chart(style(px.bar(wd, x="jour", y="delay_rate", title="Retards par jour de semaine",
                                     color_discrete_sequence=[ORANGE]).update_yaxes(tickformat=".0%", title=None)),
                        use_container_width=True)
    with t3:
        if "obs_precipitation" not in fdf.columns:
            st.info("Pas de météo intégrée.")
        else:
            st.caption("Météo **observée** (archive) : analyse rétrospective. Le modèle utilise la météo **prévue**.")
            a, b = st.columns(2)
            pi, gi = an.precipitation_impact(fdf), an.gust_impact(fdf)
            a.plotly_chart(style(px.bar(pi, x="bin", y="delay_rate", title="Selon les précipitations",
                                        color_discrete_sequence=[NAVY]).update_yaxes(tickformat=".0%", title=None)
                                 .update_xaxes(title=None)), use_container_width=True)
            b.plotly_chart(style(px.bar(gi, x="bin", y="delay_rate", title="Selon les rafales",
                                        color_discrete_sequence=[ORANGE]).update_yaxes(tickformat=".0%", title=None)
                                 .update_xaxes(title=None)), use_container_width=True)
            corr = an.weather_delay_correlations(fdf)
            if len(corr):
                st.subheader("Corrélations (Spearman) avec le retard à l'arrivée")
                st.dataframe(corr, use_container_width=True, hide_index=True)
                st.caption("Association descriptive, pas une preuve de causalité.")
    with t4:
        st.dataframe(an.extreme_delays(fdf, 15), use_container_width=True, hide_index=True)
        cb = an.cause_breakdown(fdf)
        if len(cb) and cb["minutes"].sum() > 0:
            st.plotly_chart(style(px.pie(cb, names="cause", values="minutes",
                                         title="Causes déclarées (BTS — connues après le vol)")),
                            use_container_width=True)


# ---------------------------------------------------------------------------
# 3. Predictive Intelligence
# ---------------------------------------------------------------------------
elif page == "Predictive Intelligence":
    section("03 / Décision", "Predictive Intelligence",
            "Le modèle, ses explications et la décision associée à un vol précis.")
    ctx = get_context()
    if not ctx.has_model or ctx._features is None:
        st.warning("Modèle ou features absents. Lance `python scripts/run_pipeline.py --from features`.")
        st.stop()
    model, feats = ctx.model, ctx.features
    st.caption("Question : *deux heures avant le départ, quel est le risque de retard à l'arrivée "
               "(≥ 15 min), pourquoi, et que faire ?*")

    c1, c2, c3, c4 = st.columns(4)
    origin = c1.selectbox("Aéroport", AIRPORT_CODES)
    sub = feats[feats["origin"] == origin]
    carrier = c2.selectbox("Compagnie", sorted(sub["carrier"].dropna().unique()),
                           format_func=lambda c: f"{c} · {CARRIER_NAMES.get(c, c)}")
    sub = sub[sub["carrier"] == carrier]
    dts = sorted(sub["flight_date"].dt.date.unique())
    if not dts:
        st.info("Aucun vol pour cette combinaison.")
        st.stop()
    day = c3.date_input("Date", dts[len(dts) // 2], min_value=dts[0], max_value=dts[-1])
    sub = sub[sub["flight_date"].dt.date == day].sort_values("sched_dep_utc")
    if sub.empty:
        st.info("Aucun vol ce jour-là pour cette compagnie : essaie une autre date.")
        st.stop()
    opts = {f"{int(r.dep_hour):02d}h · {r.carrier}{int(r.flight_number)} → {r.dest}": r.flight_id
            for r in sub.itertuples()}
    label = c4.selectbox("Vol", list(opts))
    fid = opts[label]
    row = feats[feats["flight_id"] == fid].head(1)

    p = float(model.predict_proba(row)[0])
    level = model.risk_level(p)
    accent = {"Faible": "green", "Modéré": "orange", "Élevé": "red"}[level]
    kpis([
        ("Risque estimé", f"{p:.0%}", f"niveau {level}", accent),
        ("Référence", f"{model.base_rate:.0%}", "taux moyen entraînement", "cyan"),
        ("Écart au référentiel", f"{(p - model.base_rate) * 100:+.1f} pts", "points de probabilité", accent),
        ("Modèle", model.model_name.upper(), "probabilités calibrées", "cyan"),
    ])
    left, right = st.columns([1, 1.3])
    gauge = go.Figure(go.Indicator(
        mode="gauge+number", value=p * 100, number={"suffix": " %"},
        title={"text": f"Risque de retard ≥ 15 min — <b>{level}</b>"},
        gauge={"axis": {"range": [0, 100]}, "bar": {"color": LEVEL_COLOR[level]},
               "steps": [{"range": [0, model.risk_cutoffs[0] * 100], "color": "#163c33"},
                         {"range": [model.risk_cutoffs[0] * 100, model.risk_cutoffs[1] * 100], "color": "#4a3a13"},
                         {"range": [model.risk_cutoffs[1] * 100, 100], "color": "#4d1f28"}]}))
    left.plotly_chart(style(gauge, 320), use_container_width=True)
    left.caption(f"Taux moyen d'entraînement : {model.base_rate:.0%}. Modèle : `{model.model_name}` (calibré).")
    if bool(row["is_modeling_row"].iloc[0]):
        o = row.iloc[0]
        left.info(f"Rejeu historique : ce vol a eu {o['arr_delay']:+.0f} min à l'arrivée.")

    with st.spinner("Calcul des explications…"):
        exp = ctx.explainer.explain(row)
    top = pd.concat([exp.top(6, "up"), exp.top(6, "down")]).sort_values("contribution")
    top["texte"] = top["label"] + " (" + top["value"].astype(str) + ")"
    bar = px.bar(top, x=top["contribution"] * 100, y="texte", orientation="h",
                 color=top["contribution"] > 0,
                 color_discrete_map={True: "#c62828", False: GREEN},
                 title="Facteurs du risque (points de probabilité)", labels={"x": "points de %", "texte": ""})
    bar.update_layout(showlegend=False)
    right.plotly_chart(style(bar, 380), use_container_width=True)
    st.caption("Contributions de Shapley du modèle (rouge : augmente le risque, vert : le diminue). "
               "Ce sont des associations apprises, pas des causes certaines.")

    g = exp.by_group()
    st.plotly_chart(style(px.bar(g, x="contribution", y="group", orientation="h",
                                 title="Par famille de variables", color_discrete_sequence=[NAVY])
                          .update_xaxes(tickformat=".0%", title=None).update_yaxes(title=None), 260),
                    use_container_width=True)

    gi = ctx.global_importance()
    if gi is not None:
        with st.expander("Importance globale des variables (échantillon de vols de test)"):
            st.dataframe(gi.head(20), use_container_width=True, hide_index=True)
    fig_path = PATHS.figures / "model_evaluation.png"
    if fig_path.exists():
        with st.expander("Évaluation du modèle (période de test)"):
            st.image(str(fig_path))
            rep = report_text("model_report.md")
            if rep:
                st.markdown(rep.split("## Résultats")[1].split("## Importance")[0] if "## Résultats" in rep else "")


# ---------------------------------------------------------------------------
# 4. AI Decision Center
# ---------------------------------------------------------------------------
else:
    section("04 / Intelligence", "AI Decision Center",
            "Deux agents spécialisés, des chiffres issus d'outils, jamais inventés.")
    ctx = get_context()
    if not ctx.has_model or ctx._features is None:
        st.warning("Modèle ou features absents. Lance `python scripts/run_pipeline.py --from features`.")
        st.stop()
    orch, feats, model = get_orchestrator(), ctx.features, ctx.model
    tab_agents, tab_whatif = st.tabs(["🤖 Agents", "🧪 What-if"])

    with tab_agents:
        agent_profiles()
        st.caption("Les deux agents ci-dessus collaborent : l'un apporte le contexte statistique, "
                   "l'autre calcule le risque et propose des pistes de surveillance.")
        st.markdown("#### 🎬 Briefing collaboratif")
        bsel, bbtn = st.columns([3, 1])
        bf = feats[feats["is_modeling_row"]].sort_values("sched_dep_utc")
        bopts = {
            f"{r.flight_date:%Y-%m-%d} {int(r.dep_hour):02d}h · {r.carrier}{int(r.flight_number)} → {r.dest}":
            r.flight_id for r in bf.iloc[::max(1, len(bf) // 250)].itertuples()
        }
        bchoice = bsel.selectbox("Vol à analyser", list(bopts), key="brief_f")
        if bbtn.button("▶ Lancer le briefing", use_container_width=True):
            with st.spinner("L'analyste puis le conseiller analysent ce vol…"):
                st.session_state["briefing"] = (bopts[bchoice], orch.briefing(bopts[bchoice]))
        if "briefing" in st.session_state:
            bfid, responses = st.session_state["briefing"]
            st.caption(f"Briefing sur le vol `{bfid}` — contexte puis décision")
            bcols = st.columns(2)
            for i, resp in enumerate(responses):
                with bcols[i % 2]:
                    agent_panel(resp, "analyst" if resp.agent.startswith("Flight") else "advisor")
        st.divider()

        st.markdown("#### 💬 Questions libres")
        examples = ["Quels aéroports ont connu le plus de retards ?", "Compare JFK et ATL",
                    "Quelle est la situation pendant les périodes de fortes précipitations ?",
                    "Quels sont les principaux facteurs associés aux retards ?"]
        cols = st.columns(len(examples))
        for i, ex in enumerate(examples):
            if cols[i].button(ex, key=f"ex{i}", use_container_width=True):
                st.session_state["pending_q"] = ex
        st.session_state.setdefault("chat", [])
        for m in st.session_state["chat"]:
            if m["role"] == "user":
                with st.chat_message("user", avatar="👤"):
                    st.markdown(m["text"])
            else:
                which = m.get("which", "analyst")
                with st.chat_message("assistant", avatar="🛰️" if which == "analyst" else "🧠"):
                    st.markdown(m["text"])
                    st.markdown(f'<span class="as-note">Outils : </span>{tool_chips(m["calls"])}',
                                unsafe_allow_html=True)
        q = st.chat_input("Ex. : « JFK, Delta, 15 juillet 2024 à 16h30 : et si les rafales atteignaient 70 km/h ? »")
        q = q or st.session_state.pop("pending_q", None)
        if q:
            st.session_state["chat"].append({"role": "user", "text": q})
            resp = orch.ask(q)
            st.session_state["chat"].append({
                "role": "assistant", "text": resp.text, "calls": resp.tool_calls,
                "which": resp.data.get("routed_to", "analyst"),
            })
            st.rerun()
        if st.session_state["chat"] and st.button("Effacer la conversation"):
            st.session_state["chat"] = []
            st.rerun()

    with tab_whatif:
        st.caption(DISCLAIMER)
        origin = st.selectbox("Aéroport", AIRPORT_CODES, key="wi_o")
        sub = feats[(feats["origin"] == origin) & feats["is_modeling_row"]].sort_values("sched_dep_utc")
        if sub.empty:
            st.info("Aucun vol disponible.")
        else:
            labels = {f"{r.flight_date:%Y-%m-%d} {int(r.dep_hour):02d}h · {r.carrier}{int(r.flight_number)} → {r.dest}":
                      r.flight_id for r in sub.iloc[::max(1, len(sub) // 300)].itertuples()}
            fid = labels[st.selectbox("Vol de référence", list(labels), key="wi_f")]
            row = feats[feats["flight_id"] == fid].head(1)
            r0 = row.iloc[0]
            c1, c2, c3, c4 = st.columns(4)
            gust = c1.slider("Rafales (km/h)", 0, 120, int(round(r0.get("fc_wind_gusts_10m") or 0)))
            rain = c2.slider("Précipitations (mm/h)", 0.0, 10.0, float(round(r0.get("fc_precipitation") or 0, 1)), 0.1)
            hour = c3.slider("Heure de départ", 0, 23, int(r0["dep_hour"]))
            vis = c4.slider("Visibilité (m)", 200, 24000, int(r0.get("fc_visibility") or 24000), 200) \
                if pd.notna(r0.get("fc_visibility")) else None
            sc = {"wind_gust_kmh": gust, "precipitation_mm_h": rain, "departure_hour": hour}
            if vis is not None:
                sc["visibility_m"] = vis
            res = simulate(model, row, sc)
            m1, m2, m3 = st.columns(3)
            m1.metric("Risque de référence", f"{res['baseline_probability']:.0%}", res["baseline_level"],
                      delta_color="off")
            m2.metric("Risque simulé", f"{res['scenario_probability']:.0%}", f"{res['delta'] * 100:+.1f} pts")
            m3.metric("Niveau simulé", res["scenario_level"])
            sw = sweep(model, row, "wind_gust_kmh", list(range(0, 121, 10)))
            st.plotly_chart(style(px.line(sw, x="wind_gust_kmh", y="probability", markers=True,
                                          title="Sensibilité du risque aux rafales (autres entrées inchangées)",
                                          color_discrete_sequence=[NAVY])
                                   .update_yaxes(tickformat=".0%", title=None)), use_container_width=True)
