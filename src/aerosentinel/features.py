"""Phase 4 — Feature Engineering SANS FUITE d'information.

Règle d'or : à l'instant T = départ programmé − 2 h, on n'utilise que ce qui
était connu à T :

* calendrier et caractéristiques programmées du vol ;
* météo PRÉVUE (Historical Forecast) pour l'heure de départ ;
* historique de retards agrégé sur les JOURS PRÉCÉDENTS uniquement ;
* état « temps réel » de l'aéroport d'origine : départs déjà effectués avant T ;
* état du vol précédent du même avion (rotation) tel que connu à T.

Les causes de retard, les heures réelles d'arrivée, etc. ne sont jamais utilisées
(voir `config.POST_FLIGHT_COLUMNS` + `assert_no_leakage`).
"""
from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

from .config import (DEFAULT_PATHS, DEFAULT_PRIOR_RATE, DELAY_THRESHOLD_MIN,
                     DEPARTURE_EVENT_COLUMNS, OPS_WINDOW_HOURS, PEAK_HOURS,
                     POST_FLIGHT_COLUMNS, PREDICTION_HORIZON_HOURS, Paths)
from .io_utils import load_table, save_table

TARGET = "is_delayed"

WEATHER_BASE = ["temperature_2m", "relative_humidity_2m", "dew_point_2m", "precipitation",
                "snowfall", "pressure_msl", "cloud_cover", "cloud_cover_low",
                "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m", "visibility",
                "precip_next3h", "gust_max_next3h"]
WEATHER_FEATURES = [f"fc_{c}" for c in WEATHER_BASE] + [
    "fc_is_thunderstorm", "fc_is_snow", "fc_is_freezing", "fc_is_fog", "fc_is_rain",
    "fc_temp_dewpoint_spread"]
CALENDAR_FEATURES = ["dep_hour", "dep_dow", "month", "is_weekend", "is_peak_hour",
                     "is_holiday_window"]
STATIC_FEATURES = ["distance", "crs_elapsed_time"]
HISTORY_FEATURES = ["route_delay_rate_28d", "route_flights_28d", "carrier_origin_delay_rate_28d",
                    "origin_hour_delay_rate_28d", "origin_delay_rate_7d"]
OPS_FEATURES = ["origin_dep_count_3h", "origin_dep_delay_rate_3h", "origin_mean_dep_delay_3h"]
ROTATION_FEATURES = ["has_prev_leg", "prev_arr_delay_asof", "prev_dep_delay_asof",
                     "inbound_delay_asof", "turnaround_sched_min", "buffer_after_inbound_min"]
NUMERIC_FEATURES = (CALENDAR_FEATURES + STATIC_FEATURES + WEATHER_FEATURES
                    + HISTORY_FEATURES + OPS_FEATURES + ROTATION_FEATURES)
CATEGORICAL_FEATURES = ["carrier", "origin", "dest", "prev_leg_status"]
ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

FEATURE_GROUPS = {
    "Météo prévue": WEATHER_FEATURES,
    "Historique de retards": HISTORY_FEATURES,
    "État de l'aéroport (temps réel)": OPS_FEATURES,
    "Rotation de l'avion": ROTATION_FEATURES + ["prev_leg_status"],
    "Horaire et calendrier": CALENDAR_FEATURES,
    "Vol (compagnie, route)": STATIC_FEATURES + ["carrier", "origin", "dest"],
}
_FEATURE_TO_GROUP = {f: g for g, fs in FEATURE_GROUPS.items() for f in fs}


def feature_group(name: str) -> str:
    return _FEATURE_TO_GROUP.get(name, "Autre")


# ---------------------------------------------------------------------------
# Garde-fou anti-fuite
# ---------------------------------------------------------------------------
_FORBIDDEN_PREFIXES = ("arr_", "post_", "actual_", "obs_", "taxi_")


def assert_no_leakage(feature_cols: list[str]) -> None:
    """Lève une erreur si une variable interdite est utilisée comme feature."""
    forbidden = set(POST_FLIGHT_COLUMNS) | set(DEPARTURE_EVENT_COLUMNS) | {TARGET}
    bad = [c for c in feature_cols
           if c in forbidden or c.startswith(_FORBIDDEN_PREFIXES)]
    if bad:
        raise ValueError(f"Fuite d'information : variables interdites comme features : {bad}")


# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------
def _to_ns(s: pd.Series) -> np.ndarray:
    """Série datetime (tz-aware ou non) -> numpy datetime64[ns] UTC."""
    if getattr(s.dt, "tz", None) is not None:
        s = s.dt.tz_convert("UTC").dt.tz_localize(None)
    return s.to_numpy().astype("datetime64[ns]")


def _past_window_stats(df: pd.DataFrame, keys: list[str], window_days: int) -> pd.DataFrame:
    """Somme/effectif des retards sur les `window_days` jours STRICTEMENT antérieurs."""
    lab = df[df["is_modeling_row"]]
    dates = pd.date_range(df["flight_date"].min(), df["flight_date"].max(), freq="D")
    grid_dates = pd.DataFrame({"flight_date": dates.astype("datetime64[ns]")})
    daily = (lab.groupby(keys + ["flight_date"])[TARGET]
             .agg(d_sum="sum", d_cnt="count").reset_index())
    if keys:
        combos = df[keys].drop_duplicates()
        grid = combos.merge(grid_dates, how="cross")
    else:
        grid = grid_dates
    grid = grid.merge(daily, on=keys + ["flight_date"], how="left").fillna({"d_sum": 0, "d_cnt": 0})
    grid = grid.sort_values(keys + ["flight_date"]).reset_index(drop=True)
    for col in ("d_sum", "d_cnt"):
        if keys:
            grid[col] = grid.groupby(keys)[col].transform(
                lambda s: s.rolling(window_days, min_periods=1).sum().shift(1))
        else:
            grid[col] = grid[col].rolling(window_days, min_periods=1).sum().shift(1)
    return grid


def add_history_features(df: pd.DataFrame, prior_weight: float = 20.0) -> pd.DataFrame:
    """Taux de retard lissés sur fenêtres glissantes terminant la VEILLE du vol."""
    df = df.copy()
    glob = _past_window_stats(df, [], 28)
    glob["global_rate"] = np.where(glob["d_cnt"] > 0, glob["d_sum"] / glob["d_cnt"].replace(0, np.nan),
                                   np.nan)
    gmap = glob.set_index("flight_date")["global_rate"]
    prior = df["flight_date"].map(gmap).fillna(DEFAULT_PRIOR_RATE).to_numpy()

    def add(name: str, keys: list[str], window: int, count_name: str | None = None):
        g = _past_window_stats(df, keys, window)
        merged = df[keys + ["flight_date"]].merge(g, on=keys + ["flight_date"], how="left")
        s, c = merged["d_sum"].fillna(0).to_numpy(), merged["d_cnt"].fillna(0).to_numpy()
        df[name] = (s + prior * prior_weight) / (c + prior_weight)
        if count_name:
            df[count_name] = c

    add("route_delay_rate_28d", ["origin", "dest"], 28, "route_flights_28d")
    add("carrier_origin_delay_rate_28d", ["carrier", "origin"], 28)
    add("origin_hour_delay_rate_28d", ["origin", "dep_hour"], 28)
    add("origin_delay_rate_7d", ["origin"], 7)
    return df


def add_ops_features(df: pd.DataFrame, window_hours: int = OPS_WINDOW_HOURS) -> pd.DataFrame:
    """État de l'aéroport d'origine à T : vols déjà PARTIS dans les 3 h précédant T."""
    df = df.copy()
    n_out = np.full(len(df), np.nan)
    rate_out = np.full(len(df), np.nan)
    mean_out = np.full(len(df), np.nan)
    win = np.timedelta64(window_hours, "h")
    for _, g in df.groupby("origin"):
        ev = g[g["actual_dep_utc"].notna() & g["dep_delay"].notna()].sort_values("actual_dep_utc")
        t_ev = _to_ns(ev["actual_dep_utc"])
        late = np.concatenate([[0], np.cumsum((ev["dep_delay"].to_numpy() >= DELAY_THRESHOLD_MIN))])
        mins = np.concatenate([[0.0], np.cumsum(np.clip(ev["dep_delay"].to_numpy(), 0, None))])
        valid = g["prediction_time_utc"].notna()
        q = _to_ns(g.loc[valid, "prediction_time_utc"])
        hi = np.searchsorted(t_ev, q, side="right")
        lo = np.searchsorted(t_ev, q - win, side="right")
        n = hi - lo
        pos = df.index.get_indexer(g.index[valid.to_numpy()])
        n_out[pos] = n
        with np.errstate(invalid="ignore", divide="ignore"):
            rate_out[pos] = np.where(n > 0, (late[hi] - late[lo]) / n, np.nan)
            mean_out[pos] = np.where(n > 0, (mins[hi] - mins[lo]) / n, np.nan)
    df["origin_dep_count_3h"] = n_out
    df["origin_dep_delay_rate_3h"] = rate_out
    df["origin_mean_dep_delay_3h"] = mean_out
    return df


