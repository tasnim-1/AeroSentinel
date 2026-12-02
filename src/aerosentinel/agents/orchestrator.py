"""Orchestrateur : route chaque question vers l'agent adapté et enchaîne les deux si besoin."""
from __future__ import annotations

import re

from . import parsing as ps
from .advisor import AdvisorAgent
from .analyst import AnalystAgent
from .base import AgentResponse
from .context import ProjectContext

PREDICTIVE_RE = re.compile(
    r"risque|probabilit|prédi|predi|ce vol|this flight|vol\b.*\b(à|a)\s*\d|recommand|que faire|"
    r"what[- ]if|et si|simul|scénario|scenario|expliqu\w* (ce|le) (vol|risque)|pourquoi ce vol|délai (probable)?",
    re.IGNORECASE)


def route(question: str, flight_id: str | None = None) -> str:
    """'advisor' si la question porte sur UN vol / une prédiction, sinon 'analyst'."""
    if flight_id or ps.find_flight_id(question):
        return "advisor"
    if PREDICTIVE_RE.search(question):
        return "advisor"
    if ps.find_airports(question) and ps.find_date(question) and ps.find_hour(question):
        return "advisor"
    return "analyst"


class Orchestrator:
    def __init__(self, ctx: ProjectContext, use_llm: bool | None = None):
        self.ctx = ctx
        self.analyst = AnalystAgent(ctx, use_llm)
        self.advisor = AdvisorAgent(ctx, use_llm)

    def ask(self, question: str, flight_id: str | None = None) -> AgentResponse:
        question = question.strip()
        if not question:
            return AgentResponse("Orchestrator", "Pose une question sur les retards ou sur un vol précis.")
        target = route(question, flight_id)
        resp = (self.advisor.answer(question, flight_id) if target == "advisor"
                else self.analyst.answer(question))
        resp.data["routed_to"] = target
        return resp

    def briefing(self, flight_id: str) -> list[AgentResponse]:
        """Les deux agents collaborent : contexte statistique (Agent 1) puis risque du vol (Agent 2)."""
        feats = self.ctx.features
        row = feats[feats["flight_id"] == flight_id]
        out = []
        if not row.empty:
            origin = row["origin"].iloc[0]
            ctx_resp = self.analyst.answer(f"Retards par heure à {origin}")
            ctx_resp.text = f"**Contexte {origin} (Agent 1)**\n\n" + ctx_resp.text
            out.append(ctx_resp)
        out.append(self.advisor.answer("Analyse ce vol", flight_id))
        return out
