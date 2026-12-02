"""Tests du modèle, de l'explication, du what-if et des agents."""
import json
import re

import numpy as np
import pandas as pd
import pytest

from aerosentinel.agents import Orchestrator
from aerosentinel.agents import parsing as ps
from aerosentinel.agents.orchestrator import route
from aerosentinel.agents.tools import validate_select_only
from aerosentinel.explain import Explainer
from aerosentinel.modeling import (evaluate_probs, expected_calibration_error, load_model)
from aerosentinel.whatif import apply_scenario, simulate, sweep


@pytest.fixture(scope="module")
def model(project):
    return load_model(project)


@pytest.fixture(scope="module")
def sample_row(ctx):
    f = ctx.features
    return f[f["is_modeling_row"] & (f["origin"] == "JFK")].iloc[[200]]


# ------------------------------------------------------------------ modèle
def test_metrics_function_on_perfect_and_random():
    y = np.array([0, 0, 1, 1, 0, 1])
    assert evaluate_probs(y, y.astype(float))["roc_auc"] == 1.0
    assert expected_calibration_error(np.array([0, 1] * 50), np.full(100, 0.5)) == pytest.approx(0.0)


def test_trained_model_beats_trivial_baseline_on_test(project):
    m = json.loads((project.reports / "model_metrics.json").read_text())
    assert m["final"]["test_calibrated"]["roc_auc"] > 0.6          # signal planté dans les données synthétiques
    assert m["final"]["test_calibrated"]["brier"] < m["baselines"]["base_rate_constant"]["brier"]
    assert m["final"]["test_calibrated"]["ece"] < 0.05             # bien calibré


def test_probabilities_valid_and_levels(model, ctx):
    f = ctx.features.head(500)
    p = model.predict_proba(f)
    assert np.all((p >= 0) & (p <= 1))
    low, high = model.risk_cutoffs
    assert model.risk_level(low - 0.01) == "Faible" and model.risk_level(high + 0.01) == "Élevé"


def test_model_selected_on_validation_not_test(project):
    comp = pd.read_csv(project.reports / "model_comparison.csv")
    assert comp.iloc[0]["val_pr_auc"] == comp["val_pr_auc"].max()
    m = json.loads((project.reports / "model_metrics.json").read_text())
    assert m["best_model"] == comp.iloc[0]["model"]


# ------------------------------------------------------------------ explication
def test_shapley_additivity(model, sample_row):
    e = Explainer(model, n_permutations=40).explain(sample_row)
    assert abs(e.additivity_gap()) < 1e-9
    assert set(e.contributions["group"]) <= {"Météo prévue", "Historique de retards", "État de l'aéroport (temps réel)",
                                             "Rotation de l'avion", "Horaire et calendrier", "Vol (compagnie, route)"}


def test_shapley_detects_planted_signal(model, ctx):
    """Une rafale extrême doit apparaître comme facteur qui AUGMENTE le risque."""
    f = ctx.features
    row = f[f["is_modeling_row"]].iloc[[50]].copy()
    stormy, _ = apply_scenario(row, {"wind_gust_kmh": 110, "precipitation_mm_h": 8})
    e = Explainer(model, n_permutations=80).explain(stormy)
    up = e.top(8, "up")["feature"].tolist()
    assert any(x in up for x in ("fc_wind_gusts_10m", "fc_precipitation", "fc_precip_next3h", "fc_wind_speed_10m"))


# ------------------------------------------------------------------ what-if
def test_whatif_changes_only_requested_inputs(model, sample_row):
    new, changes = apply_scenario(sample_row, {"wind_gust_kmh": 80}, model)
    changed = {c["feature"] for c in changes}
    assert "fc_wind_gusts_10m" in changed
    for col in ("carrier", "origin", "inbound_delay_asof", "route_delay_rate_28d", "origin_dep_count_3h"):
        a, b = sample_row[col].iloc[0], new[col].iloc[0]
        assert (pd.isna(a) and pd.isna(b)) or a == b


def test_whatif_monotone_wind_on_average(model, ctx):
    rows = ctx.features[ctx.features["is_modeling_row"]].sample(150, random_state=0)
    calm = np.mean([simulate(model, rows.iloc[[i]], {"wind_gust_kmh": 5})["scenario_probability"] for i in range(40)])
    storm = np.mean([simulate(model, rows.iloc[[i]], {"wind_gust_kmh": 100, "precipitation_mm_h": 6})
                     ["scenario_probability"] for i in range(40)])
    assert storm > calm


def test_whatif_rejects_unknown_parameter_and_has_disclaimer(model, sample_row):
    with pytest.raises(ValueError):
        apply_scenario(sample_row, {"moon_phase": 3})
    assert "causalité" in simulate(model, sample_row, {"wind_gust_kmh": 60})["disclaimer"]
    assert len(sweep(model, sample_row, "wind_gust_kmh", [0, 50, 100])) == 3


# ------------------------------------------------------------------ parsing et routage
def test_parsing_entities():
    q = "JFK, Delta, 15 juillet 2024 à 16h30"
    assert ps.find_airports(q) == ["JFK"]
    assert ps.find_carrier(q) == "DL"
    assert str(ps.find_date(q)) == "2024-07-15"
    assert ps.find_hour(q) == (16, 30)
    assert ps.find_flight_id("analyse 20240715-DL123-JFKATL-1630 svp") == "20240715-DL123-JFKATL-1630"
    assert ps.parse_scenario("et si les rafales atteignaient 70 km/h et la pluie 4 mm") == \
        {"wind_gust_kmh": 70.0, "precipitation_mm_h": 4.0}


