"""Démo en ligne de commande d'AeroSentinel AI (plan B si Streamlit ne démarre pas).

    python scripts/demo.py                 # choisit un vol à risque élevé dans la période de test
    python scripts/demo.py --flight-id 20241215-DL123-ATLJFK-1630

Montre : prédiction calibrée -> explication (Shapley) -> recommandation -> what-if -> les 2 agents.
Écrit aussi reports/figures/demo_explanation.png (à mettre dans tes slides).
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from aerosentinel.agents import Orchestrator, ProjectContext
from aerosentinel.config import Paths, SYNTHETIC_BANNER
from aerosentinel.modeling import temporal_split


def pick_flight(ctx: ProjectContext, level: str = "Élevé") -> str:
    """Vol de la période de test dont le risque est le plus représentatif du niveau demandé."""
    m, d = ctx.model, ctx.features
    d = d[d["is_modeling_row"]]
    *_, te = temporal_split(d, m.meta["train_end"], m.meta["val_end"])
    s = d[te].sample(min(3000, int(te.sum())), random_state=3)
    p = m.predict_proba(s)
    s = s.assign(p=p)
    pool = s[[m.risk_level(x) == level for x in p]]
    pool = pool if len(pool) else s
    return pool.sort_values("p", ascending=False).iloc[len(pool) // 10]["flight_id"]


def explanation_figure(exp, fid: str, out: Path) -> None:
    top = pd.concat([exp.top(6, "up"), exp.top(6, "down")]).sort_values("contribution")
    labels = top["label"] + " (" + top["value"].astype(str) + ")"
    colors = ["#c62828" if c > 0 else "#2e7d32" for c in top["contribution"]]
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.barh(labels, top["contribution"] * 100, color=colors)
    ax.axvline(0, color="k", lw=0.8)
    ax.set_xlabel("Contribution au risque (points de %)")
    ax.set_title(f"Pourquoi ce risque ? Vol {fid}\nRisque estimé {exp.probability:.0%} "
                 f"(référence moyenne {exp.base_probability:.0%})", loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def title(t: str) -> None:
    print("\n" + "=" * 78 + f"\n{t}\n" + "=" * 78)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--flight-id")
    ap.add_argument("--level", default="Élevé", choices=["Faible", "Modéré", "Élevé"])
    a = ap.parse_args()
    warnings.filterwarnings("ignore")
    paths = Paths(a.root)
    ctx = ProjectContext(paths)
    if not ctx.has_model:
        sys.exit("Modèle absent : lance d'abord python scripts/run_pipeline.py")
    orch = Orchestrator(ctx, use_llm=False)
    if paths.is_synthetic:
        print(SYNTHETIC_BANNER)

    fid = a.flight_id or pick_flight(ctx, a.level)
    title("1. QUESTION DU PRODUIT : à 2 h du départ, quel risque, pourquoi, que faire ?")
    print(f"Vol analysé : {fid}")

    title("2. AGENT 2 — ML Risk & Decision Advisor (prédiction + explication + recommandation)")
    r = orch.ask("Analyse ce vol", flight_id=fid)
    print(r.text)
    print(f"\n[outils appelés : {', '.join(c['name'] for c in r.tool_calls)}]")

    title("3. EXPLICATION VISUELLE")
    row = ctx.features[ctx.features["flight_id"] == fid].head(1)
    exp = ctx.explainer.explain(row, n_permutations=200)
    out = paths.figures / "demo_explanation.png"
    explanation_figure(exp, fid, out)
    print(f"Figure enregistrée : {out}")
    print("Contribution par famille :")
    for g in exp.by_group().itertuples():
        print(f"  {g.group:<35} {g.contribution * 100:+.1f} pts")

    title("4. WHAT-IF (simulation du modèle, pas de la causalité)")
    r = orch.ask(f"Et si les rafales atteignaient 70 km/h et la pluie 4 mm ?", flight_id=fid)
    wi = r.data.get("what_if")
    if wi and "error" not in wi:
        print(f"Risque {wi['baseline_probability']:.0%} -> {wi['scenario_probability']:.0%} "
              f"({wi['delta'] * 100:+.1f} pts, niveau {wi['baseline_level']} -> {wi['scenario_level']})")
        print(wi["disclaimer"])

    title("5. AGENT 1 — Flight & Weather Analyst (statistiques réelles)")
    for q in ["Quels aéroports ont connu le plus de retards ?", "Compare JFK et ATL",
              "Quelle est la situation pendant les périodes de fortes précipitations ?",
              "Quels sont les principaux facteurs associés aux retards ?"]:
        print(f"\n❓ {q}")
        print(orch.ask(q).text)
    print("\nDémo terminée.")


if __name__ == "__main__":
    main()
