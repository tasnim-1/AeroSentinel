"""Tests du pipeline : UTC, jointure météo, features sans fuite, découpage temporel."""
import numpy as np
import pandas as pd
import pytest

from aerosentinel import features as F
from aerosentinel.config import POST_FLIGHT_COLUMNS
from aerosentinel.integrate import add_utc_times, hhmm_to_minutes, local_to_utc
from aerosentinel.io_utils import load_table
from aerosentinel.modeling import temporal_split


# ------------------------------------------------------------------ UTC
def test_hhmm_conversion():
    s = pd.Series([0, 5, 130, 1630, 2359, 2400])
    assert hhmm_to_minutes(s).tolist() == [0, 5, 90, 990, 1439, 1440]


def test_local_to_utc_standard_and_dst():
    local = pd.Series(pd.to_datetime(["2024-01-15 10:00", "2024-07-15 10:00", "2024-07-15 10:00"]))
    tz = pd.Series(["America/New_York", "America/New_York", "America/Denver"])
    utc = local_to_utc(local, tz)
    assert utc.iloc[0] == pd.Timestamp("2024-01-15 15:00", tz="UTC")   # EST = UTC-5
    assert utc.iloc[1] == pd.Timestamp("2024-07-15 14:00", tz="UTC")   # EDT = UTC-4
    assert utc.iloc[2] == pd.Timestamp("2024-07-15 16:00", tz="UTC")   # MDT = UTC-6


def test_local_to_utc_dst_gap_and_ambiguity():
    local = pd.Series(pd.to_datetime(["2024-03-10 02:30", "2024-11-03 01:30"]))
    tz = pd.Series(["America/New_York"] * 2)
    utc = local_to_utc(local, tz)
    assert pd.notna(utc.iloc[0])      # heure inexistante : décalée, pas perdue
    assert pd.isna(utc.iloc[1])       # heure ambiguë : NaT (comptée dans le rapport)


def test_add_utc_times_midnight_and_delays():
    df = pd.DataFrame({"origin": ["JFK"], "flight_date": pd.to_datetime(["2024-07-15"]),
                       "crs_dep_time": [2400], "crs_elapsed_time": [120.0],
                       "dep_delay": [10.0], "arr_delay": [20.0]})
    out = add_utc_times(df)
    # 2400 = minuit du jour suivant (EDT) = 04:00 UTC le 16
    assert out["sched_dep_utc"].iloc[0] == pd.Timestamp("2024-07-16 04:00", tz="UTC")
    assert out["actual_dep_utc"].iloc[0] == pd.Timestamp("2024-07-16 04:10", tz="UTC")
    assert out["sched_arr_utc"].iloc[0] == pd.Timestamp("2024-07-16 06:00", tz="UTC")
    assert out["actual_arr_utc"].iloc[0] == pd.Timestamp("2024-07-16 06:20", tz="UTC")


# ------------------------------------------------------------------ intégration
def test_integration_outputs(project):
    fl = load_table(project.processed / "flights_integrated")
    assert fl["origin"].isin(["ATL", "ORD", "DFW", "DEN", "JFK"]).all()
    assert fl["flight_id"].is_unique
    assert fl["sched_dep_utc"].notna().mean() > 0.999
    assert fl["fc_temperature_2m"].notna().mean() > 0.99      # prévision jointe
    assert fl["obs_temperature_2m"].notna().mean() > 0.99     # observation jointe


def test_weather_join_is_exact_hour(project):
    fl = load_table(project.processed / "flights_integrated").dropna(subset=["fc_temperature_2m"])
    w = pd.read_csv(project.raw_forecast / "forecast_JFK_2024.csv", parse_dates=["time"])
    w["time"] = pd.to_datetime(w["time"], utc=True)
    r = fl[fl["origin"] == "JFK"].iloc[10]
    expected = w.loc[w["time"] == r["dep_hour_utc"], "temperature_2m"].iloc[0]
    assert r["fc_temperature_2m"] == pytest.approx(expected)


# ------------------------------------------------------------------ fuite d'information
def test_leakage_guard_blocks_forbidden_columns():
    for bad in ("arr_delay", "post_weather_delay", "is_delayed", "obs_precipitation", "dep_delay"):
        with pytest.raises(ValueError):
            F.assert_no_leakage(["distance", bad])
    F.assert_no_leakage(F.NUMERIC_FEATURES + F.CATEGORICAL_FEATURES)   # la liste réelle passe


def test_model_features_contain_no_post_flight_data(project):
    from aerosentinel.modeling import load_model
    m = load_model(project)
    assert not set(m.features) & set(POST_FLIGHT_COLUMNS)
    assert not any(f.startswith(("obs_", "post_", "arr_", "actual_")) for f in m.features)


