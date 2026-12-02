"""Collecte Open-Meteo partagée : archive (observations/réanalyse) et Historical Forecast."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "src"))
from aerosentinel.config import (AIRPORTS, ARCHIVE_API_URL, FORECAST_API_URL,  # noqa: E402
                                 FORECAST_VARIABLES, HOURLY_VARIABLES)

START_DATE, END_DATE = "2024-01-01", "2024-12-31"


def fetch_airport(url: str, airport: str, variables: list[str], retries: int = 4) -> pd.DataFrame:
    cfg = AIRPORTS[airport]
    params = {"latitude": cfg["latitude"], "longitude": cfg["longitude"], "start_date": START_DATE,
              "end_date": END_DATE, "hourly": ",".join(variables), "timezone": "UTC"}
    last = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, params=params, timeout=180)
            if r.status_code == 429:                       # limite de requêtes : attendre
                time.sleep(30 * attempt)
                continue
            r.raise_for_status()
            df = pd.DataFrame(r.json()["hourly"])
            df["time"] = pd.to_datetime(df["time"], utc=True)
            df["airport"], df["latitude"], df["longitude"] = airport, cfg["latitude"], cfg["longitude"]
            return df
        except Exception as e:
            last = e
            print(f"  tentative {attempt}/{retries} échouée : {e}")
            time.sleep(5 * attempt)
    raise RuntimeError(f"{airport} : échec après {retries} tentatives ({last})")


def collect(kind: str) -> None:
    if kind == "archive":
        url, variables, out_dir, prefix = ARCHIVE_API_URL, HOURLY_VARIABLES, BASE_DIR / "data/raw/weather", "weather"
    else:
        url, variables, out_dir, prefix = FORECAST_API_URL, FORECAST_VARIABLES, BASE_DIR / "data/raw/weather_forecast", "forecast"
    out_dir.mkdir(parents=True, exist_ok=True)
    failed = []
    print(f"===== OPEN-METEO ({kind}) =====")
    for ap in AIRPORTS:
        path = out_dir / f"{prefix}_{ap}_2024.csv"
        if path.exists() and path.stat().st_size > 0:
            print(f"{ap} : déjà présent, ignoré.")
            continue
        print(f"\nCollecte {kind} : {ap}")
        try:
            df = fetch_airport(url, ap, variables)
            expected = 8784                                  # 2024 est bissextile
            if len(df) != expected:
                print(f"  ⚠️ {len(df)} lignes au lieu de {expected}")
            df.to_csv(path, index=False)
            print(f"  sauvegardé : {path.name} ({len(df)} lignes, "
                  f"{df.drop(columns=['time', 'airport']).isna().mean().mean():.1%} de valeurs manquantes)")
        except Exception as e:
            print(f"  ERREUR : {e}")
            failed.append(ap)
        time.sleep(2)
    print(f"\nRésumé : {len(AIRPORTS) - len(failed)}/{len(AIRPORTS)} aéroports ; échoués : {failed}")
    if failed:
        print("Relance le script : seuls les aéroports manquants seront refaits.")
