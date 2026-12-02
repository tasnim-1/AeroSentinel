"""Contexte partagé : données, modèle et explicateur chargés à la demande."""
from __future__ import annotations

import pandas as pd

from ..config import DEFAULT_PATHS, Paths
from ..io_utils import load_table, table_exists


class ProjectContext:
    """Donne aux agents un accès (lecture seule) aux tables et au modèle.

    Les DataFrames peuvent être injectés directement (tests, notebooks).
    """

    def __init__(self, paths: Paths = DEFAULT_PATHS, flights: pd.DataFrame | None = None,
                 features: pd.DataFrame | None = None, model=None):
        self.paths = paths
        self._flights = flights
        self._features = features
        self._model = model
        self._explainer = None

    @property
    def flights(self) -> pd.DataFrame:
        if self._flights is None:
            self._flights = load_table(self.paths.processed / "flights_integrated")
        return self._flights

    @property
    def features(self) -> pd.DataFrame:
        if self._features is None:
            self._features = load_table(self.paths.processed / "features_dataset")
        return self._features

    @property
    def has_model(self) -> bool:
        return self._model is not None or (self.paths.models / "aerosentinel_model.joblib").exists()

    @property
    def model(self):
        if self._model is None:
            from ..modeling import load_model
            self._model = load_model(self.paths)
        return self._model

    @property
    def explainer(self):
        if self._explainer is None:
            from ..explain import Explainer
            self._explainer = Explainer(self.model)
        return self._explainer

    def global_importance(self) -> pd.DataFrame | None:
        f = self.paths.reports / "shap_global_importance.csv"
        if f.exists():
            return pd.read_csv(f)
        return None

    def permutation_importance(self) -> pd.DataFrame | None:
        f = self.paths.reports / "feature_importance_permutation.csv"
        return pd.read_csv(f) if f.exists() else None

    @property
    def is_synthetic(self) -> bool:
        return self.paths.is_synthetic

    def table_available(self, name: str) -> bool:
        return table_exists(self.paths.processed / name)
