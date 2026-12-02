"""Phase 6 — Explainable AI.

Explications LOCALES : valeurs de Shapley estimées par échantillonnage de
permutations (modèle-agnostique). C'est la même quantité que SHAP (SHAP = valeurs
de Shapley), estimée par Monte-Carlo, sur l'échelle de la probabilité CALIBRÉE :

    p(vol) − p_moyenne(référence) = Σ contributions     (propriété d'efficience)

Cela fonctionne pour n'importe quel modèle retenu (logistique, forêt, boosting)
sans dépendre de la librairie `shap`. Si `shap` est installée, un graphique
SHAP « summary » global est en plus produit (arbres/linéaire).

Une contribution positive augmente le risque estimé, une négative le diminue.
Ce sont des associations apprises par le modèle, pas des causes certaines.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import DEFAULT_PATHS, Paths
from .features import feature_group
from .modeling import RiskModel

STATUS_FR = {"none": "aucun vol précédent", "landed": "déjà atterri", "in_air": "en vol",
             "not_departed": "pas encore parti", "cancelled": "annulé", "diverted": "dérouté"}

LABELS = {
    "fc_wind_gusts_10m": ("Rafales prévues", "{:.0f} km/h"),
    "fc_wind_speed_10m": ("Vent prévu", "{:.0f} km/h"),
    "fc_gust_max_next3h": ("Rafales max prévues (3 h)", "{:.0f} km/h"),
    "fc_precipitation": ("Précipitations prévues", "{:.1f} mm/h"),
    "fc_precip_next3h": ("Cumul de pluie prévu (3 h)", "{:.1f} mm"),
    "fc_snowfall": ("Neige prévue", "{:.1f} cm/h"),
    "fc_visibility": ("Visibilité prévue", "{:,.0f} m"),
    "fc_temperature_2m": ("Température prévue", "{:.0f} °C"),
    "fc_cloud_cover_low": ("Nuages bas prévus", "{:.0f} %"),
    "fc_cloud_cover": ("Couverture nuageuse prévue", "{:.0f} %"),
    "fc_pressure_msl": ("Pression prévue", "{:.0f} hPa"),
    "fc_relative_humidity_2m": ("Humidité prévue", "{:.0f} %"),
    "fc_dew_point_2m": ("Point de rosée prévu", "{:.0f} °C"),
    "fc_wind_direction_10m": ("Direction du vent prévue", "{:.0f}°"),
    "fc_temp_dewpoint_spread": ("Écart température–point de rosée", "{:.1f} °C"),
    "fc_is_thunderstorm": ("Code météo : orage", "{:.0f}"), "fc_is_snow": ("Code météo : neige", "{:.0f}"),
    "fc_is_freezing": ("Code météo : pluie verglaçante", "{:.0f}"), "fc_is_fog": ("Code météo : brouillard", "{:.0f}"),
    "fc_is_rain": ("Code météo : pluie", "{:.0f}"),
    "route_delay_rate_28d": ("Taux de retard récent sur la route", "{:.0%}"),
    "route_flights_28d": ("Vols récents sur la route", "{:.0f}"),
    "carrier_origin_delay_rate_28d": ("Taux de retard récent de la compagnie ici", "{:.0%}"),
    "origin_hour_delay_rate_28d": ("Taux de retard récent à cette heure ici", "{:.0%}"),
    "origin_delay_rate_7d": ("Taux de retard récent de l'aéroport (7 j)", "{:.0%}"),
    "origin_dep_count_3h": ("Départs de l'aéroport (3 h avant T)", "{:.0f}"),
    "origin_dep_delay_rate_3h": ("Part de départs en retard (3 h avant T)", "{:.0%}"),
    "origin_mean_dep_delay_3h": ("Retard moyen au départ (3 h avant T)", "{:.0f} min"),
    "has_prev_leg": ("Vol précédent identifié", "{:.0f}"),
    "prev_arr_delay_asof": ("Retard à l'arrivée du vol précédent", "{:.0f} min"),
    "prev_dep_delay_asof": ("Retard au départ du vol précédent", "{:.0f} min"),
    "inbound_delay_asof": ("Retard connu de l'avion entrant", "{:.0f} min"),
    "turnaround_sched_min": ("Temps d'escale programmé", "{:.0f} min"),
    "buffer_after_inbound_min": ("Marge restante après l'avion entrant", "{:.0f} min"),
    "dep_hour": ("Heure de départ", "{:.0f} h"), "dep_dow": ("Jour de la semaine", "{:.0f}"),
    "month": ("Mois", "{:.0f}"), "is_weekend": ("Week-end", "{:.0f}"),
    "is_peak_hour": ("Heure de pointe", "{:.0f}"), "is_holiday_window": ("Période de jours fériés", "{:.0f}"),
    "distance": ("Distance", "{:,.0f} mi"), "crs_elapsed_time": ("Durée programmée", "{:.0f} min"),
    "carrier": ("Compagnie", "{}"), "origin": ("Aéroport de départ", "{}"), "dest": ("Destination", "{}"),
    "prev_leg_status": ("Statut du vol précédent", "{}"),
}


def feature_label(name: str) -> str:
    return LABELS.get(name, (name, ""))[0]


def format_value(name: str, value) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "inconnu"
    if name == "prev_leg_status":
        return STATUS_FR.get(str(value), str(value))
    fmt = LABELS.get(name, (name, "{}"))[1] or "{}"
    try:
        return fmt.format(value)
    except (ValueError, TypeError):
        return str(value)


# ---------------------------------------------------------------------------
@dataclass
class Explanation:
    probability: float
    base_probability: float
    contributions: pd.DataFrame      # feature, label, value, group, contribution
    method: str
    n_permutations: int

    def top(self, k: int = 5, sign: str = "up") -> pd.DataFrame:
        c = self.contributions
        c = c[c["contribution"] > 0] if sign == "up" else c[c["contribution"] < 0]
        c = c.sort_values("contribution", ascending=(sign != "up"))
        return c.head(k)

    def by_group(self) -> pd.DataFrame:
        return (self.contributions.groupby("group")["contribution"].sum()
                .sort_values(key=np.abs, ascending=False).reset_index())

    def additivity_gap(self) -> float:
        return float(self.probability - self.base_probability - self.contributions["contribution"].sum())

    def to_dict(self) -> dict:
        return {"probability": self.probability, "base_probability": self.base_probability,
                "method": self.method, "n_permutations": self.n_permutations,
                "contributions": self.contributions.to_dict(orient="records"),
                "by_group": self.by_group().to_dict(orient="records")}


def sampling_shapley(predict_fn, x: pd.Series, background: pd.DataFrame, features: list[str],
                     numeric: list[str], n_perm: int = 80, seed: int = 0):
    """Valeurs de Shapley d'une instance par échantillonnage de permutations.

    `predict_fn(DataFrame) -> proba`. Chaque permutation part d'une ligne de
    référence tirée dans `background` et substitue les features par celles de `x`
    une à une ; la variation de prédiction est attribuée à la feature substituée.
    La somme des contributions vaut exactement f(x) − moyenne des f(référence).
    """
    rng = np.random.default_rng(seed)
    F = len(features)
    perms = np.stack([rng.permutation(F) for _ in range(n_perm)])          # (K, F)
    bg = background[features].iloc[rng.integers(len(background), size=n_perm)]
    bg_vals = bg.to_numpy(dtype=object)                                    # (K, F)
    x_vals = x[features].to_numpy(dtype=object)                            # (F,)
    steps = np.arange(F + 1)[None, :, None]                                # (1, F+1, 1)
    rank = np.argsort(perms, axis=1)[:, None, :]                           # position de chaque feature
    take_x = rank < steps                                                  # (K, F+1, F)
    vals = np.where(take_x, x_vals[None, None, :], bg_vals[:, None, :])
    flat = pd.DataFrame(vals.reshape(-1, F), columns=features)
    for c in features:
        flat[c] = pd.to_numeric(flat[c], errors="coerce") if c in numeric else flat[c].astype(object)
    f = np.asarray(predict_fn(flat)).reshape(n_perm, F + 1)
    delta = np.diff(f, axis=1)                                             # (K, F)
    phi = np.zeros(F)
    for k in range(n_perm):
        np.add.at(phi, perms[k], delta[k])
    return phi / n_perm, float(f[:, 0].mean()), float(f[:, -1].mean())


class Explainer:
    def __init__(self, model: RiskModel, n_permutations: int = 80, seed: int = 0):
        if model.background is None or len(model.background) == 0:
            raise ValueError("Le modèle ne contient pas d'échantillon de référence (background).")
        self.model = model
        self.n_permutations = n_permutations
        self.seed = seed

    def explain(self, row: pd.DataFrame | pd.Series, n_permutations: int | None = None) -> Explanation:
        m = self.model
        x = row.iloc[0] if isinstance(row, pd.DataFrame) else row
        k = n_permutations or self.n_permutations
        phi, base, fx = sampling_shapley(m.predict_proba, x, m.background, m.features,
                                         m.numeric, n_perm=k, seed=self.seed)
        rows = []
        for feat, c in zip(m.features, phi):
            rows.append({"feature": feat, "label": feature_label(feat),
                         "value": format_value(feat, x[feat]), "raw_value": x[feat],
                         "group": feature_group(feat), "contribution": float(c)})
        contrib = pd.DataFrame(rows)
        return Explanation(probability=float(m.predict_proba(x.to_frame().T)[0]),
                           base_probability=base, contributions=contrib,
                           method="shapley_permutation_sampling", n_permutations=k)

    def global_importance(self, X: pd.DataFrame, n_samples: int = 120, n_permutations: int = 40) -> pd.DataFrame:
        """Importance globale = moyenne des |contributions| sur un échantillon de vols."""
        sample = X.sample(min(n_samples, len(X)), random_state=self.seed)
        acc = np.zeros(len(self.model.features))
        for i in range(len(sample)):
            exp = self.explain(sample.iloc[[i]], n_permutations=n_permutations)
            acc += np.abs(exp.contributions["contribution"].to_numpy())
        out = pd.DataFrame({"feature": self.model.features, "label": [feature_label(f) for f in self.model.features],
                            "group": [feature_group(f) for f in self.model.features],
                            "mean_abs_contribution": acc / len(sample)})
        return out.sort_values("mean_abs_contribution", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
def run_explain(paths: Paths = DEFAULT_PATHS, n_samples: int = 120) -> dict:
    """Importance globale + graphiques (+ SHAP summary si la librairie est présente)."""
    from .io_utils import load_table
    from .modeling import load_model, temporal_split

    model = load_model(paths)
    df = load_table(paths.processed / "features_dataset")
    d = df[df["is_modeling_row"]]
    *_, te = temporal_split(d, model.meta["train_end"], model.meta["val_end"])
    X = d[te][model.features]
    exp = Explainer(model)
    imp = exp.global_importance(X, n_samples=n_samples)
    imp.to_csv(paths.reports / "shap_global_importance.csv", index=False)

    grp = imp.groupby("group")["mean_abs_contribution"].sum().sort_values()
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    top = imp.head(15).iloc[::-1]
    axes[0].barh(top["label"], top["mean_abs_contribution"] * 100, color="#1f4e79")
    axes[0].set_title("Variables : contribution moyenne absolue (points de %)", loc="left", fontsize=10)
    axes[1].barh(grp.index, grp.values * 100, color="#c55a11")
    axes[1].set_title("Familles de variables", loc="left", fontsize=10)
    for a in axes:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    paths.figures.mkdir(parents=True, exist_ok=True)
    fig.savefig(paths.figures / "explain_global.png", dpi=140)
    plt.close(fig)

    shap_fig = _optional_shap_summary(model, X, paths)
    return {"top_features": imp.head(10)["feature"].tolist(), "shap_library_plot": shap_fig}


def _optional_shap_summary(model: RiskModel, X: pd.DataFrame, paths: Paths):
    try:
        import shap
    except Exception:  # paquet absent OU cassé (ex. mlflow/pyspark sous Windows)
        return None
    try:
        pre, clf = model.pipeline.named_steps["pre"], model.pipeline.named_steps["clf"]
        sample = X.sample(min(1500, len(X)), random_state=0)
        Xt = pre.transform(sample)
        names = list(pre.get_feature_names_out())
        name = type(clf).__name__
        if name in ("RandomForestClassifier", "XGBClassifier", "LGBMClassifier"):
            sv = shap.TreeExplainer(clf).shap_values(Xt)
        elif name == "LogisticRegression":
            sv = shap.LinearExplainer(clf, Xt).shap_values(Xt)
        else:
            return None
        if isinstance(sv, list):
            sv = sv[1]
        elif getattr(sv, "ndim", 2) == 3:
            sv = sv[:, :, 1]
        plt.figure()
        shap.summary_plot(sv, Xt, feature_names=names, show=False)
        out = paths.figures / "shap_summary.png"
        plt.tight_layout(); plt.savefig(out, dpi=140); plt.close()
        return "figures/shap_summary.png"
    except Exception as e:  # SHAP est un bonus : ne casse jamais le pipeline
        warnings.warn(f"Graphique SHAP ignoré : {e}")
        return None
