"""Embed staleness check, copied from the paper study without importing analysis."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping

import numpy as np
import pandas as pd

from _compute._candidate import Spec, candidate


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    try:
        res = pd.isna(value)
        if isinstance(res, (bool, np.bool_)):
            return bool(res)
    except Exception:
        pass
    return False


def phrase_text(item: Any) -> str:
    if _is_missing(item):
        return ""
    if isinstance(item, Mapping):
        raw = item.get("phrase")
        if _is_missing(raw) or not str(raw).strip():
            raw = item.get("text")
        return "" if _is_missing(raw) else str(raw).strip()
    if isinstance(item, str):
        return item.strip()
    return ""


def has_valid_embedding(item: Any) -> bool:
    if not isinstance(item, Mapping):
        return False
    vec = item.get("embedding")
    if vec is None or isinstance(vec, (str, bytes, Mapping)):
        return False
    try:
        arr = np.asarray(vec, dtype=float)
    except (TypeError, ValueError):
        return False
    return arr.ndim == 1 and arr.size > 0 and bool(np.all(np.isfinite(arr)))


def as_phrase_list(value: Any) -> List[Dict[str, Any]]:
    if _is_missing(value) or isinstance(value, (str, bytes, Mapping)):
        return []
    if isinstance(value, np.ndarray):
        items = value.tolist()
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        return []
    out: List[Dict[str, Any]] = []
    for item in items:
        if _is_missing(item):
            continue
        if isinstance(item, Mapping):
            out.append(dict(item))
        elif isinstance(item, str) and item.strip():
            out.append({"phrase": item.strip()})
    return out


def embed_unit_out_of_date(extraction_phrases: Any, embedded_phrases: Any) -> bool:
    ext = as_phrase_list(extraction_phrases)
    emb = as_phrase_list(embedded_phrases)
    ext_texts = [phrase_text(p) for p in ext if phrase_text(p)]
    emb_texts = [phrase_text(p) for p in emb if phrase_text(p)]
    if ext_texts != emb_texts:
        return True
    if ext_texts and not all(has_valid_embedding(p) for p in emb if phrase_text(p)):
        return True
    return False


@candidate(
    "check_embed_out_of_date",
    Spec(
        inputs={
            "extraction_phrases": "any",
            "embedded_phrases": "any",
        },
        outputs="bool",
        effect="pure",
        arg_modes=("args", "row_args"),
    ),
    note="Flag units whose live extraction_phrases and cached embedded_phrases differ.",
)
def check_embed_out_of_date(
    extraction_phrases: Any = None,
    embedded_phrases: Any = None,
) -> bool:
    return embed_unit_out_of_date(extraction_phrases, embedded_phrases)
