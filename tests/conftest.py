import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from aerosentinel.agents import ProjectContext  # noqa: E402
from aerosentinel.config import Paths  # noqa: E402
from aerosentinel.features import run_features  # noqa: E402
from aerosentinel.integrate import integrate  # noqa: E402
from aerosentinel.modeling import run_train  # noqa: E402
from aerosentinel.explain import run_explain  # noqa: E402
from aerosentinel.synthetic import generate_synthetic_dataset  # noqa: E402


@pytest.fixture(scope="session")
def project(tmp_path_factory):
    """Mini-projet complet sur données SYNTHÉTIQUES (jamais des résultats réels)."""
    root = tmp_path_factory.mktemp("aero")
    paths = Paths(root)
    generate_synthetic_dataset(paths, n_tails=25, seed=11)
    integrate(paths)
    run_features(paths)
    run_train(paths, only=["logreg", "hist_gb"], make_plots=False)
    run_explain(paths, n_samples=10)
    return paths


@pytest.fixture(scope="session")
def ctx(project):
    return ProjectContext(project)
