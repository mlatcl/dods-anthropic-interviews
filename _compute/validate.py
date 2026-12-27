"""Hand-validation sheet: which interviews are sampled, and what the coder reads."""

from __future__ import annotations

import hashlib
import html
import re
from typing import Any, Dict, FrozenSet, List, Sequence, Tuple

from _compute._candidate import Spec, candidate, clean_str
from _compute.arrays import as_plain_list


def sample_interviews(interview_ids: Sequence[Any], n: int, seed: int) -> FrozenSet[str]:
    """The *n* interviews to code.

    Ranked by a seeded hash of the id, so the draw does not depend on row
    order, and a larger *n* keeps the interviews already coded.
    """
    ranked = sorted(
        {str(i) for i in interview_ids},
        key=lambda iid: hashlib.sha256(f"{int(seed)}:{iid}".encode("utf-8")).hexdigest(),
    )
    return frozenset(ranked[: max(0, int(n))])


def _quote_pattern(quote: str) -> str:
    """Match *quote* with any spacing, case, or straight/curly punctuation."""
    groups = {"'": "['\u2018\u2019]", '"': '["\u201c\u201d]', "-": "[-\u2013\u2014]"}
    for char in "\u2018\u2019":
        groups[char] = groups["'"]
    for char in "\u201c\u201d":
        groups[char] = groups['"']
    for char in "\u2013\u2014":
        groups[char] = groups["-"]
    words = quote.strip(" .\"'").split()
    return r"\s+".join("".join(groups.get(c, re.escape(c)) for c in word) for word in words)


def _mark(answer: str, quotes: Sequence[str]) -> str:
    """Escape *answer* for HTML and mark the spans that match *quotes*."""
    spans: List[Tuple[int, int]] = []
    for quote in quotes:
        pattern = _quote_pattern(quote)
        if pattern:
            spans.extend(m.span() for m in re.finditer(pattern, answer, re.IGNORECASE))
    out, at = [], 0
    for start, end in sorted(spans):
        start = max(start, at)
        if end <= start:
            continue
        out.append(html.escape(answer[at:start]))
        out.append(f"<mark>{html.escape(answer[start:end])}</mark>")
        at = end
    out.append(html.escape(answer[at:]))
    return "".join(out).replace("\n", "<br>")


def interview_html(
    labels: Sequence[Any], questions: Sequence[Any], answers: Sequence[Any], quotes: Sequence[str]
) -> str:
    """One interview as HTML, in interview order, with the evidence marked."""
    parts = []
    for label, question, answer in zip(labels, questions, answers):
        text = clean_str(answer)
        if not text:
            continue
        parts.append(
            f"<h4>{html.escape(clean_str(label))}</h4>"
            f"<p><em>Interviewer: {html.escape(clean_str(question))}</em></p>"
            f"<p>{_mark(text, quotes)}</p>"
        )
    return "".join(parts)


LINK_FIELDS = (
    "benefit", "concern", "link_type", "relationship", "response",
    "response_type", "basis", "evidence", "evidence_status",
)


@candidate(
    "build_validation_sheet",
    Spec(
        inputs={
            "link_ids": "sequence",
            "link_interview_ids": "sequence",
            **{name: "sequence" for name in LINK_FIELDS},
            "interview_ids": "sequence",
            "section_labels": "sequence",
            "questions": "sequence",
            "answers": "sequence",
            "validation_sample": "int",
            "validation_seed": "int",
        },
        outputs={"sheet": "any", "n_sampled": "int"},
        effect="pure",
        arg_modes=("args", "row_args"),
    ),
    note="Coding sheet for a random sample of interviews, one row per extracted link.",
)
def build_validation_sheet(
    link_ids: Sequence[Any],
    link_interview_ids: Sequence[Any],
    benefit: Sequence[Any],
    concern: Sequence[Any],
    link_type: Sequence[Any],
    relationship: Sequence[Any],
    response: Sequence[Any],
    response_type: Sequence[Any],
    basis: Sequence[Any],
    evidence: Sequence[Any],
    evidence_status: Sequence[Any],
    interview_ids: Sequence[Any] = (),
    section_labels: Sequence[Any] = (),
    questions: Sequence[Any] = (),
    answers: Sequence[Any] = (),
    validation_sample: int = 60,
    validation_seed: int = 42,
) -> Dict[str, Any]:
    """Rows to code: every link from the sampled interviews.

    The draw is over all interviews, so some have no extracted link. Those
    have nothing to judge for precision and get no row.
    """
    fields = dict(zip(LINK_FIELDS, (
        benefit, concern, link_type, relationship, response,
        response_type, basis, evidence, evidence_status,
    )))
    ids = [str(i) for i in as_plain_list(interview_ids)]
    sampled = sample_interviews(ids, validation_sample, validation_seed)
    sections: Dict[str, List[int]] = {iid: [] for iid in sampled}
    for k, iid in enumerate(ids):
        if iid in sections:
            sections[iid].append(k)
    links: Dict[str, List[int]] = {iid: [] for iid in sampled}
    for k, iid in enumerate(link_interview_ids):
        if str(iid) in links:
            links[str(iid)].append(k)

    sheet: List[Dict[str, Any]] = []
    with_links = sorted(iid for iid in sampled if links[iid])
    for number, iid in enumerate(with_links, start=1):
        found = links[iid]
        for position, k in enumerate(found, start=1):
            row = {name: clean_str(fields[name][k]) for name in LINK_FIELDS}
            quotes = [q for q in row["evidence"].split(" || ") if q.strip()]
            at = sections[iid]
            sheet.append({
                "link_id": str(link_ids[k]),
                "interview_id": iid,
                **row,
                "position": (
                    f"Interview {number} of {len(with_links)}, link {position} of {len(found)}"
                ),
                "interview_text": interview_html(
                    [section_labels[j] for j in at],
                    [questions[j] for j in at],
                    [answers[j] for j in at],
                    quotes,
                ),
            })
    return {"sheet": sheet, "n_sampled": len(sampled)}
