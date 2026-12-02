"""Générateur de données SYNTHÉTIQUES au format BTS + Open-Meteo.

But : tester toute la chaîne (ingestion -> modèle -> agents) sans accès réseau.
Les données contiennent un signal plausible (météo, heure, rotation d'avion)
mais NE représentent PAS le trafic réel. Un fichier-marqueur
`data/raw/SYNTHETIC_DATA.txt` est écrit pour que tous les rapports l'affichent.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import (AIRPORTS, AIRPORT_TZ, FORECAST_VARIABLES, HOURLY_VARIABLES,
                     Paths, YEAR)

OTHER_AIRPORTS = {
    "LAX": "America/Los_Angeles", "SEA": "America/Los_Angeles",
    "MIA": "America/New_York", "BOS": "America/New_York",
    "PHX": "America/Phoenix", "LAS": "America/Los_Angeles",
    "MSP": "America/Chicago", "SFO": "America/Los_Angeles",
}
ALL_TZ = {**AIRPORT_TZ, **OTHER_AIRPORTS}
CARRIERS = ["DL", "AA", "UA", "WN", "B6"]
CARRIER_EFFECT = {"DL": -0.15, "AA": 0.05, "UA": 0.10, "WN": 0.10, "B6": 0.30}
AIRPORT_EFFECT = {"ATL": 0.0, "ORD": 0.25, "DFW": 0.10, "DEN": 0.10, "JFK": 0.30}


def _ar1(rng: np.random.Generator, n: int, phi: float) -> np.ndarray:
    eps = rng.normal(0, 1, n)
    out = np.empty(n)
    out[0] = eps[0]
    for i in range(1, n):
        out[i] = phi * out[i - 1] + np.sqrt(1 - phi ** 2) * eps[i]
    return out


def synthetic_weather(airport: str, rng: np.random.Generator, year: int = YEAR):
    """Retourne (observations, prévisions) horaires UTC, colonnes Open-Meteo."""
    cfg = AIRPORTS[airport]
    idx = pd.date_range(f"{year}-01-01", f"{year}-12-31 23:00", freq="h", tz="UTC")
    n = len(idx)
    doy = idx.dayofyear.to_numpy()
    hour = idx.hour.to_numpy()
    storm = _ar1(rng, n, 0.985)

    temp = (12 + 14 * np.sin(2 * np.pi * (doy - 110) / 366)
            - (cfg["latitude"] - 35) * 0.4
            + 4 * np.sin(2 * np.pi * (hour - 9) / 24) + 2 * _ar1(rng, n, 0.95))
    wind = rng.gamma(2.5, 5.0, n) + np.clip(storm, 0, None) * 8
    gust = wind * (1.4 + 0.4 * rng.random(n))
    precip = np.where(storm > 1.2, (storm - 1.2) * 2.0 * rng.gamma(1.0, 1.0, n), 0.0)
    rain = np.where(temp > 1, precip, 0.0)
    snow = np.where(temp <= 1, precip * 0.7, 0.0)
    rh = np.clip(60 + storm * 10 + rng.normal(0, 8, n), 25, 100)
    dew = temp - (100 - rh) / 5
    pressure = 1013 - storm * 4 + rng.normal(0, 2, n)
    cloud = np.clip(40 + storm * 20 + rng.normal(0, 15, n), 0, 100)
    cloud_low = np.clip(cloud * 0.6 + rng.normal(0, 8, n), 0, 100)
    wdir = rng.uniform(0, 360, n)
    code = np.zeros(n, dtype=int)
    code[cloud > 80] = 3
    code[rain > 0.1] = 61
    code[snow > 0.1] = 71
    code[(precip > 3) & (temp > 15) & (gust > 50)] = 95
    visibility = np.clip(24000 - storm.clip(0) * 3000 - precip * 1500
                         + rng.normal(0, 800, n), 200, 24000)

    obs = pd.DataFrame({
        "time": idx, "temperature_2m": temp, "relative_humidity_2m": rh,
        "dew_point_2m": dew, "precipitation": precip, "rain": rain,
        "snowfall": snow, "weather_code": code, "pressure_msl": pressure,
        "cloud_cover": cloud, "cloud_cover_low": cloud_low,
        "wind_speed_10m": wind, "wind_direction_10m": wdir, "wind_gusts_10m": gust,
    })
    fc = obs.copy()
    fc["temperature_2m"] += rng.normal(0, 1.0, n)
    fc["dew_point_2m"] += rng.normal(0, 1.0, n)
    fc["wind_speed_10m"] = (fc["wind_speed_10m"] * rng.normal(1, 0.10, n)).clip(0)
    fc["wind_gusts_10m"] = (fc["wind_gusts_10m"] * rng.normal(1, 0.12, n)).clip(0)
    fc["precipitation"] = (fc["precipitation"] * rng.normal(1, 0.25, n)).clip(0)
    fc["rain"] = np.where(fc["temperature_2m"] > 1, fc["precipitation"], 0.0)
    fc["snowfall"] = np.where(fc["temperature_2m"] <= 1, fc["precipitation"] * 0.7, 0.0)
    fc["visibility"] = visibility
    for df in (obs, fc):
        df["airport"] = airport
        df["latitude"] = cfg["latitude"]
        df["longitude"] = cfg["longitude"]
    return obs[["time"] + HOURLY_VARIABLES + ["airport", "latitude", "longitude"]], \
        fc[["time"] + FORECAST_VARIABLES + ["airport", "latitude", "longitude"]]


def _severity(gust, precip, snow, vis):
    return (0.03 * max(gust - 30.0, 0.0) + 0.5 * min(precip, 5.0)
            + 0.8 * min(snow, 3.0) + (0.4 if vis < 5000 else 0.0))


def generate_synthetic_dataset(paths: Paths, n_tails: int = 30, legs_per_day: int = 3,
                               seed: int = 7, year: int = YEAR) -> dict:
    """Écrit des CSV BTS mensuels + météo (archive & prévision) dans `paths`."""
    paths.ensure()
    rng = np.random.default_rng(seed)

    # --- météo -----------------------------------------------------------
    obs_tables, fc_tables, sev = {}, {}, {}
    for ap in AIRPORTS:
        obs, fc = synthetic_weather(ap, rng, year)
        obs_tables[ap], fc_tables[ap] = obs, fc
        sev[ap] = np.array([_severity(g, p, s, v) for g, p, s, v in zip(
            obs["wind_gusts_10m"], obs["precipitation"], obs["snowfall"],
            fc["visibility"])])
        obs.to_csv(paths.raw_weather / f"weather_{ap}_{year}.csv", index=False)
        fc.to_csv(paths.raw_forecast / f"forecast_{ap}_{year}.csv", index=False)
    t0 = pd.Timestamp(f"{year}-01-01", tz="UTC")

    # --- vols : chaînes de rotation par avion et par jour -------------------
    pool = list(AIRPORTS) * 3 + list(OTHER_AIRPORTS)
    rows = []
    days = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")
    tails = [(f"N{100 + i}{CARRIERS[i % len(CARRIERS)]}", CARRIERS[i % len(CARRIERS)])
             for i in range(n_tails)]
    flight_no = 1
    for day in days:
        month = day.month
        for tail, carrier in tails:
            origin = pool[rng.integers(len(pool))]
            start_local = day + pd.Timedelta(minutes=int(rng.integers(5 * 60, 12 * 60)))
            dep_utc = pd.Timestamp(start_local).tz_localize(
                ALL_TZ[origin], ambiguous=True, nonexistent="shift_forward").tz_convert("UTC")
            prev_arr_delay = 0.0
            for _ in range(legs_per_day):
                dest = origin
                while dest == origin:
                    dest = pool[rng.integers(len(pool))]
                block = int(rng.integers(90, 360))
                arr_utc = dep_utc + pd.Timedelta(minutes=block)

                if origin in sev:
                    h = int((dep_utc.floor("h") - t0) / pd.Timedelta(hours=1))
                    h = min(max(h, 0), len(sev[origin]) - 1)
                    s_w = sev[origin][h]
                else:
                    s_w = 0.0
                local_hour = dep_utc.tz_convert(ALL_TZ[origin]).hour
                s = (s_w + AIRPORT_EFFECT.get(origin, 0.1) + CARRIER_EFFECT[carrier]
                     + (0.3 if 15 <= local_hour <= 20 else -0.2 if local_hour < 9 else 0.0)
                     + (0.15 if month in (6, 7, 8, 12) else 0.0)
                     + 0.4 * max(prev_arr_delay, 0.0) / 30.0 - 0.10)

                cancelled = rng.random() < 0.004 + 0.03 * max(s_w - 0.8, 0)
                diverted = (not cancelled) and rng.random() < 0.002
                if cancelled:
                    dep_delay = arr_delay = np.nan
                elif rng.random() < np.clip(0.12 + 0.25 * s, 0.02, 0.85):
                    dep_delay = float(rng.exponential(25 * (0.7 + max(s, 0))))
                    arr_delay = dep_delay + rng.normal(-3, 10)
                else:
                    dep_delay = float(rng.normal(-3, 4))
                    arr_delay = dep_delay + rng.normal(-3, 8)
                if diverted:
                    arr_delay = np.nan
                if not cancelled:
                    dep_delay = float(np.round(dep_delay))
                    if not diverted:
                        arr_delay = float(np.round(arr_delay))

                o_tz, d_tz = ALL_TZ[origin], ALL_TZ[dest]
                dep_loc = dep_utc.tz_convert(o_tz)
                arr_loc = arr_utc.tz_convert(d_tz)

                def hhmm(ts):
                    return int(ts.hour * 100 + ts.minute)

                rec = {
                    "Year": year, "Month": dep_loc.month, "DayofMonth": dep_loc.day,
                    "FlightDate": dep_loc.strftime("%Y-%m-%d"),
                    "Reporting_Airline": carrier, "Tail_Number": tail,
                    "Flight_Number_Reporting_Airline": flight_no,
                    "Origin": origin, "Dest": dest,
                    "CRSDepTime": hhmm(dep_loc), "CRSArrTime": hhmm(arr_loc),
                    "CRSElapsedTime": float(block), "Distance": float(block * 7),
                    "Cancelled": float(cancelled), "Diverted": float(diverted),
                    "CancellationCode": "B" if cancelled else np.nan,
                }
                if not cancelled:
                    act_dep = dep_loc + pd.Timedelta(minutes=dep_delay)
                    rec["DepTime"] = hhmm(act_dep)
                    rec["DepDelay"] = round(dep_delay, 0)
                    rec["DepDel15"] = float(dep_delay >= 15)
                    rec["TaxiOut"] = round(10 + rng.exponential(6), 0)
                    if not diverted:
                        act_arr = arr_loc + pd.Timedelta(minutes=arr_delay)
                        rec["ArrTime"] = hhmm(act_arr)
                        rec["ArrDelay"] = round(arr_delay, 0)
                        rec["ArrDel15"] = float(arr_delay >= 15)
                        rec["ActualElapsedTime"] = round(block + arr_delay - dep_delay, 0)
                        if arr_delay >= 15:
                            w = rng.dirichlet(np.ones(4)) * arr_delay
                            (rec["CarrierDelay"], rec["WeatherDelay"], rec["NASDelay"],
                             rec["LateAircraftDelay"]) = [round(x, 0) for x in w]
                            rec["SecurityDelay"] = 0.0
                if dep_loc.year == year:
                    rows.append(rec)
                flight_no += 1

                # la rotation continue : le delay se propage (annulé -> remise à zéro)
                prev_arr_delay = 0.0 if (cancelled or diverted) else float(arr_delay)
                turn = int(rng.integers(45, 120))
                dep_utc = arr_utc + pd.Timedelta(minutes=turn)
                origin = dest

    df = pd.DataFrame(rows)
    df["Unnamed: 109"] = np.nan  # la virgule finale des CSV BTS
    n_files = 0
    for m in range(1, 13):
        part = df[df["Month"] == m]
        part.to_csv(paths.raw_bts / f"BTS_{year}_{m:02d}.csv", index=False)
        n_files += 1
    paths.synthetic_marker.write_text(
        "Données synthétiques générées par aerosentinel.synthetic — ne pas interpréter.\n")
    return {"flights": len(df), "bts_files": n_files, "airports": list(AIRPORTS),
            "seed": seed}
