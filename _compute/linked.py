"""Linked benefit–concern evaluations, evidence check, and validation scores."""

from __future__ import annotations

import json
import logging
import re
import time
import unicodedata
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np
from _compute._candidate import Spec, candidate, clean_str, is_missing_scalar
from _compute.access import SECTIONS, SECTION_KEYS, segment_interview
from _compute.arrays import as_plain_list, flag
from _compute.extract import PRODUCT_WORDS, find_term

LINK_TYPES = {
    "same_mechanism", "conditional", "distributional", "collective",
    "over_time", "changes_value", "other",
}
RESPONSE_TYPES = {
    "boundary", "verification", "changed_practice", "wants_institutional", "none",
}
BASES = {"own_experience", "others_experience", "speculation"}

SYSTEM_MSG = (
    "You analyse interview transcripts for a social science study. You extract only "
    "what participants themselves say, and quote them exactly."
)

LINKED_PROMPT = """Below are a participant's answers from an interview about AI in their life.

Find every place where the PARTICIPANT explicitly connects a BENEFIT of AI with a CONCERN about AI: for example, the same use helps and harms; a benefit only holds under certain conditions; one person's gain is another's cost; individually sensible use adds up to a worse collective outcome; a short-term gain undermines something longer-term; or automating an activity removes what made it worth doing.

STRICT RULES:
1. Only links the participant states or clearly implies in their own reasoning ("but", "which means", "only if", "the problem is that it also..."). Do NOT pair a benefit and a concern just because both appear in the interview. The interview deliberately asks for good and bad experiences separately, so most interviews contain both without linking them.
2. The interviewer's words are context only. Never use them as evidence.
3. Write "benefit" and "concern" as short general phrases (3-10 words) that could apply to ANY technology: remove all technology-specific references (AI, Claude, ChatGPT, coding agent, etc.). Examples: "quicker journeys to work" / "more noise for nearby residents"; "cheaper weekly food shopping" / "fewer independent local shops".
4. "evidence" must be 1-2 passages copied EXACTLY from the participant's answers (same words, same spelling, including typos), each a contiguous span of at most 60 words. No paraphrase, no ellipses inside a span.
5. If they describe how they handle the tension (a rule, a boundary, a checking habit, a change in practice, or something they want institutions to do), summarise it in "response"; otherwise null.

For each link return:
- "benefit": general phrase
- "concern": general phrase
- "link_type": one of same_mechanism, conditional, distributional, collective, over_time, changes_value, other
- "relationship": one sentence, in your words, on how the participant connects them
- "response": short summary or null
- "response_type": one of boundary, verification, changed_practice, wants_institutional, none
- "basis": one of own_experience, others_experience, speculation
- "evidence": list of 1-2 exact quotes

Return JSON only: {{"links": [ ... ]}}. If there are no explicit links, return {{"links": []}}.

Interview:
{text}"""

_QUOTES = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2013": "-", "\u2014": "-", "\u00a0": " ",
})


def normalise(s: str) -> str:
    s = unicodedata.normalize("NFKC", str(s)).translate(_QUOTES).lower()
    return re.sub(r"\s+", " ", s).strip()


def prompt_examples(prompt: str = LINKED_PROMPT) -> set[str]:
    """The example phrases quoted in the prompt's "Examples:" line, normalised."""
    line = re.search(r"Examples:(.*)", prompt)
    return {normalise(p) for p in re.findall(r'"([^"]+)"', line.group(1))} if line else set()


def count_prompt_examples(links: Sequence[dict], examples: set[str]) -> int:
    """Links whose benefit or concern is exactly one of the prompt's examples."""
    return sum(1 for x in links if {normalise(x["benefit"]), normalise(x["concern"])} & examples)


def check_evidence(evidence: Sequence[str], source: str) -> str:
    src = normalise(source)
    quotes = [normalise(q).strip(" .\"'") for q in (evidence or []) if str(q).strip()]
    if not quotes:
        return "failed"
    hits = [q in src for q in quotes]
    return "verified" if all(hits) else ("partial" if any(hits) else "failed")


