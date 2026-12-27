"""Place interview phrases on frozen paper clusters and lenses. No re-clustering."""

from __future__ import annotations

import gc
from pathlib import Path
from typing import Any, Dict, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import yaml

from _compute._candidate import Spec, candidate, clean_str
from _compute.access import STUDY_ROOT
from _compute.arrays import (
    as_int_list,
    as_matrix,
    as_plain_list,
    sha256_file,
    unwrap_singleton_column,
)

_RAW_CACHE: Dict[tuple, np.ndarray] = {}
_PAPER_CACHE: Dict[str, Dict[str, Any]] = {}
_GC_FROZEN = False


def freeze_loaded_graph() -> None:
    """Keep generational GC off the loaded 3072-d phrase embeddings.

    Opening ``03_place`` materialises 118378 embeddings. Reviewer ``get_value``
    then copies each one into a Python list of floats. Cycle GC walks that
    graph on a 16 GB machine until the place loop falls into swap. Freeze
    once after the tables are loaded so later collections skip the stable
    objects. New allocations still collect.
    """
    global _GC_FROZEN
    if _GC_FROZEN:
        return
    gc.collect()
    gc.freeze()
    _GC_FROZEN = True


def _paper_dir(paper_directory: str = "_data/paper") -> Path:
    return STUDY_ROOT / clean_str(paper_directory, "_data/paper")


def load_paper_place_tables(paper_directory: str = "_data/paper") -> Dict[str, Any]:
    """Load frozen paper arrays from the snapshotted sidecar files.

    Passing 41k embeddings through ``store_args`` JSON-encodes every row
    and exhausts memory. The place stage still declares the paper
    sidecars; this loader reads those same files once per process.
    """
    dest = _paper_dir(paper_directory)
    key = str(dest)
    cached = _PAPER_CACHE.get(key)
    if cached is not None:
        return cached
    phrases = pd.read_parquet(dest / "phrases.parquet")
    codebook = pd.read_parquet(dest / "codebook.parquet").iloc[0]
    lenses = yaml.safe_load((dest / "lenses.yml").read_text(encoding="utf-8"))
    if isinstance(lenses, list):
        lenses = lenses[0] if lenses else {}
    tables = {
        "embeddings": phrases["embedding"].tolist(),
        "kinds": [str(v) for v in phrases["kind"].tolist()],
        "cluster_ids": as_int_list(codebook["cluster_ids"]),
        "codebook_kinds": [str(v) for v in as_plain_list(codebook["kinds"])],
        "concern_centroids": codebook["concern_centroids"],
        "benefit_centroids": codebook["benefit_centroids"],
        "concern_soft_weights": lenses.get("concern_soft_weights"),
        "benefit_soft_weights": lenses.get("benefit_soft_weights"),
    }
    _PAPER_CACHE[key] = tables
    return tables


def _or_loaded(value: Any, loaded: Any) -> Any:
    if value is None:
        return loaded
    if isinstance(value, (list, tuple, np.ndarray)) and len(value) == 0:
        return loaded
    return value