def test_history_features_use_only_past_days():
    """Changer les retards d'UN jour ne doit pas modifier les features de CE jour ni des jours avant."""
    dates = pd.date_range("2024-03-01", periods=10)
    base = pd.DataFrame({"flight_date": np.repeat(dates, 6), "origin": "JFK", "dest": "ATL",
                         "carrier": "DL", "dep_hour": 10,
                         "is_modeling_row": True})
    rng = np.random.default_rng(0)
    base[F.TARGET] = rng.integers(0, 2, len(base)).astype(float)
    a = F.add_history_features(base)
    changed = base.copy()
    day = dates[5]
    changed.loc[changed["flight_date"] == day, F.TARGET] = 1.0    # ce jour-là : 3/6 -> 6/6 retards
    b = F.add_history_features(changed)
    upto = base["flight_date"] <= day
    assert np.allclose(a.loc[upto, "route_delay_rate_28d"], b.loc[upto, "route_delay_rate_28d"])
    assert not np.allclose(a.loc[~upto, "route_delay_rate_28d"], b.loc[~upto, "route_delay_rate_28d"])


def test_ops_features_only_use_departures_before_prediction_time():
    t0 = pd.Timestamp("2024-06-01 12:00", tz="UTC")
    df = pd.DataFrame({
        "origin": "ATL",
        "actual_dep_utc": [t0 - pd.Timedelta(hours=1), t0 + pd.Timedelta(minutes=30), t0 - pd.Timedelta(hours=5), pd.NaT],
        "dep_delay": [40.0, 90.0, 60.0, np.nan],
        "prediction_time_utc": [t0, t0, t0, t0]})
    out = F.add_ops_features(df)
    # fenêtre [T-3h, T] : seul le départ à T-1h compte (T+30min = futur ; T-5h hors fenêtre)
    assert out["origin_dep_count_3h"].iloc[0] == 1
    assert out["origin_mean_dep_delay_3h"].iloc[0] == pytest.approx(40.0)
    assert out["origin_dep_delay_rate_3h"].iloc[0] == 1.0


def test_rotation_features_respect_time_of_prediction():
    """Le vol précédent n'est « atterri » que s'il a atterri AVANT T = départ − 2 h."""
    sched_dep = pd.Timestamp("2024-06-01 18:00", tz="UTC")
    T = sched_dep - pd.Timedelta(hours=2)                       # 16:00
    flights = pd.DataFrame({"tail_number": ["N1"], "origin": ["ATL"], "sched_dep_utc": [sched_dep],
                            "prediction_time_utc": [T]})

    def leg(arr_actual):
        return pd.DataFrame({
            "tail_number": ["N1"], "leg_origin": ["DEN"], "dest": ["ATL"],
            "sched_arr_utc": [pd.Timestamp("2024-06-01 15:00", tz="UTC")],
            "sched_dep_utc_leg": [pd.Timestamp("2024-06-01 12:00", tz="UTC")],
            "actual_arr_utc": [arr_actual], "actual_dep_utc": [pd.Timestamp("2024-06-01 12:20", tz="UTC")],
            "dep_delay": [20.0], "arr_delay": [30.0], "cancelled": [0], "diverted": [0]})

    # atterri à 15:30 (avant T=16:00) -> retard d'arrivée connu
    r1 = F.add_rotation_features(flights.copy(), leg(pd.Timestamp("2024-06-01 15:30", tz="UTC")))
    assert r1["prev_leg_status"].iloc[0] == "landed"
    assert r1["prev_arr_delay_asof"].iloc[0] == 30.0
    # atterrit à 16:30 (APRÈS T) -> inconnu : seul le retard au départ est connu
    r2 = F.add_rotation_features(flights.copy(), leg(pd.Timestamp("2024-06-01 16:30", tz="UTC")))
    assert r2["prev_leg_status"].iloc[0] == "in_air"
    assert np.isnan(r2["prev_arr_delay_asof"].iloc[0])
    assert r2["prev_dep_delay_asof"].iloc[0] == 20.0


# ------------------------------------------------------------------ validation temporelle
def test_temporal_split_is_chronological_and_disjoint(project):
    d = load_table(project.processed / "features_dataset")
    d = d[d["is_modeling_row"]]
    tr, va, te = temporal_split(d)
    assert not (tr & va).any() and not (tr & te).any() and not (va & te).any()
    assert d.loc[tr, "flight_date"].max() < d.loc[va, "flight_date"].min()
    assert d.loc[va, "flight_date"].max() < d.loc[te, "flight_date"].min()
    assert tr.sum() > 0 and va.sum() > 0 and te.sum() > 0


def test_target_matches_definition(project):
    d = load_table(project.processed / "features_dataset")
    m = d[d["is_modeling_row"]]
    assert ((m["arr_delay"] >= 15).astype(float) == m["is_delayed"]).all()
    assert d.loc[~d["is_modeling_row"], "is_delayed"].isna().all()
