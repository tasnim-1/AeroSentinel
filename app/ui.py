"""Composants visuels partagés du dashboard AeroSentinel AI.

L'objectif : une interface « tour de contrôle » lisible en 5 secondes lors d'une démo,
sans toucher à la logique métier (toutes les valeurs affichées viennent des modules
`analytics`, `agents`, `modeling` et `whatif`).
"""
from __future__ import annotations

import html

import streamlit as st

NAVY = "#0b2545"
CYAN = "#3fd0d4"
ORANGE = "#ff9d4d"
GREEN = "#37d39b"
RED = "#ff5c6c"
TEXT = "#e8f2fb"
MUTED = "#9bb4c9"

CSS = """
<style>
:root { --as-cyan:#3fd0d4; --as-orange:#ff9d4d; --as-green:#37d39b; --as-red:#ff5c6c; }
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d2b44 0%, #071624 70%);
    border-right: 1px solid rgba(63,208,212,.22);
}
section[data-testid="stSidebar"] h1 { color: var(--as-cyan); letter-spacing:.5px; }
.as-hero {
    padding: 26px 30px; border-radius: 16px; margin: 6px 0 20px;
    background: radial-gradient(circle at 88% 15%, rgba(63,208,212,.22), transparent 45%),
                linear-gradient(120deg,#0e3451 0%,#0a2035 60%,#081a2b 100%);
    border: 1px solid rgba(63,208,212,.35);
    box-shadow: 0 12px 34px rgba(0,0,0,.22);
}
.as-hero-kicker { color:var(--as-cyan); font-size:.72rem; font-weight:700;
    letter-spacing:3px; text-transform:uppercase; margin-bottom:8px; }
.as-hero h1 { margin:0; font-size:2rem; letter-spacing:-.5px; color:#fff; }
.as-hero p { margin:10px 0 0; color:#c2d7e8; font-size:.96rem; max-width:820px; }
.as-chips { margin-top:16px; display:flex; flex-wrap:wrap; gap:8px; }
.as-chip { display:inline-block; padding:5px 12px; border-radius:999px; font-size:.75rem;
    background:rgba(63,208,212,.12); border:1px solid rgba(63,208,212,.35); color:var(--as-cyan); }
.as-chip.warn { background:rgba(255,157,77,.12); border-color:rgba(255,157,77,.45); color:var(--as-orange); }
.as-section { margin:14px 0 12px; padding-left:12px; border-left:3px solid var(--as-cyan); }
.as-section-kicker { color:var(--as-cyan); font-size:.7rem; letter-spacing:2.4px; font-weight:700; text-transform:uppercase; }
.as-section h2 { margin:2px 0 0; font-size:1.35rem; }
.as-section p { margin:4px 0 0; color:#9bb4c9; font-size:.85rem; }
.as-kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin:12px 0 18px; }
.as-kpi { background:rgba(16,40,61,.85); border:1px solid rgba(155,180,201,.18);
    border-top:3px solid var(--as-cyan); border-radius:12px; padding:14px 16px; }
.as-kpi .label { color:#9bb4c9; font-size:.74rem; text-transform:uppercase; letter-spacing:1px; }
.as-kpi .value { font-size:1.7rem; font-weight:700; color:#fff; margin-top:5px; line-height:1.1; }
.as-kpi .sub { font-size:.72rem; color:#7895ad; margin-top:4px; }
.as-kpi.orange { border-top-color:var(--as-orange); }
.as-kpi.green  { border-top-color:var(--as-green); }
.as-kpi.red    { border-top-color:var(--as-red); }
.as-agent-head { border-radius:12px 12px 0 0; padding:12px 16px; margin-bottom:0;
    border:1px solid rgba(155,180,201,.2); border-bottom:none; }
.as-agent-head.analyst { background:linear-gradient(90deg,rgba(63,208,212,.2),rgba(63,208,212,.04));
    border-left:4px solid var(--as-cyan); }
.as-agent-head.advisor { background:linear-gradient(90deg,rgba(255,157,77,.2),rgba(255,157,77,.04));
    border-left:4px solid var(--as-orange); }
.as-agent-head b { color:#fff; font-size:.98rem; }
.as-agent-head .role { display:block; color:#9bb4c9; font-size:.74rem; margin-top:3px; }
.as-agent-body { border:1px solid rgba(155,180,201,.2); border-top:none; border-radius:0 0 12px 12px;
    padding:10px 16px 14px; background:rgba(7,22,36,.55); margin-bottom:12px; }
.as-tool { display:inline-block; font-family:monospace; font-size:.68rem; padding:3px 8px; border-radius:6px;
    background:rgba(63,208,212,.1); border:1px solid rgba(63,208,212,.25); color:var(--as-cyan); margin:2px 3px 0 0; }
.as-note { color:#9bb4c9; font-size:.78rem; }
.as-status { font-size:.76rem; color:#9bb4c9; line-height:1.7; }
.as-status b { color:#e8f2fb; }
</style>
"""


