"""Préparation et envoi des tables AeroSentinel vers Zoho Analytics.

Deux modes :
  * défaut  : `--dry-run` — produit des CSV agrégés + un manifeste, sans identifiants ;
  * `--push` : importe ces CSV dans Zoho Analytics via l'API REST v2.

Règle importante : on n'envoie que des tables agrégées (quelques milliers de lignes),
jamais le brut BTS de 1,3 million de vols. Les identifiants sont lus depuis
l'environnement, jamais écrits dans le dépôt.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from .config import Paths
from .io_utils import load_table, table_exists

# Clé interne -> nom de table dans Zoho Analytics
TABLE_NAMES = {
    "airport_day": "AS_Airport_Day",
    "carrier_day": "AS_Carrier_Day",
    "weather_impact": "AS_Weather_Impact",
    "model_summary": "AS_Model_Summary",
    "model_calibration": "AS_Model_Calibration",
    "risk_shortlist": "AS_Risk_Shortlist",
}

FLIGHT_COLUMNS = [
    "flight_date", "origin", "carrier", "dest", "arr_delay", "cancelled", "diverted",
    "obs_precipitation", "obs_wind_gusts_10m",
]
FEATURE_COLUMNS = [
    "flight_id", "dep_hour", "sched_dep_utc", "prev_arr_delay_asof",
    "buffer_after_inbound_min", "fc_wind_gusts_10m",
]

ENV_KEYS = (
    "ZOHO_CLIENT_ID", "ZOHO_CLIENT_SECRET", "ZOHO_REFRESH_TOKEN",
    "ZOHO_ORG_ID", "ZOHO_WORKSPACE_ID",
)


# ---------------------------------------------------------------------------
# Configuration OAuth (aucun secret en dur)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ZohoConfig:
    client_id: str
    client_secret: str
    refresh_token: str
    org_id: str
    workspace_id: str
    accounts_host: str = "accounts.zoho.com"
    api_base: str = "https://analyticsapi.zoho.com/restapi/v2"

    @classmethod
    def from_env(cls) -> "ZohoConfig":
        missing = [k for k in ENV_KEYS if not os.environ.get(k)]
        if missing:
            raise ValueError(
                "Variables d'environnement Zoho manquantes : " + ", ".join(missing)
                + ". Voir docs/ZOHO_ANALYTICS.md."
            )
        return cls(
            client_id=os.environ["ZOHO_CLIENT_ID"],
            client_secret=os.environ["ZOHO_CLIENT_SECRET"],
            refresh_token=os.environ["ZOHO_REFRESH_TOKEN"],
            org_id=os.environ["ZOHO_ORG_ID"],
            workspace_id=os.environ["ZOHO_WORKSPACE_ID"],
            accounts_host=os.environ.get("ZOHO_ACCOUNTS_HOST", cls.accounts_host),
            api_base=os.environ.get("ZOHO_API_BASE", cls.api_base),
        )

    @property
    def token_url(self) -> str:
        return f"https://{self.accounts_host}/oauth/v2/token"


def get_access_token(cfg: ZohoConfig, session: requests.Session | None = None,
                     timeout: int = 30) -> str:
    """Échange le refresh token contre un access token (valable ~1 h)."""
    s = session or requests
    response = s.post(cfg.token_url, data={
        "refresh_token": cfg.refresh_token,
        "client_id": cfg.client_id,
        "client_secret": cfg.client_secret,
        "grant_type": "refresh_token",
    }, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if payload.get("error"):
        raise RuntimeError(f"OAuth Zoho : {payload['error']}")
    token = payload.get("access_token")
    if not token:
        raise RuntimeError("OAuth Zoho : aucun access_token dans la réponse.")
    return token


def import_csv(cfg: ZohoConfig, token: str, table_name: str, csv_path: Path,
               import_type: str = "TRUNCATEADD",
               session: requests.Session | None = None) -> dict:
    """Importe un CSV dans une table Zoho Analytics via l'API v2."""
    s = session or requests
    config = {
        "tableName": table_name,
        "fileType": "csv",
        "autoIdentify": "true",
        "importType": import_type,
    }
    url = f"{cfg.api_base}/workspaces/{cfg.workspace_id}/data"
    with Path(csv_path).open("rb") as handle:
        response = s.post(
            url,
            params={"CONFIG": json.dumps(config, separators=(",", ":"))},
            files={"FILE": (Path(csv_path).name, handle, "text/csv")},
            headers={
                "ZANALYTICS-ORGID": cfg.org_id,
                "Authorization": f"Zoho-oauthtoken {token}",
            },
            timeout=(30, 300),
        )
    response.raise_for_status()
    payload = response.json()
    if str(payload.get("status", "")).lower() != "success":
        raise RuntimeError(f"Import Zoho échoué pour {table_name} : {payload}")
    return payload


# ---------------------------------------------------------------------------
# Construction des tables agrégées
# ---------------------------------------------------------------------------
def _date_str(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s).dt.strftime("%Y-%m-%d")


def _precip_bin(s: pd.Series) -> pd.Series:
    v = pd.to_numeric(s, errors="coerce")
    return pd.cut(v, bins=[-0.001, 0, 1, 5, float("inf")],
                  labels=["0 mm", "0-1 mm", "1-5 mm", "> 5 mm"]).astype("object").fillna("inconnu")


