"""Phase 5 — Machine Learning & Prediction.

* découpage TEMPOREL strict (entraînement < validation < test) ;
* modèles : régression logistique (baseline), Random Forest, HistGradientBoosting
  (scikit-learn), + XGBoost et LightGBM s'ils sont installés ;
* sélection sur la validation (PR-AUC), jamais sur le test ;
* calibration isotonique ajustée sur la validation ;
* métriques : ROC-AUC, PR-AUC, precision, recall, F1, Brier, ECE + calibration.
"""
from __future__ import annotations

import json
import time
import warnings
from dataclasses import dataclass, field

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, f1_score,
                             precision_recall_curve, precision_score, recall_score,
                             roc_auc_score, roc_curve)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from .config import (DEFAULT_PATHS, RISK_LEVEL_LABELS, SYNTHETIC_BANNER, TRAIN_END, VAL_END,
                     Paths)
from .features import TARGET, assert_no_leakage, select_features
from .io_utils import load_table, md_table, save_table

MODEL_FILE = "aerosentinel_model.joblib"


# ---------------------------------------------------------------------------
# Découpage temporel
# ---------------------------------------------------------------------------
def temporal_split(df: pd.DataFrame, train_end: str = TRAIN_END, val_end: str = VAL_END):
    d = df["flight_date"]
    train = d <= pd.Timestamp(train_end)
    val = (d > pd.Timestamp(train_end)) & (d <= pd.Timestamp(val_end))
    test = d > pd.Timestamp(val_end)
    return train, val, test


# ---------------------------------------------------------------------------
# Pré-traitement et modèles candidats
# ---------------------------------------------------------------------------
def make_preprocessor(kind: str, numeric: list[str], categorical: list[str]) -> ColumnTransformer:
    if kind == "linear":
        num = Pipeline([("imp", SimpleImputer(strategy="median", add_indicator=True)),
                        ("sc", StandardScaler())])
        cat = OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=0.005,
                            sparse_output=False, dtype=np.float32)
    else:
        num = "passthrough"
        # Les catégories rares (ex. destinations peu fréquentes : ~270 aéroports dans les vrais
        # BTS) sont regroupées en une catégorie « autres » ; HistGradientBoosting plafonne à 255.
        cat = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan,
                             encoded_missing_value=np.nan, min_frequency=30, max_categories=200)
    return ColumnTransformer([("num", num, numeric), ("cat", cat, categorical)],
                             verbose_feature_names_out=False, sparse_threshold=0.0)


def candidate_models(numeric: list[str], categorical: list[str], seed: int = 42) -> dict:
    cat_idx = list(range(len(numeric), len(numeric) + len(categorical)))
    models = {
        "logreg": Pipeline([("pre", make_preprocessor("linear", numeric, categorical)),
                            ("clf", LogisticRegression(max_iter=400, C=1.0))]),
        "random_forest": Pipeline([
            ("pre", make_preprocessor("tree", numeric, categorical)),
            ("clf", RandomForestClassifier(n_estimators=200, min_samples_leaf=40, max_features="sqrt",
                                           n_jobs=-1, random_state=seed))]),
        "hist_gb": Pipeline([
            ("pre", make_preprocessor("tree", numeric, categorical)),
            ("clf", HistGradientBoostingClassifier(
                learning_rate=0.06, max_iter=300, max_leaf_nodes=31, min_samples_leaf=40,
                l2_regularization=1.0, categorical_features=cat_idx, early_stopping=True,
                validation_fraction=0.1, n_iter_no_change=20, random_state=seed))]),
    }
    try:
        from xgboost import XGBClassifier
        models["xgboost"] = Pipeline([
            ("pre", make_preprocessor("tree", numeric, categorical)),
            ("clf", XGBClassifier(n_estimators=400, max_depth=6, learning_rate=0.06, subsample=0.8,
                                  colsample_bytree=0.8, tree_method="hist", eval_metric="logloss",
                                  n_jobs=-1, random_state=seed))])
    except Exception:
        warnings.warn("xgboost non installé : modèle ignoré.")
    try:
        from lightgbm import LGBMClassifier
        models["lightgbm"] = Pipeline([
            ("pre", make_preprocessor("tree", numeric, categorical)),
            ("clf", LGBMClassifier(n_estimators=400, learning_rate=0.06, num_leaves=63,
                                   subsample=0.8, colsample_bytree=0.8, min_child_samples=40,
                                   random_state=seed, verbose=-1))])
    except Exception:
        warnings.warn("lightgbm non installé : modèle ignoré.")
    return models