def l2(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        n = np.linalg.norm(x)
        return x / n if n else x
    norms = np.linalg.norm(x, axis=1, keepdims=True)
    norms = np.maximum(norms, 1e-12)
    return x / norms


def assign_one(
    embedding: Any,
    centroids: np.ndarray,
    centroids_raw: Optional[np.ndarray] = None,
    rule: str = "kmeans",
) -> Tuple[int, float, float, float]:
    """Assign one embedding. Similarity fields stay cosine, as in the notebook."""
    vec = l2(np.asarray(embedding, dtype=float))
    centres = l2(centroids)
    sims = centres @ vec
    order = np.argsort(sims)
    cosine_best = int(order[-1])
    second = float(sims[order[-2]]) if len(order) > 1 else float("nan")
    chosen = clean_str(rule, "kmeans")
    if chosen == "auto":
        chosen = "kmeans" if centroids_raw is not None else "cosine"
    if chosen == "kmeans":
        if centroids_raw is None or np.asarray(centroids_raw).size == 0:
            raise ValueError("place_rule='kmeans' needs raw member means rebuilt from paper phrases")
        raw = np.asarray(centroids_raw, dtype=np.float64)
        score = raw @ vec - 0.5 * np.sum(raw ** 2, axis=1)
        cluster_id = int(np.argmax(score))
    else:
        cluster_id = cosine_best
    return cluster_id, float(sims[cluster_id]), float(sims[cosine_best]), second


def rebuild_raw_centroids(
    embeddings: Sequence[Any],
    kinds: Sequence[Any],
    cluster_ids: Sequence[Any],
    kind: str,
    n_clusters: int,
) -> np.ndarray:
    """Member means of snapshotted paper phrases, k-means' own centres."""
    ids_src = unwrap_singleton_column(cluster_ids) or cluster_ids
    n_emb = 0 if embeddings is None else len(embeddings)
    n_ids = 0 if ids_src is None else len(ids_src)
    first_id = int(ids_src[0]) if n_ids else -1
    last_id = int(ids_src[n_ids - 1]) if n_ids else -1
    key = (kind, int(n_emb), int(n_clusters), first_id, last_id)
    cached = _RAW_CACHE.get(key)
    if cached is not None:
        return cached
    embs = as_plain_list(embeddings)
    kind_list = [str(v) for v in as_plain_list(kinds)]
    ids = as_int_list(ids_src)
    n = min(len(embs), len(kind_list), len(ids))
    if n == 0:
        return np.zeros((0, 0), dtype=float)
    dim = int(np.asarray(embs[0], dtype=float).shape[0])
    raw = np.zeros((int(n_clusters), dim), dtype=np.float64)
    counts = np.zeros(int(n_clusters), dtype=int)
    for i in range(n):
        if kind_list[i] != kind:
            continue
        cid = int(ids[i])
        if cid < 0 or cid >= n_clusters:
            continue
        raw[cid] += np.asarray(embs[i], dtype=np.float64)
        counts[cid] += 1
    for cid in range(int(n_clusters)):
        if counts[cid]:
            raw[cid] /= counts[cid]
    _RAW_CACHE[key] = raw
    return raw


def _centroids_for_kind(kind: str, concern_centroids: Any, benefit_centroids: Any) -> np.ndarray:
    raw = concern_centroids if clean_str(kind, "concern") == "concern" else benefit_centroids
    return as_matrix(raw)


def _weights_for_kind(kind: str, concern_weights: Any, benefit_weights: Any) -> np.ndarray:
    raw = concern_weights if clean_str(kind, "concern") == "concern" else benefit_weights
    return as_matrix(raw)


@candidate(
    "assert_paper_snapshot",
    Spec(
        inputs={
            "paper_directory": "str",
            "paper_hashes": "any",
        },
        outputs="bool",
        effect="read-io",
        arg_modes=("args", "row_args"),
    ),
    note="Refuse placement when snapshotted paper files no longer match recorded hashes.",
)
def assert_paper_snapshot(
    paper_directory: str = "_data/paper",
    paper_hashes: Any = None,
) -> bool:
    hashes = paper_hashes
    if isinstance(hashes, (list, tuple)) and len(hashes) == 1 and isinstance(hashes[0], dict):
        hashes = hashes[0]
    if not isinstance(hashes, dict) or not hashes:
        raise ValueError("paper snapshot hashes are missing; run 00_themes")
    dest = STUDY_ROOT / clean_str(paper_directory, "_data/paper")
    for name, expected in hashes.items():
        if name == "study_emd.py":
            path = STUDY_ROOT / "_compute" / "emd.py"
        else:
            path = dest / str(name)
        if not path.is_file():
            raise FileNotFoundError(f"snapshot file missing: {path}")
        got = sha256_file(path)
        if got != expected:
            raise ValueError(f"snapshot hash mismatch for {name}")
    freeze_loaded_graph()
    return True


@candidate(
    "place_interview_phrase",
    Spec(
        inputs={
            "embedding": "any",
            "kind": "str",
            "concern_centroids": "any",
            "benefit_centroids": "any",
            "concern_soft_weights": "any",
            "benefit_soft_weights": "any",
            "place_rule": "str",
            "paper_embeddings": "sequence",
            "paper_kinds": "sequence",
            "paper_cluster_ids": "sequence",
            "paper_directory": "str",
        },
        outputs={
            "cluster_id": "int",
            "similarity": "float",
            "best_similarity": "float",
            "second_similarity": "float",
            "lens_id": "int",
            "place_rule_used": "str",
        },
        effect="read-io",
        arg_modes=("args", "row_args"),
    ),
    note="Assign one phrase with k-means' own rule on rebuilt paper member means.",
)
def place_interview_phrase(
    embedding: Any,
    kind: str = "concern",
    concern_centroids: Any = None,
    benefit_centroids: Any = None,
    concern_soft_weights: Any = None,
    benefit_soft_weights: Any = None,
    place_rule: str = "kmeans",
    paper_embeddings: Sequence[Any] = (),
    paper_kinds: Sequence[Any] = (),
    paper_cluster_ids: Sequence[Any] = (),
    paper_directory: str = "_data/paper",
) -> Dict[str, Any]:
    freeze_loaded_graph()
    tables = load_paper_place_tables(paper_directory)
    concern_centroids = _or_loaded(concern_centroids, tables["concern_centroids"])
    benefit_centroids = _or_loaded(benefit_centroids, tables["benefit_centroids"])
    concern_soft_weights = _or_loaded(concern_soft_weights, tables["concern_soft_weights"])
    benefit_soft_weights = _or_loaded(benefit_soft_weights, tables["benefit_soft_weights"])
    paper_embeddings = _or_loaded(paper_embeddings, tables["embeddings"])
    paper_kinds = _or_loaded(paper_kinds, tables["kinds"])
    paper_cluster_ids = _or_loaded(paper_cluster_ids, tables["cluster_ids"])
    kind_name = clean_str(kind, "concern")
    centroids = _centroids_for_kind(kind_name, concern_centroids, benefit_centroids)
    rule = clean_str(place_rule, "kmeans")
    raw = None
    if rule in {"kmeans", "auto"}:
        raw = rebuild_raw_centroids(
            paper_embeddings,
            paper_kinds,
            paper_cluster_ids,
            kind_name,
            int(centroids.shape[0]),
        )
    cluster_id, similarity, best, second = assign_one(embedding, centroids, raw, rule)
    weights = _weights_for_kind(kind_name, concern_soft_weights, benefit_soft_weights)
    lens_id = int(np.argmax(weights[cluster_id])) if weights.size else -1
    return {
        "cluster_id": cluster_id,
        "similarity": similarity,
        "best_similarity": best,
        "second_similarity": second,
        "lens_id": lens_id,
        "place_rule_used": rule,
    }


def place_back_arrays(
    embeddings: Sequence[Any],
    kinds: Sequence[Any],
    stored_ids: Sequence[Any],
    stored_kinds: Sequence[Any],
    concern_centroids: Any,
    benefit_centroids: Any,
    place_rule: str = "kmeans",
) -> Dict[str, Any]:
    concern_c = as_matrix(concern_centroids)
    benefit_c = as_matrix(benefit_centroids)
    n = min(len(embeddings), len(kinds), len(stored_ids), len(stored_kinds))
    raw_by_kind = {
        "concern": rebuild_raw_centroids(embeddings, kinds, stored_ids, "concern", int(concern_c.shape[0])),
        "benefit": rebuild_raw_centroids(embeddings, kinds, stored_ids, "benefit", int(benefit_c.shape[0])),
    }
    agree = 0
    counted = 0
    for i in range(n):
        kind = str(kinds[i])
        if str(stored_kinds[i]) != kind:
            continue
        centroids = concern_c if kind == "concern" else benefit_c
        placed, _, _, _ = assign_one(
            embeddings[i], centroids, raw_by_kind.get(kind), place_rule
        )
        counted += 1
        if placed == int(stored_ids[i]):
            agree += 1
    rate = float(agree / counted) if counted else 0.0
    return {
        "place_back_n": counted,
        "place_back_agreement": rate,
        "place_back_ok": bool(counted and agree == counted),
    }


@candidate(
    "place_back_report_phrases",
    Spec(
        inputs={
            "paper_embeddings": "sequence",
            "paper_kinds": "sequence",
            "paper_cluster_ids": "sequence",
            "paper_codebook_kinds": "sequence",
            "concern_centroids": "any",
            "benefit_centroids": "any",
            "far_quantile": "float",
            "paper_directory": "str",
        },
        outputs={
            "place_back_n": "int",
            "place_back_agreement": "float",
            "place_back_ok": "bool",
            "far_threshold": "float",
        },
        effect="read-io",
        arg_modes=("args", "row_args", "column_args"),
    ),
    note="Assess readout: report phrases should recover their stored cluster ids.",
)
def place_back_report_phrases(
    paper_embeddings: Sequence[Any] = (),
    paper_kinds: Sequence[Any] = (),
    paper_cluster_ids: Sequence[Any] = (),
    paper_codebook_kinds: Sequence[Any] = (),
    concern_centroids: Any = None,
    benefit_centroids: Any = None,
    far_quantile: float = 0.05,
    paper_directory: str = "_data/paper",
) -> Dict[str, Any]:
    freeze_loaded_graph()
    tables = load_paper_place_tables(paper_directory)
    paper_embeddings = _or_loaded(paper_embeddings, tables["embeddings"])
    paper_kinds = _or_loaded(paper_kinds, tables["kinds"])
    paper_cluster_ids = _or_loaded(paper_cluster_ids, tables["cluster_ids"])
    paper_codebook_kinds = _or_loaded(paper_codebook_kinds, tables["codebook_kinds"])
    concern_centroids = _or_loaded(concern_centroids, tables["concern_centroids"])
    benefit_centroids = _or_loaded(benefit_centroids, tables["benefit_centroids"])
    embeddings = as_plain_list(paper_embeddings)
    kinds = as_plain_list(paper_kinds)
    stored_ids = as_plain_list(unwrap_singleton_column(paper_cluster_ids) or paper_cluster_ids)
    stored_kinds = as_plain_list(unwrap_singleton_column(paper_codebook_kinds) or paper_codebook_kinds)
    result = place_back_arrays(
        embeddings, kinds, stored_ids, stored_kinds, concern_centroids, benefit_centroids,
        place_rule="kmeans",
    )
    concern_c = as_matrix(concern_centroids)
    benefit_c = as_matrix(benefit_centroids)
    bests: list[float] = []
    n = min(len(embeddings), len(kinds))
    for i in range(n):
        kind = str(kinds[i])
        centroids = concern_c if kind == "concern" else benefit_c
        if centroids.size == 0:
            continue
        _, _, best, _ = assign_one(embeddings[i], centroids, rule="cosine")
        bests.append(best)
    q = float(far_quantile or 0.05)
    result["far_threshold"] = float(np.quantile(bests, q)) if bests else 0.0
    return result
