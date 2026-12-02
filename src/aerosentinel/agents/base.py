"""Briques communes : réponse d'agent, boucle LLM optionnelle avec outils."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from .tools import ToolBox


@dataclass
class AgentResponse:
    agent: str
    text: str
    tool_calls: list[dict] = field(default_factory=list)
    mode: str = "rules"            # "rules" | "llm"
    flight_id: str | None = None
    data: dict = field(default_factory=dict)

    @property
    def sources(self) -> list[str]:
        out = []
        for c in self.tool_calls:
            s = c["result"].get("source") if isinstance(c.get("result"), dict) else None
            if s and s not in out:
                out.append(s)
        return out


def pct(x: float, digits: int = 0) -> str:
    return f"{x * 100:.{digits}f} %"


def llm_available() -> bool:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return False
    try:
        import anthropic  # noqa: F401
        return True
    except Exception:
        return False


GUARDRAILS = (
    "Règles impératives : (1) tout chiffre cité doit provenir d'un appel d'outil de cette conversation ; "
    "(2) n'invente jamais une prédiction, une statistique ou une cause ; (3) les facteurs du modèle sont des "
    "associations, pas des causes certaines ; (4) si un outil échoue ou ne renvoie rien, dis-le ; "
    "(5) réponds en français, de façon concise et structurée ; (6) rappelle qu'une simulation what-if "
    "n'est ni une preuve de causalité ni une prévision météo."
)


def run_llm_tool_loop(system: str, question: str, toolbox: ToolBox, model: str | None = None,
                      max_turns: int = 6) -> str:
    """Boucle d'agent avec l'API Anthropic (tool use). Nécessite `anthropic` + ANTHROPIC_API_KEY."""
    import anthropic

    client = anthropic.Anthropic()
    model = model or os.environ.get("AEROSENTINEL_LLM_MODEL", "claude-sonnet-4-5")
    messages = [{"role": "user", "content": question}]
    for _ in range(max_turns):
        resp = client.messages.create(model=model, max_tokens=1500, system=f"{system}\n\n{GUARDRAILS}",
                                      tools=toolbox.schemas(), messages=messages)
        if resp.stop_reason != "tool_use":
            return "".join(b.text for b in resp.content if b.type == "text").strip()
        messages.append({"role": "assistant", "content": resp.content})
        results = []
        for b in resp.content:
            if b.type == "tool_use":
                out = toolbox.call(b.name, **b.input)
                results.append({"type": "tool_result", "tool_use_id": b.id,
                                "content": json.dumps(out, default=str, ensure_ascii=False)[:12000]})
        messages.append({"role": "user", "content": results})
    return "Je n'ai pas pu conclure dans le nombre d'étapes autorisé."
