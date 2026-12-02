"""Agent 2 — ML Risk & Decision Advisor (prédiction + explication + actions)."""
from __future__ import annotations

import pandas as pd

from . import parsing as ps
from .base import AgentResponse, llm_available, pct, run_llm_tool_loop
from .context import ProjectContext
from .tools import ToolBox, build_advisor_tools
from ..whatif import SCENARIO_KEYS

SYSTEM = ("Tu es l'agent « ML Risk & Decision Advisor » d'AeroSentinel AI. Pour un vol donné tu "
          "interroges le modèle, récupères les explications, interprètes le niveau de risque et proposes "
          "des actions de SURVEILLANCE. Tu ne peux pas inventer de prédiction ni affirmer une cause certaine. "
          "Commence par `find_flights` si l'utilisateur ne donne pas d'identifiant de vol.")

DISCLAIMER = ("_Probabilité estimée par un modèle statistique 2 h avant le départ, pas une certitude. "
              "Les facteurs sont des associations apprises, pas des causes établies._")


class AdvisorAgent:
    name = "ML Risk & Decision Advisor"

    def __init__(self, ctx: ProjectContext, use_llm: bool | None = None):
        self.ctx = ctx
        self.toolbox: ToolBox = build_advisor_tools(ctx)
        self.use_llm = llm_available() if use_llm is None else use_llm

    # ------------------------------------------------------------------
    def answer(self, question: str, flight_id: str | None = None) -> AgentResponse:
        self.toolbox.reset()
        if not self.ctx.has_model:
            return AgentResponse(self.name, "Le modèle n'est pas entraîné : lance d'abord "
                                 "`python scripts/run_pipeline.py --from train`.", [], "rules")
        if self.use_llm:
            try:
                q = question if not flight_id else f"{question}\n(Vol sélectionné : {flight_id})"
                text = run_llm_tool_loop(SYSTEM, q, self.toolbox)
                return AgentResponse(self.name, text, list(self.toolbox.calls), "llm", flight_id)
            except Exception as e:
                self.toolbox.reset()
                r = self._rules(question, flight_id)
                r.text = f"_(LLM indisponible : {type(e).__name__} — mode à règles)_\n\n" + r.text
                return r
        return self._rules(question, flight_id)

    # ------------------------------------------------------------------
    def resolve_flight(self, question: str, flight_id: str | None = None):
        """Retourne (flight_id, message d'erreur | None)."""
        fid = flight_id or ps.find_flight_id(question)
        if fid:
            return fid, None
        airports = ps.find_airports(question)
        d = ps.find_date(question)
        if not airports or not d:
            return None, ("Pour analyser un vol, donne-moi son identifiant (ex. `20240715-DL123-JFKATL-1630`) "
                          "ou : aéroport d'origine, date et heure de départ (ex. « JFK, Delta, 15 juillet 2024 à 16h30 »).")
        h = ps.find_hour(question)
        res = self.toolbox.call("find_flights", origin=airports[0], date=str(d),
                                carrier=ps.find_carrier(question), hour=h[0] if h else None,
                                dest=airports[1] if len(airports) > 1 else None, limit=1)
        if "error" in res:
            return None, f"Recherche impossible : {res['error']}"
        if not res["rows"]:
            return None, ("Aucun vol ne correspond dans les données (le projet couvre 2024 et les aéroports "
                          "ATL, ORD, DFW, DEN, JFK). Essaie une autre date ou une autre compagnie.")
        return res["rows"][0]["flight_id"], None

    def _rules(self, question: str, flight_id: str | None) -> AgentResponse:
        tb = self.toolbox
        fid, err = self.resolve_flight(question, flight_id)
        if err:
            return AgentResponse(self.name, err, list(tb.calls), "rules")

        pred = tb.call("predict_risk", flight_id=fid)
        if "error" in pred:
            return AgentResponse(self.name, f"Je n'ai pas pu calculer le risque : {pred['error']}",
                                 list(tb.calls), "rules", fid)
        exp = tb.call("explain_prediction", flight_id=fid, top_k=4)
        rec = tb.call("recommend_actions", flight_id=fid)

        p = pred["probability"]
        lvl = pred["risk_level"]
        icon = {"Faible": "🟢", "Modéré": "🟠", "Élevé": "🔴"}.get(lvl, "")
        lines = [f"### Vol `{fid}`", "",
                 f"{icon} **Risque estimé de retard à l'arrivée ≥ 15 min : {pct(p)}** — niveau **{lvl}**",
                 f"_(taux moyen d'entraînement : {pct(pred['base_rate'])})_", ""]
        if "error" not in exp:
            lines.append("**Facteurs qui augmentent le risque :**")
            ups = exp["increase_risk"]
            lines += [f"- {r['label']} ({r['value']}) : +{r['contribution'] * 100:.1f} pts" for r in ups] or ["- aucun facteur marquant"]
            lines.append("\n**Facteurs qui le diminuent :**")
            downs = exp["decrease_risk"]
            lines += [f"- {r['label']} ({r['value']}) : {r['contribution'] * 100:.1f} pts" for r in downs] or ["- aucun facteur marquant"]
        if "error" not in rec:
            lines += ["", f"**Recommandation ({lvl}) :** {rec['consigne']}"]
            lines += [f"- **{a['famille']}** ({a['effet_points']:+.1f} pts) : {a['action']}" for a in rec["actions"]]

        sc = ps.parse_scenario(ps.split_whatif(question)[1] or "")
        data = {"prediction": pred}
        if sc:
            wi = tb.call("what_if", flight_id=fid, scenario=sc)
            if "error" in wi:
                lines += ["", f"_Simulation impossible : {wi['error']}_"]
            else:
                labels = ", ".join(f"{SCENARIO_KEYS[k]} = {v:g}" for k, v in sc.items())
                lines += ["", f"**Simulation what-if** ({labels}) : {pct(wi['baseline_probability'])} → "
                          f"**{pct(wi['scenario_probability'])}** ({wi['delta'] * 100:+.1f} pts, niveau {wi['scenario_level']}).",
                          f"_{wi['disclaimer']}_"]
            data["what_if"] = wi
        if "observed_outcome_replay" in pred:
            o = pred["observed_outcome_replay"]
            lines += ["", f"_Rejeu historique : ce vol a finalement eu {o['arr_delay_min']:+.0f} min à l'arrivée "
                      f"({'retard ≥ 15 min' if o['delayed_15min'] else 'pas de retard significatif'})._"]
        lines += ["", DISCLAIMER]
        if self.ctx.is_synthetic:
            lines += ["", "> ⚠️ Données synthétiques de test : résultat non représentatif du trafic réel."]
        return AgentResponse(self.name, "\n".join(lines), list(tb.calls), "rules", fid, data)