MAX_TRAIN_ROWS = {"logreg": 600_000, "random_forest": 300_000}


# ---------------------------------------------------------------------------
# Métriques
# ---------------------------------------------------------------------------
def expected_calibration_error(y: np.ndarray, p: np.ndarray, n_bins: int = 10) -> float:
    order = np.argsort(p)
    y, p = y[order], p[order]
    bins = np.array_split(np.arange(len(p)), n_bins)
    return float(sum(len(b) / len(p) * abs(y[b].mean() - p[b].mean()) for b in bins if len(b)))


def evaluate_probs(y, p, threshold: float = 0.5) -> dict:
    y, p = np.asarray(y).astype(int), np.asarray(p, dtype=float)
    pred = (p >= threshold).astype(int)
    out = {"n": int(len(y)), "base_rate": float(y.mean()), "threshold": float(threshold)}
    if len(np.unique(y)) < 2:
        return out
    out.update({
        "roc_auc": float(roc_auc_score(y, p)),
        "pr_auc": float(average_precision_score(y, p)),
        "brier": float(brier_score_loss(y, np.clip(p, 0, 1))),
        "ece": expected_calibration_error(y, p),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
    })
    return out


def best_f1_threshold(y, p) -> float:
    prec, rec, thr = precision_recall_curve(y, p)
    f1 = 2 * prec[:-1] * rec[:-1] / np.clip(prec[:-1] + rec[:-1], 1e-12, None)
    return float(thr[int(np.argmax(f1))]) if len(thr) else 0.5


# ---------------------------------------------------------------------------
# Modèle livrable
# ---------------------------------------------------------------------------
@dataclass
class RiskModel:
    """Pipeline + calibrateur + métadonnées, sérialisé avec joblib."""
    pipeline: Pipeline
    calibrator: IsotonicRegression
    numeric: list[str]
    categorical: list[str]
    threshold: float
    risk_cutoffs: tuple[float, float]
    model_name: str
    base_rate: float
    metrics: dict = field(default_factory=dict)
    background: pd.DataFrame | None = None
    origin_hour_rates: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    @property
    def features(self) -> list[str]:
        return self.numeric + self.categorical

    def predict_raw(self, X: pd.DataFrame) -> np.ndarray:
        return self.pipeline.predict_proba(X[self.features])[:, 1]

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return np.clip(self.calibrator.predict(self.predict_raw(X)), 0.0, 1.0)

    def risk_level(self, p: float) -> str:
        low, high = self.risk_cutoffs
        return RISK_LEVEL_LABELS[0] if p < low else RISK_LEVEL_LABELS[1] if p < high else RISK_LEVEL_LABELS[2]


def compute_risk_cutoffs(base_rate: float) -> tuple[float, float]:
    """Faible < 0,75 × taux de base ; Élevé ≥ 2 × taux de base (plafonné à 0,6)."""
    return (round(0.75 * base_rate, 3), round(min(2.0 * base_rate, 0.6), 3))


def save_model(model: RiskModel, paths: Paths) -> None:
    paths.models.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, paths.models / MODEL_FILE)


def load_model(paths: Paths = DEFAULT_PATHS) -> RiskModel:
    f = paths.models / MODEL_FILE
    if not f.exists():
        raise FileNotFoundError(f"Modèle introuvable : {f}. Lance l'étape `train`.")
    return joblib.load(f)


# ---------------------------------------------------------------------------
# Entraînement
# ---------------------------------------------------------------------------
def _subsample(X: pd.DataFrame, y: pd.Series, n: int, seed: int):
    if len(X) <= n:
        return X, y
    idx = X.sample(n, random_state=seed).index
    return X.loc[idx], y.loc[idx]