def parse_links(content: Optional[str]) -> List[dict]:
    if not content:
        return []
    match = re.search(r"\{.*\}", content, re.S)
    if not match:
        raise ValueError("no JSON object in reply")
    data = json.loads(match.group(0))
    links = data.get("links", []) if isinstance(data, dict) else []
    out = []
    for item in links:
        if not isinstance(item, dict) or not item.get("benefit") or not item.get("concern"):
            continue
        evidence = item.get("evidence") or []
        evidence = [evidence] if isinstance(evidence, str) else [str(e) for e in evidence][:2]
        out.append({
            "benefit": str(item["benefit"]).strip(),
            "concern": str(item["concern"]).strip(),
            "link_type": item.get("link_type") if item.get("link_type") in LINK_TYPES else "other",
            "relationship": str(item.get("relationship") or "").strip(),
            "response": (
                str(item["response"]).strip()
                if item.get("response") not in (None, "", "null") else None
            ),
            "response_type": item.get("response_type") if item.get("response_type") in RESPONSE_TYPES else "none",
            "basis": item.get("basis") if item.get("basis") in BASES else "speculation",
            "evidence": evidence,
        })
    return out


def interview_text_from_chunks(questions: Sequence[Any], answers: Sequence[Any], sections: Sequence[Any], max_chars: int) -> tuple[str, str]:
    parts, participant = [], []
    for question, answer, section in zip(questions, answers, sections):
        ans = str(answer or "").strip()
        if not ans:
            continue
        label = str(section)
        parts.append(f"[{label}]\nInterviewer: {question}\nParticipant: {ans}")
        participant.append(ans)
    text = "\n\n".join(parts)
    return text[: int(max_chars or 14000)], "\n".join(participant)


_CHAT_RETRY_ATTEMPTS = 8
_CHAT_RETRY_BACKOFF = 2.0
_CHAT_RETRY_WAIT_RE = re.compile(
    r"try again in ([0-9]*\.?[0-9]+)\s*(ms|s)?",
    re.IGNORECASE,
)
log = logging.getLogger(__name__)


def _retryable_openai_errors() -> tuple:
    """OpenAI errors that linked chat should retry: 429, timeout, connection."""
    try:
        import openai
    except ImportError:
        return ()
    names = ("RateLimitError", "APITimeoutError", "APIConnectionError")
    return tuple(
        cls
        for name in names
        if isinstance(cls := getattr(openai, name, None), type)
    )


def _chat_retry_wait(exc: BaseException, fallback: float) -> float:
    """Seconds to wait after a retryable chat error.

    Prefer ``Retry-After``, then a ``try again in 12ms`` hint, never less than
    ``fallback``. Cap at 60s so a bad header cannot stall a run.
    """
    wait = float(fallback)
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None) or {}
    retry_after = None
    if hasattr(headers, "get"):
        retry_after = headers.get("retry-after") or headers.get("Retry-After")
    if retry_after is not None:
        try:
            wait = max(wait, float(retry_after))
        except (TypeError, ValueError):
            pass
    match = _CHAT_RETRY_WAIT_RE.search(str(exc))
    if match:
        amount = float(match.group(1))
        unit = (match.group(2) or "s").lower()
        hinted = amount / 1000.0 if unit == "ms" else amount
        wait = max(wait, hinted)
    return min(max(wait, 0.05), 60.0)


def _chat_create_with_retry(client: Any, **kwargs: Any):
    retryable = _retryable_openai_errors()
    attempts = _CHAT_RETRY_ATTEMPTS
    for attempt in range(attempts):
        try:
            return client.chat.completions.create(**kwargs)
        except retryable as exc:
            if attempt >= attempts - 1:
                raise
            wait = _chat_retry_wait(exc, fallback=_CHAT_RETRY_BACKOFF ** attempt)
            log.warning(
                "Chat call failed (%s/%s): %s; retrying in %.2fs",
                attempt + 1,
                attempts,
                exc,
                wait,
            )
            time.sleep(wait)
    raise RuntimeError("chat retry loop exited without a response")


def _complete_json(model: str, temperature: float) -> Callable[[list], str]:
    from openai import OpenAI

    client = OpenAI()

    def complete(messages: list) -> str:
        response = _chat_create_with_retry(
            client,
            model=model,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"},
            max_tokens=2500,
        )
        return response.choices[0].message.content or ""

    return complete


def _interview_id_scalar(value: Any) -> str:
    """Interview id from a series row, which may pack the id as a repeated list."""
    if isinstance(value, (list, tuple, np.ndarray)):
        vals = [
            str(v).strip()
            for v in value
            if not is_missing_scalar(v) and str(v).strip()
        ]
        if not vals:
            return ""
        unique = list(dict.fromkeys(vals))
        if len(unique) != 1:
            raise ValueError(f"series row has mixed interview_id values: {unique!r}")
        return unique[0]
    return clean_str(value, "")


