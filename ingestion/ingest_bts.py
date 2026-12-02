"""Ingestion BTS (On-Time Reporting Carrier) — 12 mois de 2024.

Version corrigée de ton script : User-Agent explicite, écriture dans un
fichier .part (jamais de ZIP à moitié téléchargé), suppression optionnelle des
ZIP après extraction, import inutile retiré.

Usage : python ingestion/ingest_bts.py [--year 2024] [--keep-zips]
"""
from __future__ import annotations

import argparse
import shutil
import time
import zipfile
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent.parent
BTS_DIR = BASE_DIR / "data" / "raw" / "BTS"
ZIP_DIR = BTS_DIR / "zips"
CSV_DIR = BTS_DIR / "monthly_csv"

BASE_URL = ("https://transtats.bts.gov/PREZIP/"
            "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip")
HEADERS = {"User-Agent": "Mozilla/5.0 (AeroSentinel-AI academic project)"}


def download_month(year: int, month: int, keep_zip: bool) -> bool:
    ZIP_DIR.mkdir(parents=True, exist_ok=True)
    CSV_DIR.mkdir(parents=True, exist_ok=True)
    tag = f"{year}_{month:02d}"
    zip_path, part_path = ZIP_DIR / f"BTS_{tag}.zip", ZIP_DIR / f"BTS_{tag}.zip.part"
    csv_path = CSV_DIR / f"BTS_{tag}.csv"
    url = BASE_URL.format(year=year, month=month)

    print(f"\n{'=' * 50}\n TÉLÉCHARGEMENT : {tag}\n{'=' * 50}")
    if csv_path.exists() and csv_path.stat().st_size > 0:
        print("CSV déjà disponible, mois ignoré.")
        return True

    if not (zip_path.exists() and zipfile.is_zipfile(zip_path)):
        for attempt in range(1, 4):
            try:
                print(f"Tentative {attempt}/3...")
                with requests.get(url, stream=True, timeout=(30, 300), headers=HEADERS) as r:
                    r.raise_for_status()
                    with open(part_path, "wb") as f:
                        for chunk in r.iter_content(chunk_size=1024 * 1024):
                            if chunk:
                                f.write(chunk)
                if not zipfile.is_zipfile(part_path):
                    raise ValueError("Archive ZIP invalide.")
                part_path.replace(zip_path)          # renommage atomique
                print(f"Archive téléchargée : {zip_path.stat().st_size / 1024 ** 2:.1f} Mo")
                break
            except Exception as e:
                print(f"Erreur : {e}")
                part_path.unlink(missing_ok=True)
                if attempt == 3:
                    return False
                time.sleep(5 * attempt)

    try:
        with zipfile.ZipFile(zip_path) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
            if not names:
                raise ValueError("Aucun CSV dans le ZIP.")
            with archive.open(names[0]) as src, open(csv_path, "wb") as dst:
                shutil.copyfileobj(src, dst)
        if csv_path.stat().st_size == 0:
            raise ValueError("CSV extrait vide.")
        print(f"Extraction réussie : {csv_path.name} ({csv_path.stat().st_size / 1024 ** 2:.0f} Mo)")
        if not keep_zip:
            zip_path.unlink(missing_ok=True)
        return True
    except Exception as e:
        print(f"Erreur extraction : {e}")
        csv_path.unlink(missing_ok=True)
        return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=2024)
    ap.add_argument("--keep-zips", action="store_true", help="conserver les ZIP après extraction")
    args = ap.parse_args()

    print(f"\nAEROSENTINEL AI - BTS INGESTION ({args.year})")
    ok, failed = [], []
    for m in range(1, 13):
        (ok if download_month(args.year, m, args.keep_zips) else failed).append(m)
        time.sleep(2)
    print("\n" + "=" * 50 + f"\nMois réussis : {len(ok)}/12 ; échoués : {failed}")
    print(f"CSV dans : {CSV_DIR}")
    print("INGESTION BTS TERMINÉE." if not failed else "Relance le script : seuls les mois manquants seront refaits.")


if __name__ == "__main__":
    main()
