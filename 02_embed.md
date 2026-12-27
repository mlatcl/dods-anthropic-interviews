---
layout: referia
permalink: /02_embed/
# =============================================================================
# Anthropic interviews — 02 embed and explode phrases
# =============================================================================

referia_config_version: 2
title: "Embed phrases and explode corpus"
description: >
  Address embed. text-embedding-3-large, L2-normalise, explode
  phrases.parquet for placement on frozen paper clusters.
date: 2026-12-26
seq: 25

inherit:
  directory: .
  filename: 02_extract.md
  ignore:
    - viewer
    - cache
    - filters
    - sort
    - display

display:
  layout: inline_list
  detail_field: extraction_phrases
  list_page_size: 25
  list_paging: append

parameters:
  type: yaml
  directory: _data/02_embed
  filename: parameters.yml
  index: index
  select: anthropic-interviews-v1

cache:
  type: parquet
  filename: _embed_cache.parquet
  directory: _data/02_embed
  index: unit_id
  strict_columns: false
  omit_columns:
    - extraction_phrases
  columns:
    - embedded_phrases
    - embed_notes
    - refresh_embed

output:
  type: parquet
  filename: phrases.parquet
  directory: _data/corpus
  index: phrase_id
  strict_columns: false
  explode:
    field: embedded_phrases
    index: phrase_id
    drop_incomplete: true
    inherit:
      - unit_id
      - doc_id
      - Name
      - filename
      - interview_id
      - country
      - language
      - section
      - question
      - answer
      - content_warnings
  columns:
    - phrase_id
    - phrase
    - kind
    - embedding
    - chunk_id
    - quote
    - quote_support
    - verified
    - unit_id
    - doc_id
    - Name
    - filename
    - interview_id
    - country
    - language
    - section
    - question
    - answer
    - content_warnings

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Extracted phrases from `02_extract`.

      **Assess.** Embeddings must be present before explode.

      **Address.** Same embedding model as the paper run.

compute:
  - function: merge_phrase_lists
    field: extraction_phrases
    refresh: true
    row_args:
      concern_phrases: concern_phrases
      benefit_phrases: benefit_phrases
  - function: check_embed_out_of_date
    field: refresh_embed
    refresh: true
    row_args:
      extraction_phrases: extraction_phrases
      embedded_phrases: embedded_phrases

execute:
  - _embed

review:
  - type: PopulateButton
    field: _embed
    args:
      description: Embed
      all: true
      once: true
      refresh_if: refresh_embed
      skip_empty: extraction_phrases
      filled_key: embedding
      batch: 200
      # Each unit call is ~2k tokens. Eight concurrent callers saturate the
      # text-embedding-3-large 1M TPM cap; retry then waits the window out.
      concurrency: 4
      target: embedded_phrases
      compute:
        function: llm_embed_extraction_phrases
        field: embedded_phrases
        refresh: true
        # Prefetch default is four threads of 256-text batches; with populate
        # concurrency that burst saturates the 1M TPM cap. One worker paces
        # the unique-text prefetch; retries then wait out remaining 429s.
        args:
          workers: 1
          batch_size: 100
        row_args:
          extraction_phrases: extraction_phrases
          model: embedding_model
          l2_normalise: l2_normalise
        column_args:
          prefetch_concern: concern_phrases
          prefetch_benefit: benefit_phrases

  - type: Checkbox
    field: refresh_embed
    args:
      description: Refresh embed

  - type: SaveButton

---

# Embed phrases and explode corpus

Embed interview phrases in the paper embedding space and explode
`phrases.parquet`.
