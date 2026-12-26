"""Interview extract: paper ``llm_extract_variant`` plus the product-name filter."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from _compute._candidate import Spec, candidate, clean_str
from _compute.arrays import as_plain_list

PROMPT_VARIANTS = ("A_current", "B_broader", "C_no_decon")
KEEPS_TECH_TERMS = frozenset({"C_no_decon"})

PRODUCT_WORDS: List[str] = [
    "claude", "anthropic", "chatgpt", "gpt", "openai", "gemini", "copilot",
    "fable", "mythos", "llm", "llms", "chatbot", "chatbots", "grok",
    "perplexity", "deepseek", "midjourney",
]


def _pattern(term: str) -> re.Pattern:
    parts = re.split(r"[\s-]+", term.strip())
    inner = r"[\s-]+".join(re.escape(p) for p in parts if p)
    return re.compile(rf"(?<!\w){inner}(?!\w)", re.IGNORECASE)


def find_term(phrase: str, terms: Sequence[str]) -> Optional[str]:
    for term in terms:
        if _pattern(term).search(str(phrase)):
            return term
    return None


def select_variant_prompt(prompt_variant: str, prompts: Dict[str, Any]) -> str:
    variant = clean_str(prompt_variant, "A_current")
    if variant not in PROMPT_VARIANTS:
        raise ValueError(
            f"Unknown prompt_variant {variant!r}; expected one of {PROMPT_VARIANTS}."
        )
    prompt = clean_str(prompts.get(variant))
    if not prompt.strip():
        raise ValueError(f"No prompt text for variant {variant!r}.")
    return prompt


def phrase_count(phrases: Any) -> int:
    if phrases is None or isinstance(phrases, (str, bytes)):
        return 0
    try:
        return len(phrases)
    except TypeError:
        return 0


def filter_product_phrases(
    phrases: Sequence[Any],
    product_words: Sequence[str] | None = None,
) -> List[Dict[str, Any]]:
    terms = list(product_words or PRODUCT_WORDS)
    kept: List[Dict[str, Any]] = []
    for item in phrases or []:
        if isinstance(item, dict):
            text = str(item.get("phrase") or item.get("text") or "")
            if text and find_term(text, terms) is None:
                kept.append(dict(item))
        elif isinstance(item, str) and item.strip() and find_term(item, terms) is None:
            kept.append({"phrase": item.strip()})
    return kept


@candidate(
    "llm_extract_interview",
    Spec(
        inputs={
            "text": "str",
            "prompt_variant": "str",
            "prompt_A_current": "str",
            "prompt_B_broader": "str",
            "prompt_C_no_decon": "str",
            "kinds": "sequence",
            "model": "str",
            "temperature": "float",
            "min_words": "int",
            "max_words": "int",
            "max_items": "int",
            "char_cap": "int",
            "tech_words": "sequence",
            "product_words": "sequence",
        },
        outputs="tuple",
        effect="external",
        arg_modes=("args", "row_args"),
    ),
    note="Paper extract pass, then drop phrases that name interview products.",
)
def llm_extract_interview(
    text: str,
    *,
    prompt_variant: str = "A_current",
    prompt_A_current: str = "",
    prompt_B_broader: str = "",
    prompt_C_no_decon: str = "",
    max_items: int = 8,
    product_words: Any = None,
    **kwargs: Any,
) -> Tuple[Dict[str, str], List[Dict[str, Any]], int, bool]:
    import inspect

    from referia.assess.compute.phrases import llm_extract_phrases
    from vongole.functions import phrases as _vphrases

    accepted = set(inspect.signature(_vphrases.llm_extract_phrases).parameters) - {
        "text",
        "prompt_template",
        "max_items",
        "kwargs",
    }
    extra = {k: v for k, v in kwargs.items() if k not in accepted}
    _vphrases.check_extract_kwargs(extra)

    prompt = select_variant_prompt(
        prompt_variant,
        {
            "A_current": prompt_A_current,
            "B_broader": prompt_B_broader,
            "C_no_decon": prompt_C_no_decon,
        },
    )
    if clean_str(prompt_variant, "A_current") in KEEPS_TECH_TERMS:
        kwargs.pop("tech_words", None)
    payload, phrases = llm_extract_phrases(
        text,
        prompt_template=prompt,
        max_items=max_items,
        **kwargs,
    )
    filtered = filter_product_phrases(phrases, as_plain_list(product_words) or PRODUCT_WORDS)
    n = phrase_count(filtered)
    return payload, filtered, n, n > 0
