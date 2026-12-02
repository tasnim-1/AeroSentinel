"""Lecture / écriture de tables : Parquet si disponible, sinon CSV.gz + métadonnées."""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import pandas as pd


def parquet_available() -> bool:
    for mod in ("pyarrow", "fastparquet"):
        try:
            __import__(mod)
            return True
        except Exception:
            continue
    return False


def _paths(base: Path) -> tuple[Path, Path, Path]:
    base = Path(base)
    return (Path(str(base) + ".parquet"), Path(str(base) + ".csv.gz"),
            Path(str(base) + ".meta.json"))


def table_exists(base: Path) -> bool:
    pq, cs, _ = _paths(base)
    return pq.exists() or cs.exists()


def save_table(df: pd.DataFrame, base: Path) -> Path:
    """Sauvegarde `df` sous `base` (sans extension). Retourne le fichier écrit."""
    pq, cs, meta = _paths(base)
    pq.parent.mkdir(parents=True, exist_ok=True)
    for p in (pq, cs, meta):
        p.unlink(missing_ok=True)
    if parquet_available():
        df.to_parquet(pq, index=False)
        return pq
    warnings.warn(
        "pyarrow/fastparquet absent : sauvegarde en CSV.gz à la place de Parquet "
        "(installe pyarrow pour obtenir le format Parquet).", stacklevel=2)
    dt = {}
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            tz = getattr(df[c].dt, "tz", None)
            dt[c] = None if tz is None else str(tz)
    df.to_csv(cs, index=False)
    meta.write_text(json.dumps({"datetime_cols": dt}))
    return cs


def load_table(base: Path, columns: list[str] | None = None) -> pd.DataFrame:
    pq, cs, meta = _paths(base)
    if pq.exists():
        return pd.read_parquet(pq, columns=columns)
    if cs.exists():
        info = json.loads(meta.read_text()) if meta.exists() else {}
        dt_cols = info.get("datetime_cols", {})
        df = pd.read_csv(cs, low_memory=False)
        for c, tz in dt_cols.items():
            if c in df.columns:
                if tz is None:
                    df[c] = pd.to_datetime(df[c]).astype("datetime64[ns]")
                else:
                    df[c] = pd.to_datetime(df[c], utc=True).astype("datetime64[ns, UTC]")
        if columns is not None:
            df = df[[c for c in columns if c in df.columns]]
        return df
    raise FileNotFoundError(f"Table introuvable : {base} (.parquet / .csv.gz)")


def md_table(df: pd.DataFrame, floatfmt: str = "{:,.2f}", max_rows: int = 60) -> str:
    """Tableau Markdown sans dépendance à `tabulate`."""
    if df is None or len(df) == 0:
        return "_(vide)_"
    d = df.head(max_rows).copy()
    cols = [str(c) for c in d.columns]

    def fmt(v):
        if isinstance(v, float):
            if pd.isna(v):
                return ""
            if abs(v) < 1 and v != 0:
                return f"{v:.3f}"
            if v == int(v):
                return f"{int(v):,}"
            return floatfmt.format(v)
        return "" if v is None else str(v)

    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for row in d.itertuples(index=False):
        lines.append("| " + " | ".join(fmt(v) for v in row) + " |")
    if len(df) > max_rows:
        lines.append(f"\n_… {len(df) - max_rows} lignes supplémentaires non affichées._")
    return "\n".join(lines)
