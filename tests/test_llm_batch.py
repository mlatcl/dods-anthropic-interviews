"""LLM populate buttons use per-unit batches, not a corpus internal loop."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

LLM_BUTTONS = (
    ("02_extract.md", "_extract_concern"),
    ("02_extract.md", "_extract_benefit"),
    ("02_embed.md", "_embed"),
    ("07_linked.md", "_linked"),
)


def _stage(name: str) -> dict:
    return yaml.safe_load((ROOT / name).read_text(encoding="utf-8").split("\n---\n")[0])


def _review_entry(name: str, field: str) -> dict:
    return next(e for e in _stage(name)["review"] if e.get("field") == field)


def test_llm_populate_buttons_use_batch_keys():
    for stage, field in LLM_BUTTONS:
        args = _review_entry(stage, field)["args"]
        assert args.get("all") is True, f"{stage} {field} missing all: true"
        assert args.get("batch"), f"{stage} {field} missing batch"
        assert args.get("concurrency"), f"{stage} {field} missing concurrency"
        assert args.get("grain") != "corpus", f"{stage} {field} must not set grain: corpus"


def test_07_linked_is_interview_grain():
    fm = _stage("07_linked.md")
    inherit = fm["inherit"]
    assert inherit["filename"] == "06_quotes.md"
    assert inherit["along"] == "output"
    assert "input" in inherit["ignore"]
    assert fm["input"]["type"] == "series"
    assert fm["input"]["index"] == "interview_id"
    assert fm["input"]["specifications"]["filename"] == "chunks.yml"
    assert fm["cache"]["index"] == "interview_id"
    assert fm["output"]["explode"]["index"] == "link_id"
    args = _review_entry("07_linked.md", "_linked")["args"]
    assert args["target"] == "n_links"
    assert "grain" not in args
    compute = args["compute"]
    assert compute["row_args"]["interview_id"] == "interview_id"
    assert "store_args" not in compute


def test_08_validate_still_inherits_linked_output():
    inherit = _stage("08_validate.md")["inherit"]
    assert inherit["filename"] == "07_linked.md"
    assert inherit["along"] == "output"
    assert "cache" in inherit["ignore"]
