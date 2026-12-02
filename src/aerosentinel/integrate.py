"""Phase 2 — Data Engineering & Integration.

* fusion des CSV BTS mensuels, noms/types uniformisés ;
* horaires locaux -> UTC (fuseau de l'aéroport concerné, gestion du changement d'heure) ;
* jointure météo : archive (observations, EDA) ET prévisions historiques
  (variables du modèle), exactement sur l'heure UTC de départ programmé ;
* table `legs_inbound` : tous les vols qui ATTERRISSENT dans un des 5 aéroports
  (quel que soit leur départ), pour reconstituer la rotation de l'avion ;
* sortie en Parquet (ou CSV.gz si pyarrow absent).
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from .config import (AIRPORT_CODES, AIRPORT_TZ, DEFAULT_PATHS, FORECAST_VARIABLES,
                     HOURLY_VARIABLES, Paths)
from .io_utils import load_table, save_table

# colonnes BTS conservées (nom d'origine -> nom normalisé)
BTS_RENAME = {
    "FlightDate": "flight_date", "Reporting_Airline": "carrier",
    "Tail_Number": "tail_number", "Flight_Number_Reporting_Airline": "flight_number",
    "Origin": "origin", "Dest": "dest",
    "CRSDepTime": "crs_dep_time", "DepTime": "dep_time", "DepDelay": "dep_delay",
    "DepDel15": "dep_del15", "TaxiOut": "taxi_out",
    "CRSArrTime": "crs_arr_time", "ArrTime": "arr_time", "ArrDelay": "arr_delay",
    "ArrDel15": "arr_del15", "Cancelled": "cancelled",
    "CancellationCode": "cancellation_code", "Diverted": "diverted",
    "CRSElapsedTime": "crs_elapsed_time", "ActualElapsedTime": "actual_elapsed_time",
    "Distance": "distance",
    "CarrierDelay": "post_carrier_delay", "WeatherDelay": "post_weather_delay",
    "NASDelay": "post_nas_delay", "SecurityDelay": "post_security_delay",
    "LateAircraftDelay": "post_late_aircraft_delay",
}
NUMERIC_COLS = ["crs_dep_time", "dep_time", "dep_delay", "dep_del15", "taxi_out",
                "crs_arr_time", "arr_time", "arr_delay", "arr_del15", "cancelled",
                "diverted", "crs_elapsed_time", "actual_elapsed_time", "distance",
                "post_carrier_delay", "post_weather_delay", "post_nas_delay",
                "post_security_delay", "post_late_aircraft_delay", "flight_number"]
KEY_COLS = ["flight_date", "carrier", "flight_number", "origin", "dest", "crs_dep_time"]


# ---------------------------------------------------------------------------
# Lecture / normalisation BTS
# ---------------------------------------------------------------------------
def read_bts_month(path: Path) -> pd.DataFrame:
    keep = set(BTS_RENAME)
    df = pd.read_csv(path, usecols=lambda c: c in keep, low_memory=False)
    return standardize_bts(df)


def standardize_bts(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns=BTS_RENAME).copy()
    df["flight_date"] = pd.to_datetime(df["flight_date"]).astype("datetime64[ns]")
    for c in NUMERIC_COLS:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in ("cancelled", "diverted"):
        df[c] = df[c].fillna(0).astype("int8")
    for c in ("carrier", "tail_number", "origin", "dest"):
        if c in df.columns:
            df[c] = df[c].astype(str).str.strip().replace({"nan": np.nan, "": np.nan})
    return df


# ---------------------------------------------------------------------------
# Fuseaux horaires
# ---------------------------------------------------------------------------
def hhmm_to_minutes(s: pd.Series) -> pd.Series:
    """hhmm -> minutes depuis minuit. 2400 -> 1440 (minuit du lendemain)."""
    s = pd.to_numeric(s, errors="coerce")
    return (s // 100) * 60 + (s % 100)


def local_to_utc(naive_local: pd.Series, tz_names: pd.Series) -> pd.Series:
    """Convertit des datetimes locaux naïfs en UTC, ligne par ligne selon le fuseau.

    Les heures ambiguës (retour à l'heure d'hiver) deviennent NaT ; les heures
    inexistantes (passage à l'heure d'été) sont décalées vers l'avant.
    """
    pieces = []
    valid = tz_names.notna()
    for tz, idx in tz_names[valid].groupby(tz_names[valid]).groups.items():
        loc = naive_local.loc[idx]
        loc_tz = loc.dt.tz_localize(tz, ambiguous="NaT", nonexistent="shift_forward")
        pieces.append(loc_tz.dt.tz_convert("UTC"))
    if not pieces:
        return pd.Series(pd.NaT, index=naive_local.index, dtype="datetime64[ns, UTC]")
    out = pd.concat(pieces).reindex(naive_local.index)
    return out.astype("datetime64[ns, UTC]")


def _minutes(series: pd.Series) -> pd.Series:
    return pd.to_timedelta(series, unit="m")


def add_utc_times(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute sched/actual dep/arr en UTC pour des vols dont l'ORIGINE est connue."""
    df = df.copy()
    tz = df["origin"].map(AIRPORT_TZ)
    sched_local = df["flight_date"] + _minutes(hhmm_to_minutes(df["crs_dep_time"]))
    df["sched_dep_utc"] = local_to_utc(sched_local, tz)
    df["sched_arr_utc"] = df["sched_dep_utc"] + _minutes(df["crs_elapsed_time"])
    df["actual_dep_utc"] = df["sched_dep_utc"] + _minutes(df["dep_delay"])
    df["actual_arr_utc"] = df["sched_arr_utc"] + _minutes(df["arr_delay"])
    df["dep_hour_utc"] = df["sched_dep_utc"].dt.floor("h")
    df["dep_hour_local"] = (df["crs_dep_time"] % 2400) // 100
    return df


