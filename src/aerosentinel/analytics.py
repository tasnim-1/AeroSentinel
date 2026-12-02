"""Fonctions d'analyse descriptive réutilisées par l'EDA, le dashboard et l'agent 1.

Convention : le « taux de retard » est calculé sur les vols effectivement
réalisés (ni annulés ni déroutés), retard à l'arrivée >= 15 min.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import CARRIER_NAMES, DELAY_THRESHOLD_MIN

PRECIP_BINS = [-0.001, 0.0, 0.1, 1.0, 3.0, np.inf]
PRECIP_LABELS = ["0 mm", "0–0,1 mm", "0,1–1 mm", "1–3 mm", "> 3 mm"]
GUST_BINS = [-0.001, 20, 30, 40, 50, np.inf]
GUST_LABELS = ["< 20 km/h", "20–30", "30–40", "40–50", "≥ 50 km/h"]


def completed(df: pd.DataFrame) -> pd.DataFrame:
    return df[(df["cancelled"] == 0) & (df["diverted"] == 0) & df["arr_delay"].notna()]


def _agg(g: pd.core.groupby.DataFrameGroupBy) -> pd.DataFrame:
    return g.agg(
        flights=("arr_delay", "size"),
        delay_rate=("is_late", "mean"),
        avg_arr_delay=("arr_delay", "mean"),
        p90_arr_delay=("arr_delay", lambda s: s.quantile(0.9)),
    )


def _prep(df: pd.DataFrame) -> pd.DataFrame:
    c = completed(df).copy()
    c["is_late"] = (c["arr_delay"] >= DELAY_THRESHOLD_MIN).astype(int)
    return c


def _scope(df: pd.DataFrame, airport: str | None = None, carrier: str | None = None):
    if airport:
        df = df[df["origin"] == airport]
    if carrier:
        df = df[df["carrier"] == carrier]
    return df


def overall_kpis(df: pd.DataFrame) -> dict:
    c = _prep(df)
    return {
        "flights_total": int(len(df)),
        "flights_completed": int(len(c)),
        "delay_rate": float(c["is_late"].mean()) if len(c) else float("nan"),
        "avg_arr_delay": float(c["arr_delay"].mean()) if len(c) else float("nan"),
        "p90_arr_delay": float(c["arr_delay"].quantile(0.9)) if len(c) else float("nan"),
        "cancel_rate": float(df["cancelled"].mean()) if len(df) else float("nan"),
        "diversion_rate": float(df["diverted"].mean()) if len(df) else float("nan"),
    }


def by_airport(df: pd.DataFrame) -> pd.DataFrame:
    c = _prep(df)
    out = _agg(c.groupby("origin")).reset_index().rename(columns={"origin": "airport"})
    out["cancel_rate"] = out["airport"].map(df.groupby("origin")["cancelled"].mean())
    return out.sort_values("delay_rate", ascending=False).reset_index(drop=True)


def by_carrier(df: pd.DataFrame, airport: str | None = None, min_flights: int = 1) -> pd.DataFrame:
    c = _prep(_scope(df, airport))
    out = _agg(c.groupby("carrier")).reset_index()
    out["carrier_name"] = out["carrier"].map(CARRIER_NAMES).fillna(out["carrier"])
    out = out[out["flights"] >= min_flights]
    return out.sort_values("delay_rate", ascending=False).reset_index(drop=True)


def by_hour(df: pd.DataFrame, airport: str | None = None) -> pd.DataFrame:
    c = _prep(_scope(df, airport))
    return _agg(c.groupby("dep_hour_local")).reset_index().rename(
        columns={"dep_hour_local": "hour"})


def by_weekday(df: pd.DataFrame, airport: str | None = None) -> pd.DataFrame:
    c = _prep(_scope(df, airport))
    c["weekday"] = c["flight_date"].dt.dayofweek
    return _agg(c.groupby("weekday")).reset_index()


def by_month(df: pd.DataFrame, airport: str | None = None) -> pd.DataFrame:
    c = _prep(_scope(df, airport))
    c["month"] = c["flight_date"].dt.month
    return _agg(c.groupby("month")).reset_index()


def hour_weekday_heatmap(df: pd.DataFrame, airport: str | None = None) -> pd.DataFrame:
    c = _prep(_scope(df, airport))
    c["weekday"] = c["flight_date"].dt.dayofweek
    return c.pivot_table(index="weekday", columns="dep_hour_local",
                         values="is_late", aggfunc="mean")


def binned_impact(df: pd.DataFrame, column: str, bins, labels,
                  airport: str | None = None) -> pd.DataFrame:
    """Taux de retard selon des classes d'une variable météo (colonne `column`)."""
    if column not in df.columns:
        raise KeyError(f"Colonne météo absente : {column}")
    c = _prep(_scope(df, airport))
    c = c[c[column].notna()].copy()
    c["bin"] = pd.cut(c[column], bins=bins, labels=labels)
    out = c.groupby("bin", observed=True).agg(
        flights=("is_late", "size"), delay_rate=("is_late", "mean"),
        avg_arr_delay=("arr_delay", "mean")).reset_index()
    return out


