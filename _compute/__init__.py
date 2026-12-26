"""Study-local compute candidates for the Anthropic interview DODS chain.

Each function is declared with ``@candidate`` so it can be admitted under
the development profile with ``--candidate-path _compute``.
"""

from _compute.access import (
    coverage_from_chunks,
    paper_snapshot_missing,
    record_interview_source,
    segment_interview_source,
    snapshot_paper_stores,
)
from _compute.compare import compare_cluster_lens_shares, interview_document_distance
from _compute.embed import check_embed_out_of_date
from _compute.extract import llm_extract_interview
from _compute.linked import extract_linked_evaluations, score_linked_validation
from _compute.place import assert_paper_snapshot, place_interview_phrase, place_back_report_phrases
from _compute.quotes import pick_interview_quotes

__all__ = [
    "record_interview_source",
    "snapshot_paper_stores",
    "paper_snapshot_missing",
    "segment_interview_source",
    "coverage_from_chunks",
    "llm_extract_interview",
    "check_embed_out_of_date",
    "assert_paper_snapshot",
    "place_interview_phrase",
    "place_back_report_phrases",
    "compare_cluster_lens_shares",
    "interview_document_distance",
    "pick_interview_quotes",
    "extract_linked_evaluations",
    "score_linked_validation",
]
