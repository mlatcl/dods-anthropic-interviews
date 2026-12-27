"""The hand-validation sample and the text the coder reads."""

from __future__ import annotations

from _compute.validate import (
    LINK_FIELDS,
    build_validation_sheet,
    interview_html,
    sample_interviews,
)

IDS = [f"iv{n:03d}" for n in range(200)]


def _sheet(n=3):
    ids = ["a", "a", "b", "c"]
    links = {name: ["x", "y"] for name in LINK_FIELDS}
    links["evidence"] = ["saves me hours || but I worry", "nothing here"]
    return build_validation_sheet(
        link_ids=["a::L0", "a::L2"], link_interview_ids=["a", "a"], **links,
        interview_ids=ids, section_labels=["S1", "S2", "S1", "S1"], questions=["Q"] * 4,
        answers=["It saves me  hours", "But I worry", "fine", "ok"], validation_sample=n,
    )


def test_sample_is_repeatable_and_ignores_row_order():
    drawn = sample_interviews(IDS, 20, 42)
    assert len(drawn) == 20
    assert drawn == sample_interviews(list(reversed(IDS)) * 2, 20, 42)
    assert drawn != sample_interviews(IDS, 20, 43)


def test_larger_sample_keeps_interviews_already_drawn():
    assert sample_interviews(IDS, 20, 42) < sample_interviews(IDS, 40, 42)


def test_sheet_has_every_link_from_the_sampled_interviews():
    out = _sheet()
    assert out["n_sampled"] == 3
    assert [r["link_id"] for r in out["sheet"]] == ["a::L0", "a::L2"]
    assert out["sheet"][1]["position"] == "Interview 1 of 1, link 2 of 2"


def test_sheet_shows_the_whole_interview_with_evidence_marked():
    text = _sheet()["sheet"][0]["interview_text"]
    assert "<mark>saves me  hours</mark>" in text
    assert "<mark>But I worry</mark>" in text
    assert text.index("S1") < text.index("S2")


def test_evidence_matches_across_quote_styles_and_text_is_escaped():
    text = interview_html(["S"], ["Q?"], ["I don\u2019t <b>trust</b> it\nat all"], ["don't", "it at all"])
    assert "<mark>don\u2019t</mark>" in text
    assert "&lt;b&gt;trust&lt;/b&gt;" in text and "<b>" not in text
    assert "<mark>it<br>at all</mark>" in text


def test_overlapping_evidence_is_marked_once():
    text = interview_html(["S"], ["Q"], ["one two three"], ["one two", "two three"])
    assert text.endswith("<p><mark>one two</mark><mark> three</mark></p>")
