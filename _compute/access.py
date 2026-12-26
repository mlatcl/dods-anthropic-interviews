"""Access candidates: interview provenance, paper snapshot, section units, coverage."""

from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import yaml

from _compute._candidate import Spec, candidate, clean_str, is_missing_scalar
from _compute.arrays import as_list, flag, sha256_file

STUDY_ROOT = Path(__file__).resolve().parents[1]

SECTIONS: List[Tuple[str, str, str]] = [
    ("last_use", "The last thing they used AI for",
     r"last thing you used (ai|it)|last time you used"),
    ("memorable", "Their most memorable moment with AI", r"memorable"),
    ("better", "A time AI made something better",
     r"(made|make|making) (something|things|anything) better|something better"),
    ("worse", "A time AI made something worse",
     r"(made|make|making) (something|things|anything) worse|something worse|flip side"),
    ("uneasy", "What they won't use AI for, or are uneasy about",
     r"decided not to use|uneasy|won'?t use (ai|it)|wouldn'?t use (ai|it)|not to use ai"),
    ("help_change", "What they'd like AI to help change",
     r"how the world works|help change|like ai to (help )?change"),
    ("keep", "What they wouldn't want AI to change",
     r"wouldn'?t want ai to change|wouldn'?t want (it )?to change|not want ai to change"
     r"|stay (as it is|the same)"),
    ("anthropic", "What they'd want Anthropic to do",
     r"anthropic to do|want anthropic|anthropic (do|could)|want us to do"),
    ("anything_else", "Anything else they wanted to share",
     r"thank you so much for sharing|anything else|before we wrap"),
]
SECTION_KEYS = [s[0] for s in SECTIONS]
_PATTERNS = [re.compile(s[2], re.I) for s in SECTIONS]
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")

PAPER_COPIES = (
    ("_data/02_extract/parameters.yml", "extract_parameters.yml"),
    ("_data/02_embed/parameters.yml", "embed_parameters.yml"),
    ("_data/corpus/phrases.parquet", "phrases.parquet"),
    ("_data/corpus/codebook.parquet", "codebook.parquet"),
    ("_data/corpus/lenses.yml", "lenses.yml"),
)
PAPER_OPTIONAL = (
    ("_data/corpus/shared_structure.yml", "shared_structure.yml"),
    ("_data/corpus/document_distance.yml", "document_distance.yml"),
    ("analysis/emd.py", "emd.py"),
)


def _local_file(filename: str, root: str) -> Path:
    return STUDY_ROOT / clean_str(root, "files") / clean_str(filename, "transcripts.parquet")


@candidate(
    "record_interview_source",
    Spec(
        inputs={
            "filename": "str",
            "root": "str",
            "source_url": "str",
            "kind": "str",
        },
        outputs={
            "local_file": "str",
            "fetched": "str",
            "bytes": "int",
            "sha256_fetched": "str",
            "n_interviews": "int",
            "retrieved": "str",
            "status": "str",
        },
        effect="read-io",
        arg_modes=("args", "row_args"),
    ),
    note="Record whether transcripts.parquet is on disk; never downloads.",
)
def record_interview_source(
    filename: str = "transcripts.parquet",
    root: str = "files",
    source_url: str = "",
    kind: str = "parquet",
) -> Dict[str, Any]:
    path = _local_file(filename, root)
    present = path.is_file()
    n_interviews = 0
    nbytes = 0
    digest = ""
    if present:
        nbytes = int(path.stat().st_size)
        digest = sha256_file(path)
        try:
            import pyarrow.parquet as pq

            n_interviews = int(pq.ParquetFile(path).metadata.num_rows)
        except Exception:
            n_interviews = 0
    return {
        "local_file": str(Path(clean_str(root, "files")) / clean_str(filename)),
        "fetched": "yes" if present else "",
        "bytes": nbytes,
        "sha256_fetched": digest,
        "n_interviews": n_interviews,
        "retrieved": datetime.now(timezone.utc).strftime("%Y-%m-%d") if present else "",
        "status": "present" if present else "missing",
    }


def _paper_root(paper_study: str) -> Path:
    raw = Path(clean_str(paper_study, "../dods-pub-dialogue"))
    if not raw.is_absolute():
        raw = (STUDY_ROOT / raw).resolve()
    return raw


