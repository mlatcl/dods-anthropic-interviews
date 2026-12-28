"""Fixture tests for the CIP-0001 interview DODS chain."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from _compute.access import (
    SECTION_KEYS,
    build_units,
    coverage_from_chunks,
    segment_interview,
)
from _compute.extract import filter_product_phrases, find_term, PRODUCT_WORDS
from _compute.compare import assign_pseudo_documents
from _compute.linked import score_linked_validation
from _compute.place import assign_one, place_back_arrays
from tests.test_access import GUIDE, make_interview

ROOT = Path(__file__).resolve().parents[1]
PAPER = Path("/Users/neil/mlatcl/dods-pub-dialogue/_data/corpus")


def test_segment_fixture_finds_nine_sections():
    segs = segment_interview(make_interview())
    assert [s["section"] for s in segs] == SECTION_KEYS
    interviews = pd.DataFrame([{
        "id": "iv1",
        "country": "GB",
        "language": "en",
        "turns": make_interview(),
        "content_warnings": [],
    }])
    units = build_units(interviews, min_answer_words=3, include_question=True, max_chars=8000)
    assert units
    assert units[0]["text"].startswith("Question:")
    assert {u["section"] for u in units} == set(SECTION_KEYS)


def test_coverage_reports_all_section_keys():
    interviews = pd.DataFrame([{
        "id": "iv1",
        "country": "GB",
        "language": "en",
        "turns": make_interview(),
        "content_warnings": [],
    }])
    units = build_units(interviews)
    result = coverage_from_chunks(
        [u["interview_id"] for u in units],
        [u["section"] for u in units],
        [u["interview_short_skips"] for u in units],
        [u["interview_n_sections"] for u in units],
        [u["content_warnings"] for u in units],
        [u["interview_sections"] for u in units],
    )
    assert result["n_interviews"] == 1
    assert set(result["section_found_rates"]) == set(SECTION_KEYS)
    assert all(rate == 1.0 for rate in result["section_found_rates"].values())


def test_product_filter_drops_named_products():
    kept = filter_product_phrases(
        [{"phrase": "loss of meaningful work"}, {"phrase": "Claude makes me lazy"}],
        PRODUCT_WORDS,
    )
    assert [row["phrase"] for row in kept] == ["loss of meaningful work"]
    assert find_term("using ChatGPT at work", PRODUCT_WORDS) == "chatgpt"


def test_extract_parameters_match_paper_plus_product_words():
    interview = yaml.safe_load((ROOT / "_data/02_extract/parameters.yml").read_text())[0]
    paper = yaml.safe_load(
        Path("/Users/neil/mlatcl/dods-pub-dialogue/_data/02_extract/parameters.yml").read_text()
    )[0]
    for key in (
        "extract_model",
        "extract_temperature",
        "extract_min_words",
        "extract_max_words",
        "max_items",
        "extraction_text_char_cap",
        "prompt_variant",
        "tech_words",
    ):
        assert interview[key] == paper[key], key
    assert interview["extract_temperature"] == 0
    assert interview["extraction_text_char_cap"] == 8000
    assert "claude" in interview["product_words"]
    embed_i = yaml.safe_load((ROOT / "_data/02_embed/parameters.yml").read_text())[0]
    embed_p = yaml.safe_load(
        Path("/Users/neil/mlatcl/dods-pub-dialogue/_data/02_embed/parameters.yml").read_text()
    )[0]
    assert embed_i["embedding_model"] == embed_p["embedding_model"]
    assert embed_i["l2_normalise"] == embed_p["l2_normalise"]


def test_privacy_tracked_files_have_no_secrets_or_quotes():
    tracked = []
    git = ROOT / ".git"
    if git.exists():
        import subprocess

        tracked = subprocess.check_output(["git", "-C", str(ROOT), "ls-files"], text=True).splitlines()
    banned_names = {"transcripts.parquet", "quotes.yml", "links.parquet"}
    for rel in tracked:
        name = Path(rel).name
        assert name not in banned_names, rel
        path = ROOT / rel
        if path.suffix.lower() in {".md", ".yml", ".py", ".txt", ".html"} and path.is_file():
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert re.search(r"sk-(proj-)?[A-Za-z0-9_\-]{20,}|sk-ant-[A-Za-z0-9_\-]{20,}", text) is None, rel
            assert ("OPENAI_" + "API_KEY=") not in text


@pytest.mark.skipif(not (PAPER / "codebook.parquet").is_file(), reason="paper stores missing")
def test_place_back_on_paper_stores():
    codebook = pd.read_parquet(PAPER / "codebook.parquet").iloc[0]
    phrases = pd.read_parquet(PAPER / "phrases.parquet")
    result = place_back_arrays(
        phrases["embedding"].tolist(),
        phrases["kind"].tolist(),
        list(codebook["cluster_ids"]),
        list(codebook["kinds"]),
        codebook["concern_centroids"],
        codebook["benefit_centroids"],
    )
    assert result["place_back_n"] == len(phrases)
    assert result["place_back_agreement"] == 1.0
    assert result["place_back_ok"] is True


def test_snapshot_hash_helper_detects_mutation(tmp_path):
    from _compute.arrays import sha256_file

    path = tmp_path / "codebook.bin"
    path.write_bytes(b"abc")
    first = sha256_file(path)
    path.write_bytes(b"abd")
    assert sha256_file(path) != first
    assert first == hashlib.sha256(b"abc").hexdigest()


def test_assert_snapshot_rejects_mutated_file(tmp_path, monkeypatch):
    from _compute.arrays import sha256_file
    from _compute.place import assert_paper_snapshot

    dest = tmp_path / "_data" / "paper"
    dest.mkdir(parents=True)
    codebook = dest / "codebook.parquet"
    codebook.write_bytes(b"frozen-codebook")
    monkeypatch.setattr("_compute.place.STUDY_ROOT", tmp_path)
    hashes = {"codebook.parquet": sha256_file(codebook)}
    assert assert_paper_snapshot("_data/paper", hashes) is True
    codebook.write_bytes(b"mutated-codebook")
    with pytest.raises(ValueError, match="hash mismatch"):
        assert_paper_snapshot("_data/paper", hashes)


def test_pseudo_documents_map_repeated_phrase_rows():
    mapping = assign_pseudo_documents(
        ["iv1", "iv1", "iv2", "iv2"],
        ["GB", "GB", "GB", "GB"],
        size=50,
        seed=1,
    )
    assert mapping.index.is_unique
    mapped = pd.Series(["iv1", "iv1", "iv2", "iv2"]).map(mapping)
    assert mapped.notna().all()
    assert mapped.iloc[0] == mapped.iloc[1]
    assert set(mapping.index) == {"iv1", "iv2"}


def test_validation_ignores_uncoded_missing_links():
    empty = score_linked_validation([None, float("nan"), ""], ["a", "a", "b"], [None, "", float("nan")])
    assert empty["links_judged"] == 0
    assert empty["true_links"] == 0
    assert empty["precision"] != empty["precision"]
    assert empty["recall"] != empty["recall"]
    coded = score_linked_validation(["yes", "no", None, float("nan")], ["a", "a", "b", "b"], ["1", None, "0", ""])
    assert coded["links_judged"] == 2
    assert coded["true_links"] == 1
    assert coded["precision"] == pytest.approx(0.5)
    assert coded["recall"] == pytest.approx(0.5)
    assert coded["n_missed_links"] == 1
    assert coded["interviews_read"] == 2


def test_recall_needs_missed_link_counts():
    # Blank is "not read yet"; zero is an answer.
    unread = score_linked_validation(["yes", "yes"], ["a", "a"], [None, ""])
    assert unread["recall"] != unread["recall"]
    precision_only = score_linked_validation(["yes", "no"])
    assert precision_only["precision"] == 0.5
    assert precision_only["recall"] != precision_only["recall"]
    assert score_linked_validation(["yes", "yes"], ["a", "a"], ["0", None])["recall"] == 1.0


def test_recall_ignores_links_from_interviews_not_read():
    # Only interview a was read: one real link found, one missed.
    scored = score_linked_validation(
        ["yes", "yes", "yes", "yes"], ["a", "b", "b", "b"], ["1", None, None, None]
    )
    assert scored["true_links"] == 4 and scored["precision"] == 1.0
    assert scored["recall"] == pytest.approx(0.5)


def test_assign_one_picks_nearest_centroid():
    centroids = np.eye(3)
    cluster_id, similarity, best, second = assign_one(
        [0.0, 1.0, 0.0], centroids, rule="cosine"
    )
    assert cluster_id == 1
    assert best == pytest.approx(1.0)
    assert similarity == pytest.approx(1.0)
    assert second < best


def _stage(name):
    return yaml.safe_load((ROOT / name).read_text(encoding="utf-8").split("\n---\n")[0])


def _review_entry(name, field):
    return next(e for e in _stage(name)["review"] if e.get("field") == field)


def test_snapshot_flagged_missing_only_when_copies_are_absent(tmp_path, monkeypatch):
    from _compute.access import PAPER_COPIES, paper_snapshot_missing

    monkeypatch.setattr("_compute.access.STUDY_ROOT", tmp_path)
    dest = tmp_path / "_data" / "paper"
    dest.mkdir(parents=True)
    hashes = {name: "recorded" for _, name in PAPER_COPIES}
    hashes.update({"shared_structure.yml": "recorded", "study_emd.py": "recorded"})
    assert paper_snapshot_missing("_data/paper", hashes) is True
    for _, name in PAPER_COPIES:
        (dest / name).write_text("changed", encoding="utf-8")
    assert paper_snapshot_missing("_data/paper", hashes) is True
    (dest / "shared_structure.yml").write_text("changed", encoding="utf-8")
    assert paper_snapshot_missing("_data/paper", hashes) is False


def test_snapshot_button_reruns_when_flagged():
    assert _review_entry("00_themes.md", "_snapshot")["args"]["refresh_if"] == "refresh_snapshot"


def test_snapshot_hashes_checked_once_per_run():
    args = _review_entry("03_place.md", "_assert_snapshot")["args"]
    assert args["grain"] == "corpus"
    assert args["skip_filled"] is False


def test_validation_dropdown_values_are_scored():
    options = _review_entry("08_validate.md", "link_is_real")["args"]["options"]
    assert options == ["", "yes", "no", "unclear"]
    scored = score_linked_validation(["yes", "yes", "no"])
    assert scored["true_links"] == 2
    assert scored["precision"] == pytest.approx(2 / 3)