def apply_theme() -> None:
    """Injecte la feuille de style (une seule fois par rerun Streamlit)."""
    st.markdown(CSS, unsafe_allow_html=True)


def hero(kicker: str, title: str, subtitle: str, chips: list[tuple[str, bool]] | None = None) -> None:
    chips_html = ""
    for label, warn in chips or []:
        cls = "as-chip warn" if warn else "as-chip"
        chips_html += f'<span class="{cls}">{html.escape(str(label))}</span>'
    st.markdown(
        f'<div class="as-hero"><div class="as-hero-kicker">{html.escape(kicker)}</div>'
        f'<h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p>'
        f'<div class="as-chips">{chips_html}</div></div>',
        unsafe_allow_html=True,
    )


def section(kicker: str, title: str, subtitle: str | None = None) -> None:
    sub = f"<p>{html.escape(subtitle)}</p>" if subtitle else ""
    st.markdown(
        f'<div class="as-section"><div class="as-section-kicker">{html.escape(kicker)}</div>'
        f'<h2>{html.escape(title)}</h2>{sub}</div>', unsafe_allow_html=True
    )


def kpis(items: list[tuple[str, str, str, str]]) -> None:
    """items = (libellé, valeur, sous-texte, couleur cyan|orange|green|red)."""
    cards = ""
    for label, value, sub, color in items:
        cards += (
            f'<div class="as-kpi {html.escape(color)}"><div class="label">{html.escape(str(label))}</div>'
            f'<div class="value">{html.escape(str(value))}</div>'
            f'<div class="sub">{html.escape(str(sub))}</div></div>'
        )
    st.markdown(f'<div class="as-kpis">{cards}</div>', unsafe_allow_html=True)


def agent_profiles() -> None:
    """Deux cartes présentant les agents et leurs outils, avant le chat."""
    a, b = st.columns(2)
    with a:
        st.markdown(
            '<div class="as-agent-head analyst"><b>🛰️ Agent 1 · Flight & Weather Analyst</b>'
            '<span class="role">Statistiques réelles — classements, comparaisons, météo, SQL en lecture seule</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="as-agent-body as-note">Outils : airport_delay_ranking · compare_airports · '
                    'delay_by_hour · precipitation_impact · wind_impact · delay_drivers · run_sql</div>',
                    unsafe_allow_html=True)
    with b:
        st.markdown(
            '<div class="as-agent-head advisor"><b>🧠 Agent 2 · ML Risk & Decision Advisor</b>'
            '<span class="role">Risque calibré — explications Shapley, surveillance, simulations what-if</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="as-agent-body as-note">Outils : find_flights · predict_risk · '
                    'explain_prediction · recommend_actions · what_if</div>',
                    unsafe_allow_html=True)


def tool_chips(calls: list[dict]) -> str:
    if not calls:
        return "aucun outil appelé"
    return " ".join(
        f'<span class="as-tool">{html.escape(str(c.get("name", "outil")))}</span>' for c in calls
    )


def agent_panel(resp, which: str) -> None:
    """Affiche une réponse d'agent dans un cadre identifié (analyst | advisor)."""
    cls = "analyst" if which == "analyst" else "advisor"
    icon = "🛰️" if cls == "analyst" else "🧠"
    role = ("Analyse descriptive · données réelles" if cls == "analyst"
            else "Risque, explications, décision")
    st.markdown(
        f'<div class="as-agent-head {cls}"><b>{icon} {html.escape(resp.agent)}</b>'
        f'<span class="role">{role} · mode {html.escape(resp.mode)}</span></div>',
        unsafe_allow_html=True,
    )
    st.markdown(resp.text)
    st.markdown(f'<div class="as-agent-body"><span class="as-note">Outils : </span>'
                f'{tool_chips(resp.tool_calls)}</div>', unsafe_allow_html=True)
