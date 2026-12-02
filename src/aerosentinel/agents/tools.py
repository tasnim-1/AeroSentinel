"""Outils des agents : fonctions Python qui renvoient des FAITS issus des données.

Les agents n'inventent aucun chiffre : tout nombre cité provient d'un appel d'outil.
Chaque outil expose un schéma JSON (format « tool use » des LLM).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from .. import analytics as an
from ..config import AIRPORT_CODES, CARRIER_NAMES, RISK_LEVEL_LABELS
from ..explain import feature_label
from ..whatif import SCENARIO_KEYS, simulate
from .context import ProjectContext


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict
    func: Callable

    def schema(self) -> dict:
        return {"name": self.name, "description": self.description, "input_schema": self.parameters}


@dataclass
class ToolBox:
    tools: dict[str, Tool]
    calls: list[dict] = field(default_factory=list)

    def schemas(self) -> list[dict]:
        return [t.schema() for t in self.tools.values()]

    def call(self, name: str, **kwargs) -> dict:
        if name not in self.tools:
            result = {"error": f"Outil inconnu : {name}"}
        else:
            try:
                result = self.tools[name].func(**kwargs)
            except Exception as e:   # l'agent doit voir l'erreur, jamais l'inventer
                result = {"error": f"{type(e).__name__}: {e}"}
        self.calls.append({"name": name, "args": kwargs, "result": result})
        return result

    def reset(self) -> None:
        self.calls = []


def _obj(props: dict, required: list[str] | None = None) -> dict:
    return {"type": "object", "properties": props, "required": required or []}


def _records(df: pd.DataFrame) -> list[dict]:
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            df[c] = df[c].astype(str)
        elif hasattr(df[c], "cat"):
            df[c] = df[c].astype(str)
    return df.replace({np.nan: None}).to_dict(orient="records")


def _airport(v):
    if v is not None and v not in AIRPORT_CODES:
        raise ValueError(f"Aéroport hors périmètre : {v}. Disponibles : {AIRPORT_CODES}")
    return v


# ---------------------------------------------------------------------------
# SQL en lecture seule
# ---------------------------------------------------------------------------
_FORBIDDEN_SQL = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|detach|copy|pragma|install|load|export|import|"
    r"call|set|truncate|replace|merge|vacuum|read_csv|read_parquet|read_json|glob|http|httpfs)\b", re.I)


def validate_select_only(sql: str) -> str:
    """Autorise un unique SELECT/WITH ; lève ValueError sinon. Retourne le SQL nettoyé."""
    s = re.sub(r"--[^\n]*", " ", sql)
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S).strip()
    s = s.rstrip(";").strip()
    if ";" in s:
        raise ValueError("Une seule requête autorisée.")
    if not re.match(r"^(select|with)\b", s, re.I):
        raise ValueError("Seules les requêtes SELECT/WITH sont autorisées.")
    bad = _FORBIDDEN_SQL.search(s)
    if bad:
        raise ValueError(f"Mot-clé interdit : {bad.group(0)}")
    return s


# ---------------------------------------------------------------------------
# Agent 1 : outils descriptifs
# ---------------------------------------------------------------------------
def build_analyst_tools(ctx: ProjectContext) -> ToolBox:
    def airport_delay_ranking() -> dict:
        return {"source": "flights_integrated", "rows": _records(an.by_airport(ctx.flights))}

    def compare_airports(airport_a: str, airport_b: str) -> dict:
        _airport(airport_a), _airport(airport_b)
        return {"source": "flights_integrated",
                "rows": _records(an.compare_airports(ctx.flights, airport_a, airport_b))}

    def carrier_delay_ranking(airport: str | None = None, min_flights: int = 100) -> dict:
        _airport(airport)
        return {"source": "flights_integrated", "airport": airport,
                "rows": _records(an.by_carrier(ctx.flights, airport, min_flights))}

    def delay_by_hour(airport: str | None = None) -> dict:
        _airport(airport)
        return {"source": "flights_integrated", "airport": airport,
                "rows": _records(an.by_hour(ctx.flights, airport))}

    def delay_by_month(airport: str | None = None) -> dict:
        _airport(airport)
        return {"source": "flights_integrated", "airport": airport,
                "rows": _records(an.by_month(ctx.flights, airport))}

    def precipitation_impact(airport: str | None = None) -> dict:
        _airport(airport)
        return {"source": "flights_integrated + Open-Meteo archive (observations)", "airport": airport,
                "rows": _records(an.precipitation_impact(ctx.flights, airport))}

    def wind_impact(airport: str | None = None) -> dict:
        _airport(airport)
        return {"source": "flights_integrated + Open-Meteo archive (observations)", "airport": airport,
                "rows": _records(an.gust_impact(ctx.flights, airport))}

    def extreme_delays(n: int = 5) -> dict:
        return {"source": "flights_integrated", "rows": _records(an.extreme_delays(ctx.flights, int(n)))}

    def delay_drivers(top_k: int = 8) -> dict:
        out = {"source": "model + flights_integrated",
               "note": "Associations statistiques, pas des causes."}
        gi = ctx.global_importance()
        if gi is not None:
            out["model_importance"] = _records(gi.head(int(top_k))[["feature", "label", "group", "mean_abs_contribution"]])
        else:
            pi = ctx.permutation_importance()
            if pi is not None:
                pi = pi.head(int(top_k)).assign(label=lambda d: d["feature"].map(feature_label))
                out["model_importance"] = _records(pi[["feature", "label", "importance"]])
        out["weather_correlations"] = _records(an.weather_delay_correlations(ctx.flights).head(int(top_k)))
        return out

    def run_sql(query: str) -> dict:
        sql = validate_select_only(query)
        try:
            import duckdb
        except Exception:
            raise RuntimeError("DuckDB n'est pas installé : outil SQL indisponible (pip install duckdb).")
        con = duckdb.connect(":memory:", config={"enable_external_access": False})
        con.register("flights", ctx.flights.drop(columns=[c for c in ctx.flights.columns
                                                             if str(ctx.flights[c].dtype).startswith("datetime64[ns, ")]))
        df = con.execute(f"SELECT * FROM ({sql}) LIMIT 200").df()
        return {"source": "duckdb (table `flights`, lecture seule)", "rows": _records(df)}

    ap = {"airport": {"type": "string", "enum": AIRPORT_CODES, "description": "Code IATA (optionnel)"}}
    tools = [
        Tool("airport_delay_ranking", "Classement des aéroports par taux de retard à l'arrivée ≥ 15 min.", _obj({}), airport_delay_ranking),
        Tool("compare_airports", "Compare deux aéroports (retards, annulations).",
             _obj({"airport_a": {"type": "string", "enum": AIRPORT_CODES}, "airport_b": {"type": "string", "enum": AIRPORT_CODES}},
                  ["airport_a", "airport_b"]), compare_airports),
        Tool("carrier_delay_ranking", "Classement des compagnies par taux de retard.", _obj({**ap, "min_flights": {"type": "integer"}}), carrier_delay_ranking),
        Tool("delay_by_hour", "Taux de retard par heure locale de départ.", _obj(ap), delay_by_hour),
        Tool("delay_by_month", "Taux de retard par mois (saisonnalité).", _obj(ap), delay_by_month),
        Tool("precipitation_impact", "Taux de retard selon l'intensité des précipitations observées.", _obj(ap), precipitation_impact),
        Tool("wind_impact", "Taux de retard selon les rafales observées.", _obj(ap), wind_impact),
        Tool("extreme_delays", "Les plus gros retards.", _obj({"n": {"type": "integer"}}), extreme_delays),
        Tool("delay_drivers", "Principaux facteurs associés aux retards (modèle + corrélations météo).", _obj({"top_k": {"type": "integer"}}), delay_drivers),
        Tool("run_sql", "SELECT en lecture seule sur la table `flights` (DuckDB).", _obj({"query": {"type": "string"}}, ["query"]), run_sql),
    ]
    return ToolBox({t.name: t for t in tools})


# ---------------------------------------------------------------------------
# Agent 2 : outils prédictifs
# ---------------------------------------------------------------------------
PLAYBOOK = {
    "Météo prévue": "Consulter les prévisions aéroportuaires (TAF) et les observations (METAR) de l'aéroport "
                    "d'origine ; anticiper les besoins de dégivrage ou de séquençage ; identifier un créneau de repli.",
    "Rotation de l'avion": "Suivre la position de l'avion entrant (même n° de queue) ; si la marge d'escale est "
                           "courte, préparer une remise en rotation rapide (équipage, avitaillement, bagages) "
                           "ou étudier un échange d'appareil.",
    "État de l'aéroport (temps réel)": "Congestion en cours à l'origine : contacter le centre opérationnel pour "
                                       "les créneaux et surveiller le temps de roulage au départ.",
    "Historique de retards": "Route ou créneau fragile ces dernières semaines : prévoir une marge pour les "
                             "correspondances et informer les passagers concernés.",
    "Horaire et calendrier": "Période de pointe ou de forte affluence : renforcer la présence au sol "
                             "(enregistrement, embarquement).",
    "Vol (compagnie, route)": "Le profil compagnie/route pèse sur le risque : vérifier les contraintes "
                              "propres à ce vol (équipage, correspondances).",
}
LEVEL_ADVICE = {
    "Faible": "Surveillance standard : aucune action particulière ; revérifier si la météo ou la rotation évoluent.",
    "Modéré": "Surveillance renforcée : vérifier les points ci-dessous à T−1 h.",
    "Élevé": "Surveillance prioritaire : préparer des actions préventives dès maintenant.",
}


def recommend_actions(level: str, explanation, min_group_effect: float = 0.01) -> dict:
    groups = explanation.by_group()
    pos = groups[groups["contribution"] >= min_group_effect].head(3)
    actions = [{"famille": r["group"], "effet_points": round(r["contribution"] * 100, 1),
                "action": PLAYBOOK.get(r["group"], "")} for _, r in pos.iterrows()]
    return {"niveau": level, "consigne": LEVEL_ADVICE.get(level, ""), "actions": actions,
            "avertissement": "Pistes de surveillance déduites des facteurs statistiques du modèle ; "
                             "elles ne constituent pas un diagnostic de cause."}


def build_advisor_tools(ctx: ProjectContext) -> ToolBox:
    def _row(flight_id: str) -> pd.DataFrame:
        f = ctx.features
        r = f[f["flight_id"] == flight_id]
        if r.empty:
            raise ValueError(f"Vol introuvable dans la table de features : {flight_id}")
        return r.head(1)

    def find_flights(origin: str, date: str, carrier: str | None = None, hour: int | None = None,
                     dest: str | None = None, limit: int = 5) -> dict:
        _airport(origin)
        f = ctx.features
        m = (f["origin"] == origin) & (f["flight_date"] == pd.Timestamp(date))
        if carrier:
            m &= f["carrier"] == carrier
        if dest:
            m &= f["dest"] == dest
        sub = f[m].copy()
        if sub.empty:
            return {"source": "features_dataset", "rows": [], "n_matches": 0}
        sub["dep_hour_num"] = sub["dep_hour"]
        if hour is not None:
            sub["gap"] = (sub["dep_hour_num"] - hour).abs()
            sub = sub.sort_values(["gap", "sched_dep_utc"])
        else:
            sub = sub.sort_values("sched_dep_utc")
        cols = ["flight_id", "carrier", "flight_number", "origin", "dest", "dep_hour"]
        return {"source": "features_dataset", "n_matches": int(len(sub)),
                "rows": _records(sub.head(int(limit))[cols])}

    def predict_risk(flight_id: str) -> dict:
        r = _row(flight_id)
        m = ctx.model
        p = float(m.predict_proba(r)[0])
        out = {"source": "modèle ML calibré", "flight_id": flight_id, "model": m.model_name,
               "probability": p, "risk_level": m.risk_level(p), "base_rate": m.base_rate,
               "cutoffs": list(m.risk_cutoffs), "decision_threshold": m.threshold,
               "horizon": "2 h avant le départ programmé"}
        if bool(r["is_modeling_row"].iloc[0]):
            out["observed_outcome_replay"] = {"delayed_15min": int(r["is_delayed"].iloc[0]),
                                               "arr_delay_min": float(r["arr_delay"].iloc[0])}
        return out

    def explain_prediction(flight_id: str, top_k: int = 5) -> dict:
        r = _row(flight_id)
        e = ctx.explainer.explain(r)
        cols = ["label", "value", "group", "contribution"]
        return {"source": "valeurs de Shapley (échantillonnage de permutations), échelle de probabilité",
                "probability": e.probability, "reference_probability": e.base_probability,
                "increase_risk": _records(e.top(int(top_k), "up")[cols]),
                "decrease_risk": _records(e.top(int(top_k), "down")[cols]),
                "by_group": _records(e.by_group()),
                "note": "Contributions du modèle, pas des causes certaines."}

    def what_if(flight_id: str, scenario: dict) -> dict:
        r = _row(flight_id)
        res = simulate(ctx.model, r, scenario)
        res["source"] = "simulation du modèle"
        return res

    def recommend(flight_id: str) -> dict:
        r = _row(flight_id)
        p = float(ctx.model.predict_proba(r)[0])
        e = ctx.explainer.explain(r)
        out = recommend_actions(ctx.model.risk_level(p), e)
        out["source"] = "règles de surveillance + facteurs du modèle"
        return out

    def model_card() -> dict:
        m = ctx.model
        t = m.metrics.get("final", {}).get("test_calibrated", {})
        return {"source": "rapport d'évaluation (période de test)", "model": m.model_name,
                "train_period": m.meta.get("train_period"), "test_period": m.meta.get("test_period"),
                "test_metrics": {k: t.get(k) for k in ("roc_auc", "pr_auc", "precision", "recall", "f1", "brier", "ece")},
                "limitations": ["Probabilité, pas certitude.", "Prévisions météo historiques, pas les prévisions exactes émises à T.",
                                "Valable seulement pour les 5 aéroports et la période d'entraînement."]}

    sc_props = {k: {"type": "number", "description": v} for k, v in SCENARIO_KEYS.items()}
    tools = [
        Tool("find_flights", "Cherche des vols (aéroport d'origine, date AAAA-MM-JJ, compagnie, heure locale).",
             _obj({"origin": {"type": "string", "enum": AIRPORT_CODES}, "date": {"type": "string"},
                   "carrier": {"type": "string"}, "hour": {"type": "integer"}, "dest": {"type": "string"}},
                  ["origin", "date"]), find_flights),
        Tool("predict_risk", "Probabilité calibrée de retard ≥ 15 min à l'arrivée, 2 h avant le départ.",
             _obj({"flight_id": {"type": "string"}}, ["flight_id"]), predict_risk),
        Tool("explain_prediction", "Facteurs qui augmentent/diminuent le risque (Shapley).",
             _obj({"flight_id": {"type": "string"}, "top_k": {"type": "integer"}}, ["flight_id"]), explain_prediction),
        Tool("what_if", "Recalcule le risque pour un scénario hypothétique (vent, pluie, heure…).",
             _obj({"flight_id": {"type": "string"}, "scenario": _obj(sc_props)}, ["flight_id", "scenario"]), what_if),
        Tool("recommend_actions", "Pistes de surveillance selon le niveau de risque et les facteurs.",
             _obj({"flight_id": {"type": "string"}}, ["flight_id"]), recommend),
        Tool("model_card", "Performances et limites du modèle.", _obj({}), model_card),
    ]
    return ToolBox({t.name: t for t in tools})
