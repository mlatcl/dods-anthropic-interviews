"""Coercion helpers for store values that arrive as lists, arrays, or nested lists."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any, Iterable, List, Optional, Sequence

import numpy as np

from _compute._candidate import is_missing_scalar


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def as_list(value: Any) -> Optional[List[str]]:
    if is_missing_scalar(value):
        return None
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else None
    if isinstance(value, (list, tuple, np.ndarray)):
        out = [str(v).strip() for v in value if not is_missing_scalar(v) and str(v).strip()]
        return out or None
    return [str(value)]


def unwrap_singleton_column(value: Any) -> Any:
    """``store_args`` on a one-row sidecar returns a one-element list."""
    if isinstance(value, (list, tuple)) and len(value) == 1:
        inner = value[0]
        if isinstance(inner, (list, tuple, np.ndarray)) or (
            hasattr(inner, "shape") and getattr(inner, "ndim", 0) >= 1
        ):
            return inner
    return value


def as_matrix(value: Any) -> np.ndarray:
    value = unwrap_singleton_column(value)
    if isinstance(value, np.ndarray) and value.ndim == 2:
        return value.astype(float)
    if isinstance(value, np.ndarray) and value.ndim == 1 and value.dtype == object:
        return np.vstack([np.asarray(v, dtype=float) for v in value])
    rows = list(value) if not isinstance(value, np.ndarray) else list(value)
    if not rows:
        return np.zeros((0, 0), dtype=float)
    first = rows[0]
    if isinstance(first, (list, tuple, np.ndarray)):
        return np.vstack([np.asarray(v, dtype=float) for v in rows])
    return np.asarray(rows, dtype=float)


def as_vector_list(value: Any) -> List[np.ndarray]:
    value = unwrap_singleton_column(value)
    if isinstance(value, np.ndarray) and value.ndim == 2:
        return [value[i] for i in range(value.shape[0])]
    return [np.asarray(v, dtype=float) for v in value]


def as_plain_list(value: Any) -> List[Any]:
    value = unwrap_singleton_column(value)
    if value is None or is_missing_scalar(value):
        return []
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


def as_int_list(value: Any) -> List[int]:
    return [int(v) for v in as_plain_list(value)]


def labels_from_codebook(raw: Any) -> dict[int, str]:
    labels = as_plain_list(raw)
    out: dict[int, str] = {}
    for i, item in enumerate(labels):
        if isinstance(item, dict):
            out[i] = str(item.get("label") or item.get("name") or i)
        else:
            out[i] = str(item)
    return out


def flag(value: Any) -> bool:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return False
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes", "y")
    return bool(value)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
