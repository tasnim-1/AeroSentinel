"""Pipeline reproductible AeroSentinel AI.

    python scripts/run_pipeline.py                    # données réelles déjà téléchargées
    python scripts/run_pipeline.py --synthetic        # test complet sans réseau (données FICTIVES)
    python scripts/run_pipeline.py --from features    # reprendre à une étape

Étapes : quality -> integrate -> eda -> features -> train -> explain
"""
from __future__ import annotations

import argparse
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from aerosentinel.config import Paths  # noqa: E402

STEPS = ["quality", "integrate", "eda", "features", "train", "explain"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--synthetic", action="store_true", help="génère des données fictives (test du pipeline)")
    ap.add_argument("--from", dest="start", choices=STEPS, default="quality")
    ap.add_argument("--only", choices=STEPS)
    ap.add_argument("--allow-observed-weather", action="store_true",
                    help="utilise la météo observée si les prévisions manquent (invalide l'horizon de 2 h)")
    ap.add_argument("--explain-samples", type=int, default=120)
    args = ap.parse_args()
    warnings.filterwarnings("ignore", category=FutureWarning)
    paths = Paths(args.root).ensure()

    if args.synthetic:
        from aerosentinel.synthetic import generate_synthetic_dataset
        print("⚠️  Génération de données SYNTHÉTIQUES (aucun résultat réel).")
        print(generate_synthetic_dataset(paths))
    elif paths.is_synthetic:
        print("⚠️  Le dossier data/raw contient des données synthétiques (SYNTHETIC_DATA.txt). "
              "Supprime data/raw et data/processed avant de passer aux données réelles.")

    steps = [args.only] if args.only else STEPS[STEPS.index(args.start):]
    for step in steps:
        t0 = time.time()
        print(f"\n▶ {step} ...")
        if step == "quality":
            from aerosentinel.quality import run_quality
            out = run_quality(paths)
        elif step == "integrate":
            from aerosentinel.integrate import build_duckdb_catalog, integrate
            out = integrate(paths, allow_observed_weather=args.allow_observed_weather)
            build_duckdb_catalog(paths)
        elif step == "eda":
            from aerosentinel.eda import run_eda
            out = run_eda(paths)["kpis"]
        elif step == "features":
            from aerosentinel.features import run_features
            out = {k: v for k, v in run_features(paths).items() if "features" not in k}
        elif step == "train":
            from aerosentinel.modeling import run_train
            s = run_train(paths)
            out = {"best_model": s["best_model"], **{k: round(v, 3) for k, v in
                   s["final"]["test_calibrated"].items() if isinstance(v, float)}}
        else:
            from aerosentinel.explain import run_explain
            out = run_explain(paths, args.explain_samples)
        print(f"  ✓ {step} ({time.time() - t0:.0f}s) {out}")
    print("\nTerminé. Rapports : reports/ ; dashboard : streamlit run app/streamlit_app.py")


if __name__ == "__main__":
    main()