def train_models(df: pd.DataFrame, paths: Paths = DEFAULT_PATHS, seed: int = 42,
                 train_end: str = TRAIN_END, val_end: str = VAL_END,
                 only: list[str] | None = None, make_plots: bool = True) -> tuple[RiskModel, dict]:
    paths.ensure()
    d = df[df["is_modeling_row"]].copy()
    numeric, categorical = select_features(d)
    assert_no_leakage(numeric + categorical)
    tr, va, te = temporal_split(d, train_end, val_end)
    if tr.sum() < 100 or va.sum() < 50 or te.sum() < 50:
        raise ValueError(f"Découpage temporel trop petit : train={tr.sum()}, val={va.sum()}, test={te.sum()}")
    feats = numeric + categorical
    X, y = d[feats], d[TARGET].astype(int)
    Xtr, ytr, Xva, yva, Xte, yte = X[tr], y[tr], X[va], y[va], X[te], y[te]

    results, fitted, val_p, test_p = [], {}, {}, {}
    models = candidate_models(numeric, categorical, seed)
    if only:
        models = {k: v for k, v in models.items() if k in only}
    for name, pipe in models.items():
        t0 = time.time()
        Xs, ys = _subsample(Xtr, ytr, MAX_TRAIN_ROWS.get(name, len(Xtr)), seed)
        pipe.fit(Xs, ys)
        pv, pt = pipe.predict_proba(Xva)[:, 1], pipe.predict_proba(Xte)[:, 1]
        fitted[name], val_p[name], test_p[name] = pipe, pv, pt
        mv, mt = evaluate_probs(yva, pv, 0.5), evaluate_probs(yte, pt, 0.5)
        results.append({"model": name, "fit_seconds": round(time.time() - t0, 1),
                        **{f"val_{k}": v for k, v in mv.items() if k in ("roc_auc", "pr_auc", "brier")},
                        **{f"test_{k}": v for k, v in mt.items() if k in ("roc_auc", "pr_auc", "brier")}})
    comp = pd.DataFrame(results).sort_values("val_pr_auc", ascending=False).reset_index(drop=True)
    best = comp.loc[0, "model"]          # choix sur la VALIDATION uniquement

    calibrator = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
    calibrator.fit(val_p[best], yva)
    val_cal = calibrator.predict(val_p[best])
    test_raw, test_cal = test_p[best], calibrator.predict(test_p[best])
    threshold = best_f1_threshold(yva, val_cal)
    base_rate = float(ytr.mean())

    baselines = {
        "base_rate_constant": evaluate_probs(yte, np.full(len(yte), base_rate), threshold),
    }
    if "route_delay_rate_28d" in Xte:
        baselines["route_history_only"] = evaluate_probs(yte, Xte["route_delay_rate_28d"].fillna(base_rate), threshold)

    final = {
        "val_calibrated": evaluate_probs(yva, val_cal, threshold),
        "test_raw": evaluate_probs(yte, test_raw, threshold),
        "test_calibrated": evaluate_probs(yte, test_cal, threshold),
        "test_calibrated_at_0.5": evaluate_probs(yte, test_cal, 0.5),
    }

    # --- performances par sous-groupe (test) -------------------------------
    grp_rows = []
    tdf = d[te].assign(_y=yte.to_numpy(), _p=test_cal)
    for col, label in (("origin", "aéroport"), ("carrier", "compagnie"), ("month", "mois")):
        key = tdf[col] if col in tdf else tdf["flight_date"].dt.month
        for val, g in tdf.groupby(key):
            if len(g) >= 50 and g["_y"].nunique() == 2:
                grp_rows.append({"groupe": label, "valeur": val, "n": len(g),
                                 "taux_retard": g["_y"].mean(), "proba_moyenne": g["_p"].mean(),
                                 "roc_auc": roc_auc_score(g["_y"], g["_p"]),
                                 "pr_auc": average_precision_score(g["_y"], g["_p"])})
    by_group = pd.DataFrame(grp_rows)

    # --- importance par permutation (sur un échantillon du test) --------------
    nperm = min(len(Xte), 15000)
    Xp = Xte.sample(nperm, random_state=seed) if len(Xte) > nperm else Xte
    yp = yte.loc[Xp.index]
    pi = permutation_importance(fitted[best], Xp, yp, scoring="average_precision",
                                n_repeats=3, random_state=seed, n_jobs=1)
    importance = (pd.DataFrame({"feature": feats, "importance": pi.importances_mean,
                                "std": pi.importances_std})
                  .sort_values("importance", ascending=False).reset_index(drop=True))

    bg = Xtr.sample(min(500, len(Xtr)), random_state=seed)
    oh = (d[tr].assign(_y=ytr.to_numpy()).groupby(["origin", "dep_hour"])["_y"].mean().to_dict()
          if {"origin", "dep_hour"} <= set(d.columns) else {})
    model = RiskModel(
        pipeline=fitted[best], calibrator=calibrator, numeric=numeric, categorical=categorical,
        threshold=threshold, risk_cutoffs=compute_risk_cutoffs(base_rate), model_name=best,
        base_rate=base_rate, background=bg,
        origin_hour_rates={f"{k[0]}|{int(k[1])}": float(v) for k, v in oh.items()},
        meta={"train_end": train_end, "val_end": val_end, "n_train": int(tr.sum()),
              "n_val": int(va.sum()), "n_test": int(te.sum()), "synthetic": paths.is_synthetic,
              "train_period": [str(d[tr]["flight_date"].min().date()), str(d[tr]["flight_date"].max().date())],
              "test_period": [str(d[te]["flight_date"].min().date()), str(d[te]["flight_date"].max().date())]},
        metrics={"final": final, "baselines": baselines})

    save_model(model, paths)
    save_table(d[te][["flight_id", "flight_date", "origin", "carrier", "dest"]]
               .assign(y_true=yte.to_numpy(), p_raw=test_raw, p_calibrated=test_cal),
               paths.processed / "predictions_test")
    comp.to_csv(paths.reports / "model_comparison.csv", index=False)
    by_group.to_csv(paths.reports / "metrics_by_group.csv", index=False)
    importance.to_csv(paths.reports / "feature_importance_permutation.csv", index=False)
    summary = {"best_model": best, "threshold": threshold, "risk_cutoffs": model.risk_cutoffs,
               "base_rate_train": base_rate, "final": final, "baselines": baselines,
               "meta": model.meta, "comparison": comp.to_dict(orient="records")}
    (paths.reports / "model_metrics.json").write_text(json.dumps(summary, indent=2, default=float))

    figs = _plots(paths, comp, fitted, test_p, yte, test_cal, best) if make_plots else {}
    _write_report(paths, summary, comp, by_group, importance, figs)
    _mlflow_log(summary, best)
    return model, summary


