"""Agent 1 — Flight & Weather Analyst (analyse descriptive)."""
from __future__ import annotations

import re

import pandas as pd

from ..config import AIRPORTS
from . import parsing as ps
from .base import AgentResponse, llm_available, pct, run_llm_tool_loop
from .context import ProjectContext
from .tools import ToolBox, build_analyst_tools

SYSTEM = ("Tu es l'agent « Flight & Weather Analyst » d'AeroSentinel AI. Tu réponds à des questions "
          "descriptives sur les retards de vols et la météo (BTS + Open-Meteo, 2024, aéroports ATL, ORD, "
          "DFW, DEN, JFK) en appelant UNIQUEMENT tes outils. Tu ne prédis pas le risque d'un vol précis "
          "(c'est le rôle de l'autre agent).")

MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
             "octobre", "novembre", "décembre"]


def _banner(ctx: ProjectContext) -> str:
    return ("\n\n> ⚠️ Données synthétiques de test : ces chiffres ne décrivent pas le trafic réel."
            if ctx.is_synthetic else "")


class AnalystAgent:
    name = "Flight & Weather Analyst"

    def __init__(self, ctx: ProjectContext, use_llm: bool | None = None):
        self.ctx = ctx
        self.toolbox: ToolBox = build_analyst_tools(ctx)
        self.use_llm = llm_available() if use_llm is None else use_llm

    # ------------------------------------------------------------------
    def answer(self, question: str) -> AgentResponse:
        self.toolbox.reset()
        if self.use_llm:
            try:
                text = run_llm_tool_loop(SYSTEM, question, self.toolbox)
                return AgentResponse(self.name, text + _banner(self.ctx), list(self.toolbox.calls), "llm")
            except Exception as e:  # repli propre vers le mode à règles
                note = f"_(LLM indisponible : {type(e).__name__} — mode à règles)_\n\n"
                self.toolbox.reset()
                r = self._rules(question)
                r.text = note + r.text
                return r
        return self._rules(question)

    # ------------------------------------------------------------------
    def _rules(self, q: str) -> AgentResponse:
        low = q.lower()
        airports = ps.find_airports(q)
        carrier = ps.find_carrier(q)
        tb = self.toolbox
        lines: list[str]

        if len(airports) >= 2 and re.search(r"compar|vs|versus|différence|difference|contre", low):
            res = tb.call("compare_airports", airport_a=airports[0], airport_b=airports[1])
            lines = self._fmt_compare(res)
        elif re.search(r"précip|precip|pluie|rain|neige|snow", low):
            res = tb.call("precipitation_impact", airport=airports[0] if airports else None)
            lines = self._fmt_bins(res, "précipitations observées")
        elif re.search(r"vent|rafale|wind|gust", low):
            res = tb.call("wind_impact", airport=airports[0] if airports else None)
            lines = self._fmt_bins(res, "rafales observées")
        elif re.search(r"facteur|driver|cause|pourquoi|expliqu|variable|importan", low):
            res = tb.call("delay_drivers")
            lines = self._fmt_drivers(res)
        elif re.search(r"heure|hour|créneau|creneau|moment de la journée", low):
            res = tb.call("delay_by_hour", airport=airports[0] if airports else None)
            lines = self._fmt_peak(res, "heure", "h")
        elif re.search(r"mois|saison|season|month|été|hiver|summer|winter", low):
            res = tb.call("delay_by_month", airport=airports[0] if airports else None)
            lines = self._fmt_peak(res, "mois", "")
        elif re.search(r"compagnie|airline|carrier|delta|american|united|southwest|jetblue", low):
            res = tb.call("carrier_delay_ranking", airport=airports[0] if airports else None, min_flights=100)
            lines = self._fmt_carriers(res)
            if carrier:
                lines = [l for l in lines if True]
        elif re.search(r"extrême|extreme|pire|plus gros|maximum|record", low):
            res = tb.call("extreme_delays", n=5)
            lines = self._fmt_extremes(res)
        elif re.search(r"classement|aéroport|aeroport|airport|plus de retard|le plus", low) or airports:
            res = tb.call("airport_delay_ranking")
            lines = self._fmt_airports(res)
        else:
            lines = ["Je peux analyser : le classement des aéroports et des compagnies, les retards par heure "
                     "ou par mois, l'effet des précipitations et du vent, les principaux facteurs, "
                     "ou comparer deux aéroports (ex. « Compare JFK et ATL »)."]
            return AgentResponse(self.name, "\n".join(lines), [], "rules")

        if isinstance(res, dict) and "error" in res:
            return AgentResponse(self.name, f"Je n'ai pas pu obtenir ce chiffre : {res['error']}",
                                 list(tb.calls), "rules")
        return AgentResponse(self.name, "\n".join(lines) + _banner(self.ctx), list(tb.calls), "rules")

    # ---- mise en forme (tous les chiffres viennent du résultat d'outil) ----
    def _fmt_airports(self, res):
        rows = res["rows"]
        out = ["**Taux de retard à l'arrivée ≥ 15 min, par aéroport de départ :**"]
        out += [f"{i}. **{r['airport']}** — {pct(r['delay_rate'], 1)} ({r['flights']:,} vols, "
                f"retard moyen {r['avg_arr_delay']:.1f} min)" for i, r in enumerate(rows, 1)]
        out.append(f"\n**{rows[0]['airport']}** enregistre le plus de retards en proportion, "
                   f"**{rows[-1]['airport']}** le moins.")
        return out

    def _fmt_compare(self, res):
        a, b = res["rows"]
        out = [f"**{a['airport']} vs {b['airport']}**",
               f"- Taux de retard : {pct(a['delay_rate'], 1)} vs {pct(b['delay_rate'], 1)}",
               f"- Retard moyen : {a['avg_arr_delay']:.1f} min vs {b['avg_arr_delay']:.1f} min",
               f"- 90ᵉ percentile : {a['p90_arr_delay']:.0f} min vs {b['p90_arr_delay']:.0f} min",
               f"- Vols analysés : {a['flights']:,} vs {b['flights']:,}"]
        diff = (a["delay_rate"] - b["delay_rate"]) * 100
        who = a["airport"] if diff > 0 else b["airport"]
        out.append(f"\n**{who}** a le taux de retard le plus élevé (écart de {abs(diff):.1f} points).")
        return out

    def _fmt_carriers(self, res):
        rows = res["rows"]
        where = f" au départ de {res['airport']}" if res.get("airport") else ""
        out = [f"**Compagnies{where} (taux de retard ≥ 15 min) :**"]
        out += [f"{i}. **{r['carrier_name']}** — {pct(r['delay_rate'], 1)} ({r['flights']:,} vols)"
                for i, r in enumerate(rows, 1)]
        return out

    def _fmt_peak(self, res, label, suffix):
        rows = res["rows"]
        key = "hour" if "hour" in rows[0] else "month"
        top = max(rows, key=lambda r: r["delay_rate"])
        low = min(rows, key=lambda r: r["delay_rate"])
        name = (lambda v: f"{int(v)}{suffix}") if key == "hour" else (lambda v: MONTHS_FR[int(v) - 1])
        where = f" ({res['airport']})" if res.get("airport") else ""
        return [f"**Retards par {label}{where} :**",
                f"- Le plus à risque : **{name(top[key])}** ({pct(top['delay_rate'], 1)})",
                f"- Le moins à risque : **{name(low[key])}** ({pct(low['delay_rate'], 1)})",
                f"- Écart : {abs(top['delay_rate'] - low['delay_rate']) * 100:.1f} points de pourcentage"]

    def _fmt_bins(self, res, what):
        rows = res["rows"]
        out = [f"**Taux de retard selon les {what} :**"]
        out += [f"- {r['bin']} : {pct(r['delay_rate'], 1)} ({r['flights']:,} vols)" for r in rows]
        if len(rows) >= 2:
            out.append(f"\nEntre la classe la plus calme et la plus forte, le taux passe de "
                       f"{pct(rows[0]['delay_rate'], 1)} à {pct(rows[-1]['delay_rate'], 1)}. "
                       "*Association observée, pas une preuve de causalité.*")
        return out

    def _fmt_drivers(self, res):
        out = ["**Principaux facteurs associés aux retards :**"]
        imp = res.get("model_importance") or []
        if imp:
            out.append("_Selon le modèle prédictif :_")
            out += [f"- {r['label']}" for r in imp[:6]]
        cor = res.get("weather_correlations") or []
        if cor:
            out.append("_Corrélations (Spearman) météo ↔ retard :_")
            out += [f"- {r['variable']} : ρ = {r['spearman_vs_arr_delay']:.3f}" for r in cor[:4]]
        out.append("\n*Ce sont des associations statistiques, pas des causes établies.*")
        return out

    def _fmt_extremes(self, res):
        out = ["**Retards les plus extrêmes :**"]
        for r in res["rows"]:
            out.append(f"- {r['flight_id']} : {r['arr_delay']:.0f} min")
        return out