def add_rotation_features(df: pd.DataFrame, legs: pd.DataFrame) -> pd.DataFrame:
    """Vol précédent du même avion, tel que connu à T (jamais l'information future)."""
    df = df.copy()
    base_cols = ["has_prev_leg", "prev_arr_delay_asof", "prev_dep_delay_asof",
                 "inbound_delay_asof", "turnaround_sched_min", "buffer_after_inbound_min"]
    for c in base_cols:
        df[c] = np.nan
    df["has_prev_leg"] = 0
    df["prev_leg_status"] = "none"
    if legs is None or len(legs) == 0:
        return df

    left = df.loc[df["tail_number"].notna() & df["sched_dep_utc"].notna(),
                  ["tail_number", "origin", "sched_dep_utc", "prediction_time_utc"]].copy()
    left["_pos"] = df.index.get_indexer(left.index)
    left = left.sort_values("sched_dep_utc")
    right = legs.dropna(subset=["sched_arr_utc"]).sort_values("sched_arr_utc")
    right = right.rename(columns={"dest": "leg_dest"})
    m = pd.merge_asof(
        left, right, left_on="sched_dep_utc", right_on="sched_arr_utc",
        left_by=["tail_number", "origin"], right_by=["tail_number", "leg_dest"],
        direction="backward", tolerance=pd.Timedelta("16h"), allow_exact_matches=True)
    m = m[m["sched_arr_utc"].notna()]
    if m.empty:
        return df

    T = m["prediction_time_utc"]
    landed = m["actual_arr_utc"].notna() & (m["actual_arr_utc"] <= T)
    departed = m["actual_dep_utc"].notna() & (m["actual_dep_utc"] <= T)
    cancelled_known = (m["cancelled"] == 1) & (m["sched_dep_utc_leg"] <= T)
    diverted_known = (m["diverted"] == 1) & (m["sched_arr_utc"] <= T)
    status = np.select(
        [cancelled_known, diverted_known, landed, departed],
        ["cancelled", "diverted", "landed", "in_air"], default="not_departed")

    arr_asof = np.where(landed, m["arr_delay"], np.nan)
    dep_asof = np.where(landed | departed, m["dep_delay"], np.nan)
    inbound = np.where(landed, m["arr_delay"], np.where(departed, m["dep_delay"], np.nan))
    turn = (m["sched_dep_utc"] - m["sched_arr_utc"]) / pd.Timedelta(minutes=1)
    buffer_ = turn - np.clip(inbound, 0, None)

    pos = m["_pos"].to_numpy()
    df.iloc[pos, df.columns.get_loc("has_prev_leg")] = 1
    df.iloc[pos, df.columns.get_loc("prev_leg_status")] = status
    df.iloc[pos, df.columns.get_loc("prev_arr_delay_asof")] = arr_asof
    df.iloc[pos, df.columns.get_loc("prev_dep_delay_asof")] = dep_asof
    df.iloc[pos, df.columns.get_loc("inbound_delay_asof")] = inbound
    df.iloc[pos, df.columns.get_loc("turnaround_sched_min")] = turn.to_numpy()
    df.iloc[pos, df.columns.get_loc("buffer_after_inbound_min")] = np.asarray(buffer_)
    return df


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["dep_hour"] = df["dep_hour_local"]
    df["dep_dow"] = df["flight_date"].dt.dayofweek
    df["month"] = df["flight_date"].dt.month
    df["is_weekend"] = (df["dep_dow"] >= 5).astype(int)
    df["is_peak_hour"] = df["dep_hour"].isin(PEAK_HOURS).astype(int)
    hol = USFederalHolidayCalendar().holidays(
        start=df["flight_date"].min() - pd.Timedelta(days=2),
        end=df["flight_date"].max() + pd.Timedelta(days=2)).astype("datetime64[ns]")
    near = (df["flight_date"].isin(hol) | (df["flight_date"] + pd.Timedelta(days=1)).isin(hol)
            | (df["flight_date"] - pd.Timedelta(days=1)).isin(hol))
    df["is_holiday_window"] = near.astype(int)
    return df


