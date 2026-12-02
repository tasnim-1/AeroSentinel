"""Synchronisation AeroSentinel AI -> Zoho Analytics.

    # 1) Sans identifiants : produit les CSV agrégés + manifeste (recommandé pour démarrer)
    python scripts/sync_zoho.py

    # 2) Avec identifiants : pousse les tables dans Zoho Analytics
    python scripts/sync_zoho.py --push

    # 3) Ne pousser qu'une table
    python scripts/sync_zoho.py --push --only risk_shortlist

Les identifiants sont lus depuis l'environnement (voir docs/ZOHO_ANALYTICS.md).
Rien n'est envoyé sans le flag --push.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import requests  # noqa: E402

from aerosentinel.config import Paths  # noqa: E402
from aerosentinel.zoho import (ENV_KEYS, ZohoConfig, build_exports,  # noqa: E402
                               get_access_token, import_csv)

DEFAULT_OUT = ROOT / "reports" / "zoho_export"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--top-k", type=int, default=10,
                    help="nombre de vols par jour/aéroport dans la shortlist")
    ap.add_argument("--push", action="store_true",
                    help="envoie les CSV à Zoho (sinon simple export local)")
    ap.add_argument("--import-type", default="TRUNCATEADD",
                    choices=["TRUNCATEADD", "APPEND"])
    ap.add_argument("--only", help="ne traiter qu'une clé de table (ex. risk_shortlist)")
    args = ap.parse_args()

    paths = Paths(args.root)
    manifest = build_exports(paths, args.out, top_k=args.top_k)
    if args.only:
        manifest = [m for m in manifest if m["key"] == args.only]
        if not manifest:
            sys.exit(f"Table inconnue : {args.only}")

    print("=== AEROSENTINEL -> ZOHO ANALYTICS ===")
    print(f"Export local : {args.out}")
    for m in manifest:
        print(f"  {m['zoho_table']:<24} {m['rows']:>7,} lignes  "
              f"{m['columns']:>2} colonnes  {m['bytes'] / 1024:>8.1f} Ko")
    print(f"Manifeste : {args.out / 'manifest.json'}")

    if not args.push:
        print("\nMode dry-run : rien n'a été envoyé à Zoho.")
        print("Avec des identifiants, relance avec --push.")
        return

    try:
        cfg = ZohoConfig.from_env()
    except ValueError as exc:
        sys.exit(str(exc))

    with requests.Session() as session:
        print("\nObtention du token OAuth…")
        token = get_access_token(cfg, session=session)
        for m in manifest:
            csv_path = args.out / m["file"]
            print(f"Import de {m['zoho_table']}…")
            result = import_csv(cfg, token, m["zoho_table"], csv_path,
                                import_type=args.import_type, session=session)
            summary = result.get("data", {}).get("importSummary", {})
            print(f"  OK — {summary.get('successRowCount', '?')} lignes importées "
                  f"({summary.get('importType', args.import_type)})")

    print("\nSynchronisation Zoho terminée.")


if __name__ == "__main__":
    main()