def _gust_bin(s: pd.Series) -> pd.Series:
    v = pd.to_numeric(s, errors="coerce")
    return pd.cut(v, bins=[-0.001, 20, 40, 60, float("inf")],
                  labels=["< 20 km/h", "20-40 km/h", "40-60 km/h", "> 60 km/h"]).astype("object").fillna("inconnu")


def build_exports(paths: Paths, out_dir: Path, top_k: int = 10) -> list[dict]:
    """Écrit les CSV agrégés dans `out_dir` et retourne le manifeste."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    flights = load_table(paths.processed / "flights_integrated", columns=FLIGHT_COLUMNS)
    preds = load_table(paths.processed / "predictions_test")

    realized = flights[
        flights["arr_delay"].notna()
        & (flights["cancelled"].fillna(0) == 0)
        & (flights["diverted"].fillna(0) == 0)
    ].copy()
    realized["is_delayed"] = (realized["arr_delay"] >= 15).astype(int)
    realized["date"] = _date_str(realized["flight_date"])
    realized["precip_bin"] = _precip_bin(realized["obs_precipitation"])
    realized["gust_bin"] = _gust_bin(realized["obs_wind_gusts_10m"])

    airport_day = (realized.groupby(["date", "origin"], as_index=False)
                   .agg(flights=("is_delayed", "size"), delayed=("is_delayed", "sum"),
                        avg_arr_delay=("arr_delay", "mean"),
                        cancel_rate=("cancelled", "mean"),
                        avg_precipitation=("obs_precipitation", "mean"),
                        max_gust=("obs_wind_gusts_10m", "max")))
    airport_day["delay_rate"] = airport_day["delayed"] / airport_day["flights"]

    carrier_day = (realized.groupby(["date", "carrier", "origin"], as_index=False)
                   .agg(flights=("is_delayed", "size"), delayed=("is_delayed", "sum"),
                        avg_arr_delay=("arr_delay", "mean")))
    carrier_day["delay_rate"] = carrier_day["delayed"] / carrier_day["flights"]

    weather_impact = (realized.groupby(["origin", "precip_bin", "gust_bin"], as_index=False)
                      .agg(flights=("is_delayed", "size"), delayed=("is_delayed", "sum"),
                           avg_arr_delay=("arr_delay", "mean")))
    weather_impact["delay_rate"] = weather_impact["delayed"] / weather_impact["flights"]

    # Résumé des métriques du rapport (lecture défensive : rapport absent = table vide)
    summary_rows = []
    metrics_path = paths.reports / "model_metrics.json"
    if metrics_path.exists():
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        for split, values in (metrics.get("final") or {}).items():
            row = {"split": split}
            row.update(values)
            summary_rows.append(row)
    model_summary = pd.DataFrame(summary_rows)

    # Calibration par aéroport et décile de probabilité
    p = preds.copy()
    p["date"] = _date_str(p["flight_date"])
    p["decile"] = pd.qcut(p["p_calibrated"].rank(method="first"), 10, labels=False) + 1
    model_calibration = (p.groupby(["origin", "decile"], as_index=False)
                         .agg(flights=("y_true", "size"), observed_delayed=("y_true", "sum"),
                              mean_predicted=("p_calibrated", "mean")))
    model_calibration["observed_rate"] = (model_calibration["observed_delayed"]
                                          / model_calibration["flights"])

    # Shortlist : top-K vols par jour et aéroport (la cible n'est connue qu'après le vol)
    feature_path = paths.processed / "features_dataset"
    extra = pd.DataFrame(columns=["flight_id"])
    if table_exists(feature_path):
        extra = load_table(feature_path, columns=FEATURE_COLUMNS)
    short = p.merge(extra, on="flight_id", how="left") if "flight_id" in extra else p
    short["rank"] = (short.groupby(["date", "origin"])["p_calibrated"]
                     .rank(method="first", ascending=False).astype(int))
    short = short[short["rank"] <= top_k].sort_values(["date", "origin", "rank"])
    short = short.rename(columns={"y_true": "observed_delayed_backtest_only"})
    keep = [c for c in ["date", "rank", "flight_id", "origin", "dest", "carrier", "dep_hour",
                        "sched_dep_utc", "prev_arr_delay_asof", "buffer_after_inbound_min",
                        "fc_wind_gusts_10m", "p_calibrated", "observed_delayed_backtest_only"]
            if c in short.columns]
    risk_shortlist = short[keep].copy()

    frames = {
        "airport_day": airport_day,
        "carrier_day": carrier_day,
        "weather_impact": weather_impact,
        "model_summary": model_summary,
        "model_calibration": model_calibration,
        "risk_shortlist": risk_shortlist,
    }

    manifest = []
    for key, frame in frames.items():
        path = out_dir / f"{key}.csv"
        frame.to_csv(path, index=False, date_format="%Y-%m-%d")
        raw = path.read_bytes()
        manifest.append({
            "key": key,
            "zoho_table": TABLE_NAMES[key],
            "file": path.name,
            "rows": int(len(frame)),
            "columns": int(frame.shape[1]),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        })
    (out_dir / "manifest.json").write_text(
        json.dumps({
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "top_k": int(top_k),
            "tables": manifest,
        }, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest
