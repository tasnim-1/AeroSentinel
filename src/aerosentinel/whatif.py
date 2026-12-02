"""Phase 8 — What-if Analysis & Decision Support.

On modifie les variables d'entrée d'un vol (vent, pluie, heure de départ…) et on
recalcule la probabilité du modèle.

⚠️ Ce sont des SIMULATIONS DU MODÈLE : ni une preuve de causalité, ni une prévision
météo réelle. Les variables non modifiées (état de l'aéroport, vol précédent…)
restent figées à leur valeur observée.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import PEAK_HOURS
from .modeling import RiskModel

DISCLAIMER = ("Simulation du modèle : elle montre comment la probabilité estimée réagit à un "
              "changement d'entrée, sans prouver de causalité ni prévoir la météo réelle. "
              "Les autres variables (état de l'aéroport, vol précédent…) restent inchangées.")

SCENARIO_KEYS = {
    "wind_gust_kmh": "Rafales (km/h)", "wind_gust_factor": "Rafales × facteur",
    "wind_speed_kmh": "Vent moyen (km/h)", "precipitation_mm_h": "Précipitations (mm/h)",
    "precipitation_factor": "Précipitations × facteur", "snowfall_cm_h": "Neige (cm/h)",
    "visibility_m": "Visibilité (m)", "departure_hour": "Heure de départ (locale)",
}


def apply_scenario(row: pd.DataFrame, scenario: dict, model: RiskModel | None = None):
    """Retourne (nouvelle ligne, liste des changements appliqués)."""
    unknown = set(scenario) - set(SCENARIO_KEYS)
    if unknown:
        raise ValueError(f"Paramètre(s) de scénario inconnu(s) : {sorted(unknown)}. "
                         f"Autorisés : {sorted(SCENARIO_KEYS)}")
    r = row.copy().reset_index(drop=True)
    changes = []

    def get(col, default=0.0):
        v = r.at[0, col] if col in r.columns else np.nan
        return default if pd.isna(v) else float(v)

    def setv(col, val):
        if col in r.columns:
            old = r.at[0, col]
            r[col] = r[col].astype(float) if r[col].dtype != object else r[col]
            r.at[0, col] = val
            changes.append({"feature": col, "avant": None if pd.isna(old) else float(old), "après": float(val)})

    if "wind_gust_factor" in scenario:
        scenario = {**scenario, "wind_gust_kmh": get("fc_wind_gusts_10m") * scenario["wind_gust_factor"]}
    if "precipitation_factor" in scenario:
        scenario = {**scenario, "precipitation_mm_h": get("fc_precipitation") * scenario["precipitation_factor"]}

    if "wind_gust_kmh" in scenario:
        g = max(0.0, float(scenario["wind_gust_kmh"]))
        setv("fc_wind_gusts_10m", g)
        setv("fc_gust_max_next3h", max(g, get("fc_gust_max_next3h")))
        # le vent moyen ne peut pas dépasser les rafales
        if get("fc_wind_speed_10m") > g:
            setv("fc_wind_speed_10m", g)
    if "wind_speed_kmh" in scenario:
        w = max(0.0, float(scenario["wind_speed_kmh"]))
        setv("fc_wind_speed_10m", w)
        if get("fc_wind_gusts_10m") < w:
            setv("fc_wind_gusts_10m", w)
            setv("fc_gust_max_next3h", max(w, get("fc_gust_max_next3h")))
    if "precipitation_mm_h" in scenario:
        p = max(0.0, float(scenario["precipitation_mm_h"]))
        setv("fc_precipitation", p)
        setv("fc_precip_next3h", max(3 * p, 0.0))   # hypothèse : la pluie persiste 3 h
        warm = get("fc_temperature_2m", 10.0) > 1
        setv("fc_is_rain", float(p > 0.1 and warm))
    if "snowfall_cm_h" in scenario:
        s = max(0.0, float(scenario["snowfall_cm_h"]))
        setv("fc_snowfall", s)
        setv("fc_is_snow", float(s > 0.1))
    if "visibility_m" in scenario:
        v = max(0.0, float(scenario["visibility_m"]))
        setv("fc_visibility", v)
        setv("fc_is_fog", float(v < 1000))
    if "departure_hour" in scenario:
        h = int(scenario["departure_hour"]) % 24
        setv("dep_hour", h)
        setv("is_peak_hour", float(h in PEAK_HOURS))
        if model is not None and "origin_hour_delay_rate_28d" in r.columns:
            key = f"{r.at[0, 'origin']}|{h}"
            if key in model.origin_hour_rates:
                setv("origin_hour_delay_rate_28d", model.origin_hour_rates[key])
    return r, changes


def simulate(model: RiskModel, row: pd.DataFrame, scenario: dict) -> dict:
    base = float(model.predict_proba(row)[0])
    new_row, changes = apply_scenario(row, scenario, model)
    p = float(model.predict_proba(new_row)[0])
    return {"baseline_probability": base, "scenario_probability": p, "delta": p - base,
            "baseline_level": model.risk_level(base), "scenario_level": model.risk_level(p),
            "scenario": scenario, "changes": changes, "disclaimer": DISCLAIMER}


def sweep(model: RiskModel, row: pd.DataFrame, parameter: str, values) -> pd.DataFrame:
    out = []
    for v in values:
        new_row, _ = apply_scenario(row, {parameter: v}, model)
        out.append({parameter: v, "probability": float(model.predict_proba(new_row)[0])})
    return pd.DataFrame(out)