def add_weather_flags(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    code = df.get("fc_weather_code")
    if code is None:
        for c in ("fc_is_thunderstorm", "fc_is_snow", "fc_is_freezing", "fc_is_fog", "fc_is_rain"):
            df[c] = np.nan
    else:
        known = code.notna()
        def flag(codes):
            return np.where(known, code.isin(codes).astype(float), np.nan)
        df["fc_is_thunderstorm"] = flag([95, 96, 99])
        df["fc_is_snow"] = flag([71, 73, 75, 77, 85, 86])
        df["fc_is_freezing"] = flag([56, 57, 66, 67])
        df["fc_is_fog"] = flag([45, 48])
        df["fc_is_rain"] = flag([51, 53, 55, 61, 63, 65, 80, 81, 82])
    if {"fc_temperature_2m", "fc_dew_point_2m"} <= set(df.columns):
        df["fc_temp_dewpoint_spread"] = df["fc_temperature_2m"] - df["fc_dew_point_2m"]
    else:
        df["fc_temp_dewpoint_spread"] = np.nan
    return df


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def build_features(flights: pd.DataFrame, legs: pd.DataFrame | None,
                   horizon_hours: int = PREDICTION_HORIZON_HOURS) -> pd.DataFrame:
    df = flights[flights["sched_dep_utc"].notna()].copy().reset_index(drop=True)
    df["flight_date"] = df["flight_date"].astype("datetime64[ns]")
    df["prediction_time_utc"] = df["sched_dep_utc"] - pd.Timedelta(hours=horizon_hours)
    done = (df["cancelled"] == 0) & (df["diverted"] == 0) & df["arr_delay"].notna()
    df["is_modeling_row"] = done
    df[TARGET] = np.where(done, (df["arr_delay"] >= DELAY_THRESHOLD_MIN).astype(float), np.nan)

    df = add_calendar_features(df)
    df = add_weather_flags(df)
    df = add_history_features(df)
    df = add_ops_features(df)
    df = add_rotation_features(df, legs)

    for c in NUMERIC_FEATURES:
        if c not in df.columns:
            df[c] = np.nan
    return df


def select_features(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Features réellement disponibles (colonnes présentes et non entièrement vides)."""
    num = [c for c in NUMERIC_FEATURES if c in df.columns and df[c].notna().any()]
    cat = [c for c in CATEGORICAL_FEATURES if c in df.columns]
    assert_no_leakage(num + cat)
    return num, cat


def run_features(paths: Paths = DEFAULT_PATHS) -> dict:
    paths.ensure()
    flights = load_table(paths.processed / "flights_integrated")
    legs = load_table(paths.processed / "legs_inbound")
    df = build_features(flights, legs)
    num, cat = select_features(df)
    keep_ids = ["flight_id", "flight_date", "sched_dep_utc", "prediction_time_utc", "flight_number",
                "tail_number", "origin", "dest", "carrier", "is_modeling_row", TARGET,
                "arr_delay", "cancelled", "diverted"]
    out = df[[c for c in dict.fromkeys(keep_ids + num + cat) if c in df.columns]]
    save_table(out, paths.processed / "features_dataset")
    summary = {
        "rows": int(len(out)), "modeling_rows": int(out["is_modeling_row"].sum()),
        "positive_rate": float(out.loc[out["is_modeling_row"], TARGET].mean()),
        "numeric_features": num, "categorical_features": cat,
        "horizon_hours": PREDICTION_HORIZON_HOURS,
        "rows_dropped_no_utc": int(len(flights) - len(df)),
    }
    (paths.processed / "features_summary.json").write_text(json.dumps(summary, indent=2))
    return summary
