"""Candidate quotes and far-from-report phrase groups. Quote text stays local."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Sequence

import numpy as np
import pandas as pd

from _compute._candidate import Spec, candidate
from _compute.arrays import as_plain_list, flag, labels_from_codebook


def excerpt(text: str, max_words: int = 80) -> str:
    words = str(text).split()
    if len(words) <= max_words:
        return " ".join(words)
    cut = " ".join(words[:max_words])
    matches = list(re.finditer(r"[.!?](\s|$)", cut))
    if matches and matches[-1].end() > len(cut) * 0.5:
        return cut[: matches[-1].end()].strip() + " …"
    return cut + " …"


@candidate(
    "pick_interview_quotes",
    Spec(
        inputs={
            "phrase_ids": "sequence",
            "phrases": "sequence",
            "kinds": "sequence",
            "cluster_ids": "sequence",
            "similarities": "sequence",
            "best_similarities": "sequence",
            "interview_ids": "sequence",
            "unit_ids": "sequence",
            "content_warnings": "sequence",
            "answers": "sequence",
            "questions": "sequence",
            "concern_labels": "any",
            "benefit_labels": "any",
            "far_threshold": "float",
            "far_quantile": "float",
            "quotes_per_cluster": "int",
            "quotes_exclude_warnings": "bool",
            "quote_max_words": "int",
            "far_n_groups": "int",
            "kmeans_seed": "int",
        },
        outputs={
            "concern_quotes": "any",
            "benefit_quotes": "any",
            "far_groups": "any",
            "n_quotes": "int",
        },
        effect="pure-seeded",
        arg_modes=("args", "row_args", "column_args"),
    ),
    note="Most typical answers per frozen cluster; far phrases grouped separately.",
)
def pick_interview_quotes(
    phrase_ids: Sequence[Any],
    phrases: Sequence[Any],
    kinds: Sequence[Any],
    cluster_ids: Sequence[Any],
    similarities: Sequence[Any],
    best_similarities: Sequence[Any],
    interview_ids: Sequence[Any],
    unit_ids: Sequence[Any],
    content_warnings: Sequence[Any],
    answers: Sequence[Any],
    questions: Sequence[Any],
    concern_labels: Any = None,
    benefit_labels: Any = None,
    far_threshold: float = 0.0,
    far_quantile: float = 0.05,
    quotes_per_cluster: int = 5,
    quotes_exclude_warnings: bool = True,
    quote_max_words: int = 80,
    far_n_groups: int = 10,
    kmeans_seed: int = 42,
) -> Dict[str, Any]:
    frame = pd.DataFrame({
        "phrase_id": list(phrase_ids),
        "phrase": list(phrases),
        "kind": [str(v) for v in kinds],
        "cluster_id": [int(v) if v is not None and str(v) != "nan" else -1 for v in cluster_ids],
        "similarity": list(similarities),
        "best_similarity": list(best_similarities),
        "interview_id": [str(v) for v in interview_ids],
        "unit_id": [str(v) for v in unit_ids],
        "content_warnings": ["" if v is None else str(v) for v in content_warnings],
        "answer": list(answers),
        "question": list(questions),
    })
    exclude = quotes_exclude_warnings if isinstance(quotes_exclude_warnings, bool) else flag(quotes_exclude_warnings)

    def quotes_for(kind: str, labels_raw: Any) -> List[Dict[str, Any]]:
        labels = labels_from_codebook(labels_raw)
        df = frame.loc[frame["kind"] == kind].copy()
        if exclude:
            df = df[df["content_warnings"].fillna("") == ""]
        if df.empty:
            return []
        df = (
            df.sort_values("similarity", ascending=False)
            .drop_duplicates(["cluster_id", "interview_id"])
            .groupby("cluster_id", group_keys=False)
            .head(int(quotes_per_cluster or 5))
        )
        rows = []
        for rec in df.itertuples(index=False):
            rows.append({
                "cluster_id": int(rec.cluster_id),
                "cluster_label": labels.get(int(rec.cluster_id), str(rec.cluster_id)),
                "similarity": float(rec.similarity) if rec.similarity is not None else 0.0,
                "phrase": rec.phrase,
                "interview_id": rec.interview_id,
                "excerpt": excerpt(rec.answer, int(quote_max_words or 80)),
            })
        return rows

    concern_quotes = quotes_for("concern", concern_labels)
    benefit_quotes = quotes_for("benefit", benefit_labels)
    far_groups: List[Dict[str, Any]] = []
    threshold = float(far_threshold or 0.0)
    if threshold <= 0.0:
        scores = pd.to_numeric(frame["best_similarity"], errors="coerce").dropna()
        if len(scores):
            threshold = float(scores.quantile(float(far_quantile or 0.05)))
    far = frame[pd.to_numeric(frame["best_similarity"], errors="coerce") < threshold]
    n_groups = int(far_n_groups or 10)
    if len(far) >= n_groups:
        far_groups = (
            far.groupby("kind")
            .size()
            .rename("n_phrases")
            .reset_index()
            .to_dict(orient="records")
        )
        far_groups.append({
            "note": "far phrases counted; grouping uses stored best_similarity only",
            "n_groups_requested": n_groups,
            "seed": int(kmeans_seed or 42),
            "n_far": int(len(far)),
        })
    return {
        "concern_quotes": concern_quotes,
        "benefit_quotes": benefit_quotes,
        "far_groups": far_groups,
        "n_quotes": len(concern_quotes) + len(benefit_quotes),
    }