# ---------------------------------------------------------------------------
# Graphiques et rapport
# ---------------------------------------------------------------------------
def _plots(paths, comp, fitted, test_p, yte, test_cal, best) -> dict:
    figs = {}
    paths.figures.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    for name, p in test_p.items():
        fpr, tpr, _ = roc_curve(yte, p)
        axes[0].plot(fpr, tpr, label=f"{name} ({roc_auc_score(yte, p):.3f})")
        pr, rc, _ = precision_recall_curve(yte, p)
        axes[1].plot(rc, pr, label=f"{name} ({average_precision_score(yte, p):.3f})")
    axes[0].plot([0, 1], [0, 1], "k--", lw=0.8)
    axes[0].set(title="ROC (test)", xlabel="Taux de faux positifs", ylabel="Taux de vrais positifs")
    axes[1].axhline(yte.mean(), color="k", ls="--", lw=0.8)
    axes[1].set(title="Précision–rappel (test)", xlabel="Rappel", ylabel="Précision")
    for a in axes[:2]:
        a.legend(fontsize=8); a.spines[["top", "right"]].set_visible(False)
    q = pd.qcut(pd.Series(test_cal), 10, duplicates="drop")
    cal = pd.DataFrame({"p": test_cal, "y": yte.to_numpy()}).groupby(q, observed=True).mean()
    axes[2].plot([0, cal.max().max()], [0, cal.max().max()], "k--", lw=0.8, label="parfait")
    axes[2].plot(cal["p"], cal["y"], "o-", label=f"{best} calibré")
    axes[2].set(title="Calibration (test, déciles)", xlabel="Probabilité prédite", ylabel="Fréquence observée")
    axes[2].legend(fontsize=8); axes[2].spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(paths.figures / "model_evaluation.png", dpi=140); plt.close(fig)
    figs["evaluation"] = "figures/model_evaluation.png"
    return figs