def _git_head(repo: Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def _yaml_first(path: Path) -> Dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    if isinstance(data, list):
        return dict(data[0] or {})
    return dict(data)


@candidate(
    "snapshot_paper_stores",
    Spec(
        inputs={
            "paper_study": "str",
            "paper_directory": "str",
            "paper_index": "str",
            "primary_k": "int",
            "n_paper_reports": "int",
        },
        outputs={
            "paper_commit": "str",
            "snapshot_index": "str",
            "snapshot_k": "int",
            "snapshot_n_reports": "int",
            "prompt_variant": "str",
            "extract_temperature": "float",
            "embedding_model": "str",
            "paper_hashes": "any",
            "snapshot_ok": "bool",
            "snapshot_note": "str",
        },
        effect="read-io",
        arg_modes=("args", "row_args"),
    ),
    note="Copy frozen paper stores into _data/paper and record hashes.",
)
def snapshot_paper_stores(
    paper_study: str = "../dods-pub-dialogue",
    paper_directory: str = "_data/paper",
    paper_index: str = "pub-dialogue-v1",
    primary_k: int = 75,
    n_paper_reports: int = 71,
) -> Dict[str, Any]:
    src_root = _paper_root(paper_study)
    dest = STUDY_ROOT / clean_str(paper_directory, "_data/paper")
    dest.mkdir(parents=True, exist_ok=True)
    hashes: Dict[str, str] = {}
    missing: List[str] = []
    for rel, name in PAPER_COPIES:
        src = src_root / rel
        if not src.is_file():
            missing.append(rel)
            continue
        target = dest / name
        target.write_bytes(src.read_bytes())
        hashes[name] = sha256_file(target)
    for rel, name in PAPER_OPTIONAL:
        src = src_root / rel
        if src.is_file():
            target = dest / name
            target.write_bytes(src.read_bytes())
            hashes[name] = sha256_file(target)
    local_emd = STUDY_ROOT / "_compute" / "emd.py"
    if local_emd.is_file():
        hashes["study_emd.py"] = sha256_file(local_emd)
    extract_params = dest / "extract_parameters.yml"
    embed_params = dest / "embed_parameters.yml"
    prompt_variant = ""
    temperature = 0.0
    embedding_model = ""
    if extract_params.is_file():
        row = _yaml_first(extract_params)
        prompt_variant = str(row.get("prompt_variant") or "")
        temperature = float(row.get("extract_temperature") or 0.0)
    if embed_params.is_file():
        embedding_model = str(_yaml_first(embed_params).get("embedding_model") or "")
    ok = not missing
    note = "copied" if ok else "missing: " + ", ".join(missing)
    payload = {
        "paper_commit": _git_head(src_root),
        "snapshot_index": clean_str(paper_index, "pub-dialogue-v1"),
        "snapshot_k": int(primary_k or 75),
        "snapshot_n_reports": int(n_paper_reports or 71),
        "prompt_variant": prompt_variant,
        "extract_temperature": temperature,
        "embedding_model": embedding_model,
        "paper_hashes": hashes,
        "snapshot_ok": ok,
        "snapshot_note": note,
    }
    (dest / "snapshot_meta.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    if not ok:
        raise FileNotFoundError(note)
    return payload


@candidate(
    "paper_snapshot_missing",
    Spec(
        inputs={
            "paper_directory": "str",
            "paper_hashes": "any",
        },
        outputs="bool",
        effect="read-io",
        arg_modes=("args", "row_args"),
    ),
    note="Flag a recorded snapshot whose copied files are not on disk.",
)
def paper_snapshot_missing(
    paper_directory: str = "_data/paper",
    paper_hashes: Any = None,
) -> bool:
    """True when any required or recorded paper copy is absent.

    Changed files are not flagged: ``assert_paper_snapshot`` reports those.
    """
    dest = STUDY_ROOT / clean_str(paper_directory, "_data/paper")
    names = {name for _, name in PAPER_COPIES}
    if isinstance(paper_hashes, dict):
        names |= {str(name) for name in paper_hashes if name != "study_emd.py"}
    return any(not (dest / name).is_file() for name in names)


def _question_text(turn_text: str, section_index: int) -> str:
    sentences = _SENTENCE_END.split(turn_text.strip())
    pat = _PATTERNS[section_index]
    for i, sentence in enumerate(sentences):
        if pat.search(sentence):
            return " ".join(sentences[i:]).strip()
    return turn_text.strip()


def segment_interview(turns: Iterable[dict], max_skip: int = 2) -> List[dict]:
    current = -1
    out: List[dict] = []
    for turn in turns:
        role, text, idx = turn["role"], turn["text"] or "", int(turn["idx"])
        if role == "assistant" and idx > 1:
            for k in range(current + 1, min(current + 1 + max_skip, len(SECTIONS))):
                if _PATTERNS[k].search(text):
                    current = k
                    out.append({
                        "section": SECTIONS[k][0],
                        "question": _question_text(text, k),
                        "answers": [],
                        "first_turn": idx,
                        "last_turn": idx,
                    })
                    break
        elif role == "user" and current >= 0:
            out[-1]["answers"].append(text)
            out[-1]["last_turn"] = idx
    return out


def _split_answers(answers: List[str], budget: int) -> List[List[str]]:
    pieces, cur, size = [], [], 0
    for answer in answers:
        answer = answer.strip()
        if not answer:
            continue
        if cur and size + len(answer) + 1 > budget:
            pieces.append(cur)
            cur, size = [], 0
        while len(answer) > budget:
            cut = answer.rfind(" ", 0, budget)
            cut = cut if cut > budget // 2 else budget
            pieces.append([answer[:cut].rstrip()])
            answer = answer[cut:].lstrip()
        cur.append(answer)
        size += len(answer) + 1
    if cur:
        pieces.append(cur)
    return pieces


def load_interviews(
    path: Path,
    countries: Optional[Sequence[str]] = None,
    languages: Optional[Sequence[str]] = None,
) -> pd.DataFrame:
    import pyarrow.parquet as pq

    columns = ["id", "country", "language", "turns", "content_warnings"]
    pf = pq.ParquetFile(path)
    parts = []
    for i in range(pf.num_row_groups):
        table = pf.read_row_group(i, columns=columns)
        frame = table.to_pandas()
        if countries:
            frame = frame[frame["country"].isin(list(countries))]
        if languages:
            frame = frame[frame["language"].isin(list(languages))]
        if len(frame):
            parts.append(frame)
    if not parts:
        return pd.DataFrame(columns=columns)
    return pd.concat(parts, ignore_index=True)


def sample_interviews(df: pd.DataFrame, per_country: Optional[int], seed: int = 42) -> pd.DataFrame:
    if not per_country:
        return df.reset_index(drop=True)
    parts = [
        group.sample(n=min(int(per_country), len(group)), random_state=seed)
        for _, group in df.groupby("country", sort=True)
    ]
    return pd.concat(parts, ignore_index=True) if parts else df.iloc[0:0]


def build_units(
    interviews: pd.DataFrame,
    min_answer_words: int = 3,
    include_question: bool = True,
    max_chars: int = 8000,
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for record in interviews.itertuples(index=False):
        segs = segment_interview(record.turns)
        found = {s["section"] for s in segs}
        short_skips = 0
        warnings = getattr(record, "content_warnings", None)
        warnings = [] if warnings is None else list(warnings)
        warning_text = "|".join(str(w) for w in warnings)
        pending: List[Dict[str, Any]] = []
        for seg in segs:
            words = sum(len(a.split()) for a in seg["answers"])
            if words < min_answer_words:
                short_skips += 1
                continue
            prefix = f"Question: {seg['question']}\nAnswer: " if include_question else ""
            budget = max(200, int(max_chars) - len(prefix))
            for part, piece in enumerate(_split_answers(seg["answers"], budget)):
                answer = "\n".join(piece)
                pending.append({
                    "unit_id": f"{record.id}::{seg['section']}::{part}",
                    "chunk_id": f"{record.id}::{seg['section']}::{part}",
                    "interview_id": record.id,
                    "doc_id": record.id,
                    "country": record.country,
                    "language": record.language,
                    "section": seg["section"],
                    "section_label": SECTIONS[SECTION_KEYS.index(seg["section"])][1],
                    "question": seg["question"],
                    "answer": answer,
                    "answer_words": len(answer.split()),
                    "text": prefix + answer,
                    "content_warnings": warning_text,
                    "chunk_index": len(pending),
                    "word_count": len((prefix + answer).split()),
                    "filename": "transcripts.parquet",
                    "Name": str(record.id),
                })
        for row in pending:
            row["interview_n_sections"] = len(found)
            row["interview_short_skips"] = short_skips
            row["interview_sections"] = "|".join(k for k in SECTION_KEYS if k in found)
            rows.append(row)
    return rows


@candidate(
    "segment_interview_source",
    Spec(
        inputs={
            "filename": "str",
            "root": "str",
            "countries": "any",
            "languages": "any",
            "min_answer_words": "int",
            "sample_per_country": "int",
            "sample_seed": "int",
            "include_question": "bool",
            "chunk_char_cap": "int",
        },
        outputs="any",
        effect="read-io",
        arg_modes=("args", "row_args"),
    ),
    note="Read local transcripts and return section units for explode.",
)
def segment_interview_source(
    filename: str = "transcripts.parquet",
    root: str = "files",
    countries: Any = None,
    languages: Any = None,
    min_answer_words: int = 3,
    sample_per_country: int = 0,
    sample_seed: int = 42,
    include_question: bool = True,
    chunk_char_cap: int = 8000,
) -> List[Dict[str, Any]]:
    path = _local_file(filename, root)
    if not path.is_file():
        raise FileNotFoundError(f"Interview release missing: {path}")
    frame = load_interviews(path, as_list(countries), as_list(languages))
    frame = sample_interviews(frame, int(sample_per_country or 0), int(sample_seed or 42))
    return build_units(
        frame,
        min_answer_words=int(min_answer_words or 3),
        include_question=flag(include_question) if not isinstance(include_question, bool) else include_question,
        max_chars=int(chunk_char_cap or 8000),
    )


@candidate(
    "coverage_from_chunks",
    Spec(
        inputs={
            "interview_ids": "sequence",
            "sections": "sequence",
            "short_skips": "sequence",
            "n_sections": "sequence",
            "content_warnings": "sequence",
            "interview_sections": "sequence",
        },
        outputs={
            "n_interviews": "int",
            "n_chunks": "int",
            "mean_sections_found": "float",
            "n_short_skips": "int",
            "n_content_warning_interviews": "int",
            "section_found_rates": "any",
        },
        effect="pure",
        arg_modes=("args", "column_args"),
    ),
    note="Question-agnostic coverage of the nine guide sections.",
)
def coverage_from_chunks(
    interview_ids: Sequence[Any],
    sections: Sequence[Any],
    short_skips: Sequence[Any],
    n_sections: Sequence[Any],
    content_warnings: Sequence[Any],
    interview_sections: Sequence[Any] = (),
) -> Dict[str, Any]:
    ids = list(interview_ids)
    found_col = list(interview_sections)
    if len(found_col) != len(ids):
        found_col = [""] * len(ids)
    frame = pd.DataFrame({
        "interview_id": ids,
        "section": list(sections),
        "short_skips": list(short_skips),
        "n_sections": list(n_sections),
        "content_warnings": list(content_warnings),
        "interview_sections": found_col,
    })
    n_chunks = int(len(frame))
    interviews = frame.drop_duplicates("interview_id")
    n_interviews = int(len(interviews))
    found_sets = []
    for rec in interviews.itertuples(index=False):
        text = str(getattr(rec, "interview_sections", "") or "")
        if text:
            found_sets.append(set(k for k in text.split("|") if k))
        else:
            found_sets.append(set(frame.loc[frame["interview_id"] == rec.interview_id, "section"].astype(str)))
    rates = {
        key: float(sum(1 for found in found_sets if key in found) / n_interviews) if n_interviews else 0.0
        for key in SECTION_KEYS
    }
    warn = interviews["content_warnings"].fillna("").astype(str)
    return {
        "n_interviews": n_interviews,
        "n_chunks": n_chunks,
        "mean_sections_found": float(pd.to_numeric(interviews["n_sections"], errors="coerce").mean() or 0.0),
        "n_short_skips": int(pd.to_numeric(interviews["short_skips"], errors="coerce").fillna(0).sum()),
        "n_content_warning_interviews": int((warn.str.len() > 0).sum()),
        "section_found_rates": rates,
    }