def precipitation_impact(df: pd.DataFrame, airport: str | None = None,
                         column: str = "obs_precipitation") -> pd.DataFrame:
    return binned_impact(df, column, PRECIP_BINS, PRECIP_LABELS, airport)


def gust_impact(df: pd.DataFrame, airport: str | None = None,
                column: str = "obs_wind_gusts_10m") -> pd.DataFrame:
    return binned_impact(df, column, GUST_BINS, GUST_LABELS, airport)


def extreme_delays(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    cols = ["flight_id", "flight_date", "origin", "dest", "carrier", "dep_hour_local",
            "arr_delay", "obs_precipitation", "obs_wind_gusts_10m"]
    cols = [c for c in cols if c in df.columns]
    return completed(df).nlargest(n, "arr_delay")[cols].reset_index(drop=True)


def weather_delay_correlations(df: pd.DataFrame, prefix: str = "obs_") -> pd.DataFrame:
    """Corrélation (Spearman) entre variables météo observées et retard à l'arrivée.

    Association descriptive uniquement — pas de causalité.
    """
    c = _prep(df)
    cols = [x for x in c.columns if x.startswith(prefix) and x not in
            (f"{prefix}weather_code",) and pd.api.types.is_numeric_dtype(c[x])]
    rows = []
    for col in cols:
        s = c[[col, "arr_delay"]].dropna()
        if len(s) > 30 and s[col].nunique() > 1:
            rows.append({"variable": col.replace(prefix, ""),
                         "spearman_vs_arr_delay": float(s[col].corr(s["arr_delay"], method="spearman")),
                         "n": int(len(s))})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    return out.reindex(out["spearman_vs_arr_delay"].abs().sort_values(ascending=False).index
                       ).reset_index(drop=True)


def cause_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Causes déclarées (BTS) pour les vols en retard. Descriptif, POST-vol."""
    cols = ["post_carrier_delay", "post_weather_delay", "post_nas_delay",
            "post_security_delay", "post_late_aircraft_delay"]
    cols = [c for c in cols if c in df.columns]
    c = _prep(df)
    late = c[c["is_late"] == 1]
    tot = late[cols].sum()
    out = pd.DataFrame({"cause": [x.replace("post_", "").replace("_delay", "") for x in cols],
                        "minutes": tot.values})
    out["share"] = out["minutes"] / out["minutes"].sum() if out["minutes"].sum() else np.nan
    return out.sort_values("minutes", ascending=False).reset_index(drop=True)


def compare_airports(df: pd.DataFrame, a: str, b: str) -> pd.DataFrame:
    t = by_airport(df).set_index("airport")
    missing = [x for x in (a, b) if x not in t.index]
    if missing:
        raise KeyError(f"Aéroport(s) absent(s) des données : {missing}")
    return t.loc[[a, b]].reset_index()