def _write_report(paths, summary, comp, by_group, importance, figs):
    f = summary["final"]
    L = ["# Rapport de modélisation — Phases 5 et 6", ""]
    if summary["meta"].get("synthetic"):
        L += [f"> {SYNTHETIC_BANNER}", ""]
    m = summary["meta"]
    L += ["## Protocole", "",
          f"- Cible : retard à l'arrivée ≥ 15 min ; horizon de prédiction : **2 h avant le départ programmé**.",
          f"- Découpage **temporel** : entraînement {m['train_period'][0]} → {m['train_end']} "
          f"({m['n_train']:,} vols) ; validation → {m['val_end']} ({m['n_val']:,}) ; "
          f"test {m['test_period'][0]} → {m['test_period'][1]} ({m['n_test']:,}).",
          "- Modèle choisi sur la **validation** (PR-AUC), jamais sur le test ; calibration isotonique "
          "ajustée sur la validation.", "",
          "## Comparaison des modèles", "", md_table(comp), "",
          f"**Modèle retenu : `{summary['best_model']}`.**", ""]
    if figs:
        L += [f"![]({figs['evaluation']})", ""]
    t = f["test_calibrated"]
    L += ["## Résultats sur le test (modèle retenu, calibré)", "",
          md_table(pd.DataFrame([
              {"mesure": k, "valeur": t.get(k)} for k in
              ("roc_auc", "pr_auc", "precision", "recall", "f1", "brier", "ece", "base_rate", "threshold")])), "",
          "Le seuil de décision maximise le F1 sur la validation. "
          f"Niveaux de risque : Faible < {summary['risk_cutoffs'][0]:.0%} ≤ Modéré < "
          f"{summary['risk_cutoffs'][1]:.0%} ≤ Élevé.", "",
          "### Références (baselines) sur le test", "",
          md_table(pd.DataFrame([{"baseline": k, **{kk: vv for kk, vv in v.items()
                                  if kk in ("roc_auc", "pr_auc", "brier")}}
                                 for k, v in summary["baselines"].items()])), "",
          "## Importance des variables (permutation, PR-AUC)", "", md_table(importance.head(20)), "",
          "## Performances par sous-groupe (test)", "", md_table(by_group), "",
          "## Limites", "",
          "- La période de test (fin d'année) contient des fêtes et de l'hiver : le taux de base peut différer "
          "de celui de l'entraînement (dérive).",
          "- Les prévisions météo historiques sont des *meilleures estimations* stitchées, pas les prévisions "
          "exactes émises 2 h avant le vol.",
          "- Le modèle prédit des probabilités, pas des causes."]
    (paths.reports / "model_report.md").write_text("\n".join(L), encoding="utf-8")


def _mlflow_log(summary: dict, best: str) -> None:
    try:
        import mlflow
    except Exception:
        return
    try:
        with mlflow.start_run(run_name=f"aerosentinel-{best}"):
            mlflow.log_param("best_model", best)
            for k, v in summary["final"]["test_calibrated"].items():
                if isinstance(v, (int, float)):
                    mlflow.log_metric(f"test_{k}", v)
    except Exception as e:  # le tracking ne doit jamais casser l'entraînement
        warnings.warn(f"MLflow ignoré : {e}")


def run_train(paths: Paths = DEFAULT_PATHS, **kw) -> dict:
    df = load_table(paths.processed / "features_dataset")
    _, summary = train_models(df, paths, **kw)
    return summary