def build_inbound_legs(df: pd.DataFrame) -> pd.DataFrame:
    """Vols qui atterrissent dans un des aéroports cibles (départ quelconque).

    On ancre les heures sur le fuseau de l'aéroport d'ARRIVÉE (connu), ce qui évite
    d'avoir à connaître le fuseau de tous les aéroports américains.
    """
    d = df[df["dest"].isin(AIRPORT_CODES) & df["tail_number"].notna()].copy()
    tz_dest = d["dest"].map(AIRPORT_TZ)
    dep_naive = d["flight_date"] + _minutes(hhmm_to_minutes(d["crs_dep_time"]))
    arr_naive = d["flight_date"] + _minutes(hhmm_to_minutes(d["crs_arr_time"]))
    # jour d'arrivée : le décalage horaire (<= ~6 h) est négligeable devant 24 h
    k = ((dep_naive + _minutes(d["crs_elapsed_time"]) - arr_naive)
         / pd.Timedelta(days=1)).round()
    arr_naive = arr_naive + pd.to_timedelta(k, unit="D")
    d["sched_arr_utc"] = local_to_utc(arr_naive, tz_dest)
    d["sched_dep_utc_leg"] = d["sched_arr_utc"] - _minutes(d["crs_elapsed_time"])
    d["actual_arr_utc"] = d["sched_arr_utc"] + _minutes(d["arr_delay"])
    d["actual_dep_utc"] = d["actual_arr_utc"] - _minutes(d["actual_elapsed_time"])
    # l'arrivée réelle n'existe pas pour un vol annulé ou dérouté
    bad = (d["cancelled"] == 1) | (d["diverted"] == 1)
    d.loc[bad, "actual_arr_utc"] = pd.NaT
    cols = ["tail_number", "origin", "dest", "sched_arr_utc", "sched_dep_utc_leg",
            "actual_arr_utc", "actual_dep_utc", "dep_delay", "arr_delay",
            "cancelled", "diverted"]
    d = d[cols].rename(columns={"origin": "leg_origin"})
    return d.dropna(subset=["sched_arr_utc"]).sort_values("sched_arr_utc").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Météo
# ---------------------------------------------------------------------------
def load_weather_folder(folder: Path, pattern: str) -> pd.DataFrame:
    files = sorted(Path(folder).glob(pattern))
    if not files:
        return pd.DataFrame()
    frames = [pd.read_csv(f) for f in files]
    w = pd.concat(frames, ignore_index=True)
    w["time"] = pd.to_datetime(w["time"], utc=True).astype("datetime64[ns, UTC]")
    return w.drop_duplicates(subset=["airport", "time"]).sort_values(["airport", "time"])


def add_forward_windows(w: pd.DataFrame) -> pd.DataFrame:
    """Fenêtres PRÉVUES sur les 3 prochaines heures (valid-time >= t)."""
    w = w.sort_values(["airport", "time"]).copy()
    g = w.groupby("airport", group_keys=False)
    w["precip_next3h"] = g["precipitation"].transform(
        lambda s: s[::-1].rolling(3, min_periods=1).sum()[::-1])
    w["gust_max_next3h"] = g["wind_gusts_10m"].transform(
        lambda s: s[::-1].rolling(3, min_periods=1).max()[::-1])
    return w


