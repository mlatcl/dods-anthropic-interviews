---
layout: referia
permalink: /01_chunk/
# =============================================================================
# Anthropic interviews — 01 segment interviews into question sections
# =============================================================================
#
# Stores
# ------
#   inherit       00_themes.md along input
#   parameters    _data/01_chunk/parameters.yml
#   output        _data/corpus/chunks.yml  (section grain)
# =============================================================================

referia_config_version: 2
title: "Interview sections — segment and explode"
description: >
  Access. Inherit the recorded interview release, split each UK English
  interview into the nine guide sections, and explode to one unit per section.
date: 2026-12-26
seq: 10

inherit:
  directory: .
  filename: 00_themes.md
  along: input
  ignore:
    - viewer
    - cache
    - compute
    - filters
    - sort
    - display

display:
  layout: inline_list
  detail_field: units
  list_page_size: 5
  detail_max_items: 20
  detail_text_chars: 280

parameters:
  type: yaml
  directory: _data/01_chunk
  filename: parameters.yml
  index: index
  select: anthropic-interviews-v1

# Segment writes units on the inherited source row; Save explodes them.
cache:
  type: yaml
  filename: _chunk_cache.yml.gz
  directory: _data/01_chunk
  index: Name
  compress: gzip
  strict_columns: false
  columns:
    - units

output:
  type: yaml
  filename: chunks.yml
  directory: _data/corpus
  index: unit_id
  strict_columns: false
  explode:
    field: units
    inherit:
      - Name
      - filename
  columns:
    - unit_id
    - chunk_id
    - interview_id
    - doc_id
    - country
    - language
    - section
    - section_label
    - question
    - answer
    - answer_words
    - text
    - content_warnings
    - chunk_index
    - word_count
    - filename
    - Name
    - interview_n_sections
    - interview_short_skips
    - interview_sections

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Read `files/transcripts.parquet`, keep GB / English
      interviews, split long answers to `chunk_char_cap` (8000), and
      **Save** explodes `_data/corpus/chunks.yml`.

      **Assess.** Coverage of the nine guide sections is `01_coverage`.

      **Address.** None.

      Extractor input is `Question: …` / `Answer: …`. That differs from
      the paper's third-person report paragraphs.

execute:
  - _segment

review:
  - type: PopulateButton
    field: _segment
    args:
      description: Segment
      target: units
      compute:
        function: segment_interview_source
        field: units
        refresh: true
        row_args:
          filename: filename
          root: root
          countries: countries
          languages: languages
          min_answer_words: min_answer_words
          sample_per_country: sample_per_country
          sample_seed: sample_seed
          include_question: include_question
          chunk_char_cap: chunk_char_cap

  - type: SaveButton

---

# Interview sections — segment and explode

Access. Segment each interview into guide sections and explode
`_data/corpus/chunks.yml`.