def test_routing():
    assert route("Compare JFK et ATL") == "analyst"
    assert route("Quels aéroports ont le plus de retards ?") == "analyst"
    assert route("Quel est le risque de ce vol ?") == "advisor"
    assert route("JFK, Delta, 15 juillet 2024 à 16h30") == "advisor"
    assert route("x", flight_id="20240715-DL1-JFKATL-1630") == "advisor"


# ------------------------------------------------------------------ SQL en lecture seule
@pytest.mark.parametrize("sql", ["DROP TABLE flights", "SELECT 1; DELETE FROM flights", "UPDATE flights SET a=1",
                                 "COPY flights TO '/tmp/x'", "SELECT * FROM read_csv('/etc/passwd')",
                                 "PRAGMA database_list", "ATTACH 'x.db'", "INSTALL httpfs"])
def test_sql_guard_blocks_dangerous_statements(sql):
    with pytest.raises(ValueError):
        validate_select_only(sql)


def test_sql_guard_allows_select():
    assert validate_select_only("SELECT origin, COUNT(*) FROM flights GROUP BY 1;").startswith("SELECT")
    assert validate_select_only("WITH a AS (SELECT 1) SELECT * FROM a").startswith("WITH")


# ------------------------------------------------------------------ agents : fidélité aux données
def _numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:[.,]\d+)?", text))


def test_analyst_numbers_come_from_tool_results(ctx):
    orch = Orchestrator(ctx, use_llm=False)
    r = orch.ask("Quels aéroports ont connu le plus de retards ?")
    assert [c["name"] for c in r.tool_calls] == ["airport_delay_ranking"]
    rows = r.tool_calls[0]["result"]["rows"]
    top = rows[0]
    assert top["airport"] in r.text and f"{top['delay_rate'] * 100:.1f}" in r.text
    assert top["delay_rate"] == max(x["delay_rate"] for x in rows)
    # vérité terrain recalculée indépendamment
    fl = ctx.flights
    c = fl[(fl["cancelled"] == 0) & (fl["diverted"] == 0) & fl["arr_delay"].notna()]
    truth = (c.assign(l=c["arr_delay"] >= 15).groupby("origin")["l"].mean()).idxmax()
    assert top["airport"] == truth


def test_analyst_compare_airports(ctx):
    r = Orchestrator(ctx, use_llm=False).ask("Compare JFK et ATL")
    res = r.tool_calls[0]["result"]["rows"]
    assert {x["airport"] for x in res} == {"JFK", "ATL"}
    assert "JFK vs ATL" in r.text


def test_advisor_returns_calibrated_risk_with_explanation_and_disclaimer(ctx):
    f = ctx.features
    fid = f[f["is_modeling_row"]].iloc[300]["flight_id"]
    r = Orchestrator(ctx, use_llm=False).ask("Quel est le risque de ce vol ?", flight_id=fid)
    names = [c["name"] for c in r.tool_calls]
    assert {"predict_risk", "explain_prediction", "recommend_actions"} <= set(names)
    prob = r.tool_calls[names.index("predict_risk")]["result"]["probability"]
    assert f"{prob * 100:.0f} %" in r.text
    assert "pas une certitude" in r.text and "associations" in r.text


def test_advisor_cannot_invent_unknown_flight(ctx):
    r = Orchestrator(ctx, use_llm=False).ask("Risque du vol 20240101-ZZ999-JFKATL-0000", )
    assert "introuvable" in r.text.lower() or "impossible" in r.text.lower()
    assert "risque estimé" not in r.text.lower()       # aucune probabilité inventée
    assert not any(c["name"] == "explain_prediction" and "error" not in c["result"] for c in r.tool_calls)


def test_advisor_asks_for_missing_info(ctx):
    r = Orchestrator(ctx, use_llm=False).ask("Quel est le risque de ce vol ?")
    assert "identifiant" in r.text and not r.tool_calls


def test_advisor_natural_language_flight_and_whatif(ctx):
    f = ctx.features
    row = f[f["is_modeling_row"] & (f["origin"] == "JFK")].iloc[400]
    d = row["flight_date"]
    q = (f"JFK, {row['carrier']}, {d.day} {['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'][d.month-1]} "
         f"{d.year} à {int(row['dep_hour'])}h00 : et si les rafales atteignaient 90 km/h ?")
    r = Orchestrator(ctx, use_llm=False).ask(q)
    names = [c["name"] for c in r.tool_calls]
    assert "find_flights" in names and "what_if" in names
    assert "Simulation what-if" in r.text and "causalité" in r.text


def test_synthetic_banner_is_shown(ctx):
    assert ctx.is_synthetic
    r = Orchestrator(ctx, use_llm=False).ask("Quels aéroports ont connu le plus de retards ?")
    assert "synthétiques" in r.text


def test_sql_tool_is_read_only_through_toolbox(ctx):
    orch = Orchestrator(ctx, use_llm=False)
    out = orch.analyst.toolbox.call("run_sql", query="DROP TABLE flights")
    assert "error" in out