def attach_weather(flights: pd.DataFrame, weather: pd.DataFrame, prefix: str) -> pd.DataFrame:
    """Jointure EXACTE sur (aéroport d'origine, heure UTC du départ programmé)."""
    if weather.empty:
        return flights
    w = weather.drop(columns=["latitude", "longitude"], errors="ignore").copy()
    w = w.rename(columns={"time": "dep_hour_utc", "airport": "origin"})
    value_cols = [c for c in w.columns if c not in ("dep_hour_utc", "origin")]
    w = w.rename(columns={c: f"{prefix}{c}" for c in value_cols})
    return flights.merge(w, on=["origin", "dep_hour_utc"], how="left")


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def integrate(paths: Paths = DEFAULT_PATHS, allow_observed_weather: bool = False) -> dict:
    paths.ensure()
    files = sorted(paths.raw_bts.glob("BTS_*.csv"))
    if not files:
        raise FileNotFoundError(f"Aucun CSV BTS dans {paths.raw_bts}. Lance ingestion/ingest_bts.py.")

    frames, total_rows = [], 0
    for f in files:
        df = read_bts_month(f)
        total_rows += len(df)
        frames.append(df)
    allf = pd.concat(frames, ignore_index=True)
    n_before = len(allf)
    allf = allf.drop_duplicates(subset=KEY_COLS, keep="first")
    n_dups = n_before - len(allf)

    flights = allf[allf["origin"].isin(AIRPORT_CODES)].copy().reset_index(drop=True)
    legs = build_inbound_legs(allf)
    flights = add_utc_times(flights)
    n_nat = int(flights["sched_dep_utc"].isna().sum())

    flights["flight_id"] = (flights["flight_date"].dt.strftime("%Y%m%d") + "-"
                            + flights["carrier"].astype(str)
                            + flights["flight_number"].astype("Int64").astype(str) + "-"
                            + flights["origin"] + flights["dest"].astype(str) + "-"
                            + flights["crs_dep_time"].astype("Int64").astype(str).str.zfill(4))

    obs = load_weather_folder(paths.raw_weather, "weather_*.csv")
    fc = load_weather_folder(paths.raw_forecast, "forecast_*.csv")
    weather_source = "historical_forecast"
    if not obs.empty:
        obs = add_forward_windows(obs)
        flights = attach_weather(flights, obs, "obs_")
    if fc.empty:
        if not allow_observed_weather:
            raise FileNotFoundError(
                "Aucune prévision météo (data/raw/weather_forecast). Lance "
                "ingestion/ingest_weather_forecast.py, ou passe "
                "allow_observed_weather=True en sachant que cela invalide "
                "l'affirmation « prédiction 2 h avant le départ ».")
        warnings.warn("Météo OBSERVÉE utilisée à la place des prévisions : "
                      "le modèle ne respecte plus strictement l'horizon de 2 h.")
        weather_source = "observed_fallback"
        for c in [c for c in flights.columns if c.startswith("obs_")]:
            flights["fc_" + c[4:]] = flights[c]
    else:
        fc = add_forward_windows(fc)
        flights = attach_weather(flights, fc, "fc_")

    cov_obs = float(flights["obs_temperature_2m"].notna().mean()) if "obs_temperature_2m" in flights else None
    cov_fc = float(flights["fc_temperature_2m"].notna().mean()) if "fc_temperature_2m" in flights else None

    save_table(flights, paths.processed / "flights_integrated")
    save_table(legs, paths.processed / "legs_inbound")
    if not obs.empty:
        save_table(obs, paths.processed / "weather_archive")
    if not fc.empty:
        save_table(fc, paths.processed / "weather_forecast")

    summary = {
        "bts_files": len(files), "rows_read": int(total_rows),
        "duplicates_removed": int(n_dups), "flights_target_airports": int(len(flights)),
        "inbound_legs": int(len(legs)), "utc_conversion_failures": n_nat,
        "weather_source_for_model": weather_source,
        "weather_obs_coverage": cov_obs, "weather_forecast_coverage": cov_fc,
        "synthetic": paths.is_synthetic,
    }
    (paths.processed / "integration_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def build_duckdb_catalog(paths: Paths = DEFAULT_PATHS) -> Path | None:
    """Crée une base DuckDB (vues sur les tables). Nécessite `duckdb` (+ pyarrow)."""
    try:
        import duckdb
    except Exception:
        warnings.warn("duckdb non installé : catalogue SQL non créé.")
        return None
    db = paths.data / "aerosentinel.duckdb"
    con = duckdb.connect(str(db))
    for name in ("flights_integrated", "legs_inbound", "weather_archive", "weather_forecast"):
        pq = paths.processed / f"{name}.parquet"
        if pq.exists():
            con.execute(f"CREATE OR REPLACE VIEW {name} AS SELECT * FROM read_parquet('{pq}')")
    con.close()
    return db