@candidate(
    "extract_linked_evaluations",
    Spec(
        inputs={
            "interview_id": "any",
            "questions": "sequence",
            "answers": "sequence",
            "sections": "sequence",
            "linked_model": "str",
            "linked_temperature": "float",
            "linked_max_chars": "int",
        },
        outputs={
            "links": "any",
            "n_links": "int",
            "n_verified": "int",
            "n_prompt_examples": "int",
        },
        effect="external",
        arg_modes=("args", "row_args"),
    ),
    note="One linked-evaluation call per interview, with evidence checked against answers.",
)
def extract_linked_evaluations(
    interview_id: Any,
    questions: Sequence[Any],
    answers: Sequence[Any],
    sections: Sequence[Any],
    linked_model: str = "gpt-4o-mini",
    linked_temperature: float = 0.0,
    linked_max_chars: int = 14000,
    complete: Optional[Callable[[list], str]] = None,
) -> Dict[str, Any]:
    """Extract links for one interview. Exhausted chat retries raise so populate can retry the row."""
    iid = _interview_id_scalar(interview_id)
    if not iid:
        raise ValueError("extract_linked_evaluations needs an interview_id")
    complete_fn = complete or _complete_json(
        clean_str(linked_model, "gpt-4o-mini"), float(linked_temperature or 0.0)
    )
    text, source = interview_text_from_chunks(
        as_plain_list(questions),
        as_plain_list(answers),
        as_plain_list(sections),
        int(linked_max_chars or 14000),
    )
    messages = [
        {"role": "system", "content": SYSTEM_MSG},
        {"role": "user", "content": LINKED_PROMPT.format(text=text)},
    ]
    links = parse_links(complete_fn(messages))
    rows: List[Dict[str, Any]] = []
    for j, link in enumerate(links):
        status = check_evidence(link["evidence"], source)
        if status == "failed":
            continue
        rows.append({
            "link_id": f"{iid}::L{j}",
            "interview_id": iid,
            "item_id": iid,
            **link,
            "evidence": " || ".join(link["evidence"]),
            "evidence_status": status,
            "tech_word": bool(
                find_term(link["benefit"], PRODUCT_WORDS) or find_term(link["concern"], PRODUCT_WORDS)
            ),
        })
    verified = sum(1 for row in rows if row.get("evidence_status") == "verified")
    return {
        "links": rows,
        "n_links": len(rows),
        "n_verified": verified,
        "n_prompt_examples": count_prompt_examples(rows, prompt_examples()),
    }


@candidate(
    "score_linked_validation",
    Spec(
        inputs={
            "link_is_real": "sequence",
            "interview_ids": "sequence",
            "missed_links": "sequence",
        },
        outputs={
            "links_judged": "int",
            "true_links": "int",
            "precision": "float",
            "recall": "float",
            "n_missed_links": "int",
            "interviews_read": "int",
        },
        effect="pure",
        arg_modes=("args", "column_args"),
    ),
    note="Precision from coded link rows. Recall covers only interviews read for missed links.",
)
def score_linked_validation(
    link_is_real: Sequence[Any] = (),
    interview_ids: Sequence[Any] = (),
    missed_links: Sequence[Any] = (),
) -> Dict[str, Any]:
    """Score the coded links.

    Precision uses every coded link. Recall uses only interviews that have
    been read for missed links, so that true links from unread interviews do
    not inflate it. *missed_links* is given once per interview, where 0 is an
    answer and blank means not read. Without it recall stays empty.
    """
    codes = [clean_str(v).lower() for v in link_is_real]
    judged = sum(bool(v) for v in codes)
    real = [v.startswith("y") for v in codes]
    tp = sum(real)

    missed: Dict[str, int] = {}
    for iid, count in zip(interview_ids, missed_links):
        if clean_str(count):
            missed[str(iid)] = missed.get(str(iid), 0) + int(float(count))
    n_missed = sum(missed.values())
    tp_read = sum(ok for ok, iid in zip(real, interview_ids) if str(iid) in missed)
    found = tp_read + n_missed
    return {
        "links_judged": judged,
        "true_links": tp,
        "precision": (tp / judged) if judged else float("nan"),
        "recall": (tp_read / found) if found else float("nan"),
        "n_missed_links": n_missed,
        "interviews_read": len(missed),
    }
