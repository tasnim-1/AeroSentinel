"""Phase 1 — Data Understanding : inventaire des datasets et rapport de qualité.

Produit :
  reports/dataset_inventory.csv   (un fichier = une ligne)
  reports/quality_report.md       (rapport lisible)
  reports/quality_summary.json    (métriques machine-lisibles)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .config import (AIRPORT_CODES, DEFAULT_PATHS, DELAY_THRESHOLD_MIN, Paths,
                     SYNTHETIC_BANNER)
from .integrate import BTS_RENAME, KEY_COLS, read_bts_month
from .io_utils import md_table

WEATHER_RANGES = {  # bornes physiques plausibles
    "temperature_2m": (-60, 60), "relative_humidity_2m": (0, 100),
    "precipitation": (0, 200), "snowfall": (0, 100), "pressure_msl": (850, 1100),
    "cloud_cover": (0, 100), "wind_speed_10m": (0, 250), "wind_gusts_10m": (0, 400),
    "wind_direction_10m": (0, 360), "visibility": (0, 100000),
}


def _expected_hours(year_series: pd.Series) -> int:
    y = int(year_series.dt.year.mode().iloc[0])
    return 8784 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 8760


def bts_quality(paths: Paths) -> dict:
    files = sorted(paths.raw_bts.glob("BTS_*.csv"))
    if not files:
        return {"available": False}
    inv, frames = [], []
    for f in files:
        header = pd.read_csv(f, nrows=0)
        df = read_bts_month(f)
        inv.append({
            "dataset": "BTS", "file": f.name, "rows": len(df),
            "columns_in_file": len(header.columns), "columns_kept": df.shape[1],
            "size_mb": round(f.stat().st_size / 1024 ** 2, 2),
            "date_min": str(df["flight_date"].min().date()),
            "date_max": str(df["flight_date"].max().date()),
        })
        frames.append(df)
    allf = pd.concat(frames, ignore_index=True)
    dup_mask = allf.duplicated(subset=KEY_COLS, keep=False)
    tgt = allf[allf["origin"].isin(AIRPORT_CODES)]

    # valeurs manquantes : on sépare « attendues » (annulé/dérouté) et « inattendues »
    done = tgt[(tgt["cancelled"] == 0) & (tgt["diverted"] == 0)]
    miss_all = tgt.isna().mean().rename("missing_pct_all") * 100
    miss_done = done.isna().mean().rename("missing_pct_completed") * 100
    miss = pd.concat([miss_all, miss_done, tgt.dtypes.astype(str).rename("dtype")], axis=1)
    miss = miss.reset_index().rename(columns={"index": "column"})

    checks = {
        "arr_del15_inconsistent": int(((done["arr_delay"] >= DELAY_THRESHOLD_MIN).astype(float)
                                       != done["arr_del15"]).sum()),
        "crs_dep_time_out_of_range": int((~tgt["crs_dep_time"].between(0, 2400)).sum()),
        "negative_distance": int((tgt["distance"] < 0).sum()),
        "arr_delay_gt_1000min": int((done["arr_delay"] > 1000).sum()),
        "arr_delay_min": float(done["arr_delay"].min()),
        "arr_delay_max": float(done["arr_delay"].max()),
        "cancelled_without_missing_arrival": int(((tgt["cancelled"] == 1)
                                                  & tgt["arr_delay"].notna()).sum()),
        "missing_tail_number_pct": float(tgt["tail_number"].isna().mean() * 100),
    }
    per_airport = (tgt.groupby("origin").agg(
        flights=("flight_date", "size"), days=("flight_date", "nunique"),
        cancelled_pct=("cancelled", lambda s: 100 * s.mean()),
        diverted_pct=("diverted", lambda s: 100 * s.mean()),
    ).reset_index())
    return {
        "available": True, "inventory": inv, "total_rows": int(len(allf)),
        "target_rows": int(len(tgt)), "duplicate_rows": int(dup_mask.sum()),
        "missing": miss, "checks": checks, "per_airport": per_airport,
        "months_found": len(files),
    }


def weather_quality(folder: Path, pattern: str, label: str) -> dict:
    files = sorted(Path(folder).glob(pattern))
    if not files:
        return {"available": False, "label": label}
    inv, rows = [], []
    for f in files:
        w = pd.read_csv(f)
        w["time"] = pd.to_datetime(w["time"], utc=True)
        exp = _expected_hours(w["time"])
        inv.append({"dataset": label, "file": f.name, "rows": len(w),
                    "columns_in_file": w.shape[1], "size_mb": round(f.stat().st_size / 1024 ** 2, 2),
                    "date_min": str(w["time"].min().date()), "date_max": str(w["time"].max().date())})
        gaps = w["time"].sort_values().diff().dropna()
        rec = {"airport": w["airport"].iloc[0] if "airport" in w else f.stem,
               "rows": len(w), "expected_rows": exp,
               "duplicate_timestamps": int(w["time"].duplicated().sum()),
               "time_gaps": int((gaps != pd.Timedelta(hours=1)).sum()),
               "missing_cells_pct": float(w.drop(columns=["time"]).isna().mean().mean() * 100)}
        oor = 0
        for col, (lo, hi) in WEATHER_RANGES.items():
            if col in w:
                oor += int(((w[col] < lo) | (w[col] > hi)).sum())
        rec["out_of_range_values"] = oor
        rows.append(rec)
    return {"available": True, "label": label, "inventory": inv,
            "per_airport": pd.DataFrame(rows)}


def run_quality(paths: Paths = DEFAULT_PATHS) -> dict:
    paths.ensure()
    bts = bts_quality(paths)
    obs = weather_quality(paths.raw_weather, "weather_*.csv", "Open-Meteo archive (observations)")
    fc = weather_quality(paths.raw_forecast, "forecast_*.csv", "Open-Meteo Historical Forecast")

    inv_rows = []
    for part in (bts, obs, fc):
        inv_rows += part.get("inventory", [])
    inv = pd.DataFrame(inv_rows)
    inv.to_csv(paths.reports / "dataset_inventory.csv", index=False)

    L = ["# Rapport de qualité des données — Phase 1", ""]
    if paths.is_synthetic:
        L += [f"> {SYNTHETIC_BANNER}", ""]
    L += ["## 1. Inventaire des datasets", "", md_table(inv), ""]

    problems = []
    if bts["available"]:
        L += ["## 2. BTS — vols", "",
              f"- Mois trouvés : **{bts['months_found']}/12**",
              f"- Lignes (tous aéroports) : **{bts['total_rows']:,}**",
              f"- Lignes avec départ dans ATL/ORD/DFW/DEN/JFK : **{bts['target_rows']:,}**",
              f"- Lignes appartenant à un doublon (clé {', '.join(KEY_COLS)}) : "
              f"**{bts['duplicate_rows']:,}**", ""]
        L += ["### Vols par aéroport", "", md_table(bts["per_airport"]), ""]
        L += ["### Valeurs manquantes (aéroports cibles)", "",
              "Les colonnes d'arrivée sont **normalement** vides pour les vols annulés/déroutés "
              "(`missing_pct_all` ≫ `missing_pct_completed` est attendu). Un taux élevé "
              "dans `missing_pct_completed` est en revanche suspect.", "",
              md_table(bts["missing"].sort_values("missing_pct_all", ascending=False)), ""]
        L += ["### Contrôles de cohérence", "",
              md_table(pd.DataFrame([bts["checks"]]).T.reset_index()
                       .rename(columns={"index": "contrôle", 0: "valeur"})), ""]
        if bts["months_found"] < 12:
            problems.append(f"Seulement {bts['months_found']}/12 mois BTS.")
        if bts["duplicate_rows"]:
            problems.append(f"{bts['duplicate_rows']} lignes en doublon (supprimées à l'intégration).")
        if bts["checks"]["arr_del15_inconsistent"]:
            problems.append("ArrDel15 incohérent avec ArrDelay sur certaines lignes.")
    else:
        L += ["## 2. BTS — vols", "", "_Aucun fichier trouvé : lance `ingestion/ingest_bts.py`._", ""]
        problems.append("BTS absent.")

    for i, part in enumerate((obs, fc), start=3):
        L += [f"## {i}. {part['label']}", ""]
        if not part["available"]:
            L += ["_Aucun fichier trouvé._", ""]
            problems.append(f"{part['label']} absent.")
            continue
        pa = part["per_airport"]
        L += [md_table(pa), ""]
        if (pa["rows"] != pa["expected_rows"]).any():
            problems.append(f"{part['label']} : nombre de lignes ≠ attendu pour certains aéroports.")
        if pa["duplicate_timestamps"].sum():
            problems.append(f"{part['label']} : horodatages dupliqués.")
        if pa["out_of_range_values"].sum():
            problems.append(f"{part['label']} : valeurs hors bornes physiques.")

    L += ["## 5. Synthèse", ""]
    L += [f"- ⚠️ {p}" for p in problems] if problems else ["- ✅ Aucun problème bloquant détecté."]
    L += ["", "## 6. Limites connues (à citer à la soutenance)", "",
          "- L'archive ERA5 est une **réanalyse** : adaptée à l'analyse rétrospective, "
          "pas à la prédiction temps réel. Les features du modèle utilisent l'API *Historical Forecast*.",
          "- La visibilité n'est pas disponible dans l'archive ERA5.",
          "- La grille météo (≈ 9–25 km) n'est pas une mesure ponctuelle de piste (METAR).",
          "- Les causes de retard BTS (`CarrierDelay`, …) sont connues après le vol : "
          "jamais utilisées comme variables prédictives."]

    (paths.reports / "quality_report.md").write_text("\n".join(L), encoding="utf-8")
    summary = {"problems": problems, "bts_available": bts["available"],
               "bts_target_rows": bts.get("target_rows"), "duplicates": bts.get("duplicate_rows"),
               "synthetic": paths.is_synthetic}
    (paths.reports / "quality_summary.json").write_text(json.dumps(summary, indent=2))
    return summary
