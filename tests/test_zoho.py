"""Tests de la couche Zoho Analytics (sans réseau, sur mini-projet synthétique)."""
from __future__ import annotations

import json

import pandas as pd
import pytest

from aerosentinel.zoho import (ENV_KEYS, TABLE_NAMES, ZohoConfig, build_exports,
                               import_csv)


def test_build_exports_creates_curated_tables(project, tmp_path):
    out = tmp_path / "zoho"
    manifest = build_exports(project, out, top_k=3)

    assert {m["key"] for m in manifest} == set(TABLE_NAMES)
    saved = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert saved["top_k"] == 3
    assert len(saved["tables"]) == len(TABLE_NAMES)

    for m in manifest:
        path = out / m["file"]
        assert path.exists() and path.stat().st_size > 0
        assert m["rows"] >= 0 and m["columns"] > 0
        assert len(m["sha256"]) == 64

    short = pd.read_csv(out / "risk_shortlist.csv")
    assert "observed_delayed_backtest_only" in short.columns
    assert not short.empty
    assert short.groupby(["date", "origin"])["rank"].max().le(3).all()


def test_zoho_config_requires_env(monkeypatch):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(ValueError, match="ZOHO_CLIENT_ID"):
        ZohoConfig.from_env()


def test_import_csv_builds_expected_request(tmp_path):
    csv_path = tmp_path / "table.csv"
    csv_path.write_text("a,b\n1,2\n", encoding="utf-8")
    cfg = ZohoConfig("id", "secret", "refresh", "org", "ws")

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"status": "success", "data": {"importSummary": {"successRowCount": 1}}}

    class FakeSession:
        def __init__(self):
            self.calls = []

        def post(self, url, **kwargs):
            self.calls.append((url, kwargs))
            return FakeResponse()

    session = FakeSession()
    result = import_csv(cfg, "token", "AS_Test", csv_path, session=session)

    assert result["status"] == "success"
    assert len(session.calls) == 1
    url, kwargs = session.calls[0]
    assert url == "https://analyticsapi.zoho.com/restapi/v2/workspaces/ws/data"
    config = json.loads(kwargs["params"]["CONFIG"])
    assert config["tableName"] == "AS_Test"
    assert config["fileType"] == "csv"
    assert config["importType"] == "TRUNCATEADD"
    assert kwargs["headers"] == {
        "ZANALYTICS-ORGID": "org",
        "Authorization": "Zoho-oauthtoken token",
    }
