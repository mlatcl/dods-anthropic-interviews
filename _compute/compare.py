"""Cluster/lens shares and interview pseudo-document distances on frozen paper themes."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

from _compute._candidate import Spec, candidate, clean_str
from _compute.arrays import (
    as_int_list,
    as_matrix,
    as_plain_list,
    labels_from_codebook,
    unwrap_singleton_column,
)
from _compute import emd as emd_mod


def shares(cluster_ids: Sequence[int], n_clusters: int) -> np.ndarray:
    counts = np.bincount(np.asarray(cluster_ids, dtype=int), minlength=n_clusters).astype(float)
    return counts / counts.sum() if counts.sum() else counts


def _cross_cutting_flags(raw: Any) -> List[Any]:
    value = unwrap_singleton_column(raw)
    if isinstance(value, dict):
        value = value.get("cross_cutting", value)
    if isinstance(value, list) and len(value) == 1 and isinstance(value[0], dict):
        value = value[0].get("cross_cutting", value[0])
    return as_plain_list(value)


@candidate(
    "compare_cluster_lens_shares",
    Spec(
        inputs={
            "interview_cluster_ids": "sequence",
            "interview_kinds": "sequence",
            "paper_cluster_ids": "sequence",
            "paper_kinds": "sequence",
            "paper_technologies": "sequence",
            "concern_labels": "any",
            "benefit_labels": "any",
            "concern_soft_weights": "any",
            "benefit_soft_weights": "any",
            "concern_lens_names": "any",
            "benefit_lens_names": "any",
            "concern_cross_cutting": "any",
            "ai_label": "str",
            "primary_k": "int",
        },
        outputs={
            "concern_cluster_table": "any",
            "benefit_cluster_table": "any",
            "concern_lens_table": "any",
            "benefit_lens_table": "any",
            "crosscut_table": "any",
        },
        effect="pure",
        arg_modes=("args", "row_args", "column_args"),
    ),
    note="Interview cluster and lens shares against AI and non-AI reports.",
)
def compare_cluster_lens_shares(
    interview_cluster_ids: Sequence[Any],
    interview_kinds: Sequence[Any],
    paper_cluster_ids: Sequence[Any],
    paper_kinds: Sequence[Any],
    paper_technologies: Sequence[Any],
    concern_labels: Any = None,
    benefit_labels: Any = None,
    concern_soft_weights: Any = None,
    benefit_soft_weights: Any = None,
    concern_lens_names: Any = None,
    benefit_lens_names: Any = None,
    concern_cross_cutting: Any = None,
    ai_label: str = "AI",
    primary_k: int = 75,
) -> Dict[str, Any]:
    k = int(primary_k or 75)
    iv = pd.DataFrame({
        "cluster_id": as_int_list(interview_cluster_ids),
        "kind": [str(v) for v in interview_kinds],
    })
    paper = pd.DataFrame({
        "cluster_id": as_int_list(unwrap_singleton_column(paper_cluster_ids) or paper_cluster_ids),
        "kind": [str(v) for v in as_plain_list(unwrap_singleton_column(paper_kinds) or paper_kinds)],
        "technology": [str(v) for v in as_plain_list(unwrap_singleton_column(paper_technologies) or paper_technologies)],
    })
    n = min(len(paper["cluster_id"]), len(paper["kind"]), len(paper["technology"]))
    paper = paper.iloc[:n]

    def one_kind(kind: str, labels_raw: Any, weights_raw: Any, names_raw: Any) -> tuple[list, list]:
        labels = labels_from_codebook(labels_raw)
        iv_ids = iv.loc[iv["kind"] == kind, "cluster_id"].tolist()
        rp = paper.loc[paper["kind"] == kind]
        is_ai = rp["technology"] == clean_str(ai_label, "AI")
        non_ai = rp.loc[~is_ai]
        per_tech = [
            shares(group["cluster_id"], k)
            for _, group in non_ai.groupby("technology")
        ]
        table = pd.DataFrame({
            "cluster_id": np.arange(k),
            "label": [labels.get(i, str(i)) for i in range(k)],
            "interviews": shares(iv_ids, k) if iv_ids else np.zeros(k),
            "ai_reports": shares(rp.loc[is_ai, "cluster_id"], k) if is_ai.any() else np.zeros(k),
            "nonai_pooled": shares(non_ai["cluster_id"], k) if len(non_ai) else np.zeros(k),
            "nonai_tech_weighted": np.mean(per_tech, axis=0) if per_tech else np.zeros(k),
        })
        weights = as_matrix(weights_raw)
        names = [str(v) for v in as_plain_list(unwrap_singleton_column(names_raw) or names_raw)]
        lens_rows = []
        if weights.size and names:
            cols = ["interviews", "ai_reports", "nonai_pooled", "nonai_tech_weighted"]
            scores = table.sort_values("cluster_id")[cols].to_numpy()
            lens = pd.DataFrame((scores.T @ weights).T, columns=cols)
            lens.insert(0, "lens", names[: weights.shape[1]])
            lens_rows = lens.to_dict(orient="records")
        return table.to_dict(orient="records"), lens_rows

    concern_table, concern_lenses = one_kind(
        "concern", concern_labels, concern_soft_weights, concern_lens_names
    )
    benefit_table, benefit_lenses = one_kind(
        "benefit", benefit_labels, benefit_soft_weights, benefit_lens_names
    )
    cross = _cross_cutting_flags(concern_cross_cutting)
    cross_table: List[Dict[str, Any]] = []
    if cross:
        mask = np.asarray(cross, dtype=bool)
        cc = set(np.flatnonzero(mask))
        iv_c = iv.loc[iv["kind"] == "concern", "cluster_id"]
        rp_c = paper.loc[paper["kind"] == "concern"]
        is_ai = rp_c["technology"] == clean_str(ai_label, "AI")
        cross_table = [
            {"corpus": "interviews", "share_in_cross_cutting": float(iv_c.isin(cc).mean()) if len(iv_c) else 0.0},
            {"corpus": "AI reports", "share_in_cross_cutting": float(rp_c.loc[is_ai, "cluster_id"].isin(cc).mean()) if is_ai.any() else 0.0},
            {"corpus": "non-AI reports", "share_in_cross_cutting": float(rp_c.loc[~is_ai, "cluster_id"].isin(cc).mean()) if (~is_ai).any() else 0.0},
        ]
    return {
        "concern_cluster_table": concern_table,
        "benefit_cluster_table": benefit_table,
        "concern_lens_table": concern_lenses,
        "benefit_lens_table": benefit_lenses,
        "crosscut_table": cross_table,
    }


def assign_pseudo_documents(
    interview_ids: Sequence[str],
    countries: Sequence[str],
    size: int = 50,
    seed: int = 42,
) -> pd.Series:
    ids = pd.Series([str(v) for v in interview_ids], name="interview_id")
    ctry = pd.Series([str(v) for v in countries], index=ids.index)
    rng = np.random.default_rng(seed)
    mapping: dict[str, str] = {}
    for country, idx in ctry.groupby(ctry).groups.items():
        members = ids.loc[idx].drop_duplicates().to_numpy()
        rng.shuffle(members)
        n_docs = max(1, len(members) // max(int(size), 1))
        for j, member in enumerate(members):
            mapping[str(member)] = f"interviews_{country}_{(j % n_docs) + 1:03d}"
    return pd.Series(mapping, name="pseudo_doc")


def project_mds(D_ref: np.ndarray, d_new: np.ndarray, n_components: int = 2) -> dict:
    mds = emd_mod.classical_mds(D_ref, n_components=n_components)
    X = np.asarray(mds["coords"], dtype=float)
    lam = np.asarray(mds["eigenvalues"], dtype=float)
    a = (D_ref ** 2).mean(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        Y = 0.5 * ((a[None, :] - d_new ** 2) @ X) / np.where(lam > 0, lam, np.nan)[None, :]
    return {"ref_coords": X, "new_coords": np.nan_to_num(Y), "explained": mds["variance_explained"]}


@candidate(
    "interview_document_distance",
    Spec(
        inputs={
            "interview_ids": "sequence",
            "interview_countries": "sequence",
            "interview_cluster_ids": "sequence",
            "interview_kinds": "sequence",
            "paper_doc_ids": "sequence",
            "paper_technologies": "sequence",
            "paper_cluster_ids": "sequence",
            "paper_kinds": "sequence",
            "concern_centroids": "any",
            "benefit_centroids": "any",
            "paper_concern_emd": "any",
            "pseudo_doc_size": "int",
            "min_phrases_per_doc": "int",
            "n_perm": "int",
            "distance_seed": "int",
            "ai_label": "str",
            "primary_k": "int",
        },
        outputs={
            "pseudo_docs": "any",
            "concern_points": "any",
            "benefit_points": "any",
            "distance_summary": "any",
            "emd_check": "any",
        },
        effect="pure-seeded",
        arg_modes=("args", "row_args", "column_args"),
    ),
    note="EMD/MDS of interview pseudo-documents against frozen report distances.",
)
def interview_document_distance(
    interview_ids: Sequence[Any],
    interview_countries: Sequence[Any],
    interview_cluster_ids: Sequence[Any],
    interview_kinds: Sequence[Any],
    paper_doc_ids: Sequence[Any],
    paper_technologies: Sequence[Any],
    paper_cluster_ids: Sequence[Any],
    paper_kinds: Sequence[Any],
    concern_centroids: Any = None,
    benefit_centroids: Any = None,
    paper_concern_emd: Any = None,
    pseudo_doc_size: int = 50,
    min_phrases_per_doc: int = 50,
    n_perm: int = 999,
    distance_seed: int = 42,
    ai_label: str = "AI",
    primary_k: int = 75,
) -> Dict[str, Any]:
    k = int(primary_k or 75)
    iv = pd.DataFrame({
        "interview_id": [str(v) for v in interview_ids],
        "country": [str(v) for v in interview_countries],
        "cluster_id": as_int_list(interview_cluster_ids),
        "kind": [str(v) for v in interview_kinds],
    })
    mapping = assign_pseudo_documents(
        iv["interview_id"], iv["country"], size=int(pseudo_doc_size or 50), seed=int(distance_seed or 42)
    )
    iv["pseudo_doc"] = iv["interview_id"].map(mapping)
    paper = pd.DataFrame({
        "doc_id": [str(v) for v in as_plain_list(unwrap_singleton_column(paper_doc_ids) or paper_doc_ids)],
        "technology": [str(v) for v in as_plain_list(unwrap_singleton_column(paper_technologies) or paper_technologies)],
        "cluster_id": as_int_list(unwrap_singleton_column(paper_cluster_ids) or paper_cluster_ids),
        "kind": [str(v) for v in as_plain_list(unwrap_singleton_column(paper_kinds) or paper_kinds)],
    })
    n = min(len(paper), len(paper["cluster_id"]))
    paper = paper.iloc[:n]

    def kind_points(kind: str, centroids_raw: Any) -> tuple[list, dict]:
        centroids = as_matrix(centroids_raw)
        rp = paper.loc[paper["kind"] == kind]
        docs = sorted(rp["doc_id"].unique())
        counts = np.zeros((len(docs), k))
        tech = rp.drop_duplicates("doc_id").set_index("doc_id")["technology"]
        index = {d: i for i, d in enumerate(docs)}
        for doc, cluster in zip(rp["doc_id"], rp["cluster_id"]):
            if 0 <= int(cluster) < k:
                counts[index[doc], int(cluster)] += 1
        active = counts.sum(axis=1) > 0
        counts = counts[active]
        docs = [d for d, keep in zip(docs, active) if keep]
        ip = iv.loc[iv["kind"] == kind]
        pdocs = sorted(ip["pseudo_doc"].dropna().unique())
        icounts = []
        kept = []
        for doc in pdocs:
            vec = np.bincount(ip.loc[ip["pseudo_doc"] == doc, "cluster_id"].astype(int), minlength=k).astype(float)
            if vec.sum() >= int(min_phrases_per_doc or 50):
                icounts.append(vec)
                kept.append(doc)
        if not kept:
            return [], {"n_report_docs": len(docs), "n_pseudo_docs": 0}
        stacked = np.vstack([counts, np.vstack(icounts)])
        cost = emd_mod.cosine_ground_cost(centroids)
        dist = emd_mod.emd_distance_matrix(stacked, cost, max_workers=1)
        n_r = len(docs)
        proj = project_mds(dist[:n_r, :n_r], dist[n_r:, :n_r])
        points = []
        for i, doc in enumerate(docs):
            points.append({
                "doc": doc,
                "group": "AI" if str(tech.get(doc, "")) == clean_str(ai_label, "AI") else "Non-AI",
                "mds_1": float(proj["ref_coords"][i, 0]),
                "mds_2": float(proj["ref_coords"][i, 1]) if proj["ref_coords"].shape[1] > 1 else 0.0,
                "n_phrases": int(counts[i].sum()),
            })
        for i, doc in enumerate(kept):
            points.append({
                "doc": doc,
                "group": "Interviews",
                "mds_1": float(proj["new_coords"][i, 0]),
                "mds_2": float(proj["new_coords"][i, 1]) if proj["new_coords"].shape[1] > 1 else 0.0,
                "n_phrases": int(icounts[i].sum()),
            })
        return points, {"n_report_docs": n_r, "n_pseudo_docs": len(kept)}

    concern_points, concern_meta = kind_points("concern", concern_centroids)
    benefit_points, benefit_meta = kind_points("benefit", benefit_centroids)
    check = {"available": False}
    saved = unwrap_singleton_column(paper_concern_emd)
    if saved is not None and concern_points:
        try:
            saved_m = as_matrix(saved)
            check = {"available": True, "saved_shape": list(saved_m.shape)}
        except Exception:
            check = {"available": False}
    return {
        "pseudo_docs": [{"interview_id": i, "pseudo_doc": mapping.get(i)} for i in mapping.index],
        "concern_points": concern_points,
        "benefit_points": benefit_points,
        "distance_summary": {"concern": concern_meta, "benefit": benefit_meta},
        "emd_check": check,
    }
