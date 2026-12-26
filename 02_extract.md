---
layout: referia
permalink: /02_extract/
# =============================================================================
# Anthropic interviews — 02 extract concern and benefit phrases
# =============================================================================

referia_config_version: 2
title: "Extract concern and benefit phrases"
description: >
  Address extract. Paper prompt A, temperature 0, char cap 8000, tech-word
  filter, then the interview product-name filter.
date: 2026-12-26
seq: 20

inherit:
  directory: .
  filename: 01_coverage.md
  along: input
  ignore:
    - viewer
    - cache
    - filters
    - sort
    - display

display:
  layout: inline_list
  detail_fields:
    - concern_phrases
    - benefit_phrases
  list_page_size: 25
  list_paging: append
  detail_max_items: 40
  detail_text_chars: 200

parameters:
  type: yaml
  directory: _data/02_extract
  filename: parameters.yml
  index: index
  select: anthropic-interviews-v1

cache:
  type: parquet
  filename: _extract_cache.parquet
  directory: _data/02_extract
  index: unit_id
  strict_columns: false
  columns:
    - refresh_concern
    - refresh_benefit

output:
  type: parquet
  filename: extracts.parquet
  directory: _data/corpus
  index: unit_id
  strict_columns: false
  columns:
    - concern_payload
    - concern_phrases
    - benefit_payload
    - benefit_phrases
    - n_concerns
    - has_concerns
    - n_benefits
    - has_benefits
    - extract_notes

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Section units inherited from `01_coverage` along input
      (`chunks.yml`).

      **Assess.** Tech-word filter, then product-name filter (Claude,
      ChatGPT, Anthropic, …).

      **Address.** Two LLM passes with the snapshotted paper settings.

execute:
  - _extract_concern
  - _extract_benefit

review:
  - type: PopulateButton
    field: _extract_concern
    args:
      description: Extract concerns
      all: true
      once: true
      refresh_if: refresh_concern
      batch: 50
      concurrency: 8
      target: concern_payload
      compute: &concern_compute
        function: llm_extract_interview
        field:
          - concern_payload
          - concern_phrases
          - n_concerns
          - has_concerns
        refresh: true
        row_args:
          text: text
          chunk_id: unit_id
          doc_id: doc_id
          filename: filename
          prompt_variant: prompt_variant
          prompt_A_current: concern_prompt_A_current
          prompt_B_broader: concern_prompt_B_broader
          prompt_C_no_decon: concern_prompt_C_no_decon
          model: extract_model
          temperature: extract_temperature
          min_words: extract_min_words
          max_words: extract_max_words
          max_items: max_items
          sentinel_concern: extract_sentinel_concern
          tech_words: tech_words
          product_words: product_words
          char_cap: extraction_text_char_cap
        args:
          kinds:
            - concern

  - type: Checkbox
    field: refresh_concern
    args:
      description: Refresh concern

  - type: PopulateButton
    field: _extract_benefit
    args:
      description: Extract benefits
      all: true
      once: true
      refresh_if: refresh_benefit
      batch: 50
      concurrency: 8
      target: benefit_payload
      compute: &benefit_compute
        function: llm_extract_interview
        field:
          - benefit_payload
          - benefit_phrases
          - n_benefits
          - has_benefits
        refresh: true
        row_args:
          text: text
          chunk_id: unit_id
          doc_id: doc_id
          filename: filename
          prompt_variant: prompt_variant
          prompt_A_current: benefit_prompt_A_current
          prompt_B_broader: benefit_prompt_B_broader
          prompt_C_no_decon: benefit_prompt_C_no_decon
          model: extract_model
          temperature: extract_temperature
          min_words: extract_min_words
          max_words: extract_max_words
          max_items: max_items
          sentinel_benefit: extract_sentinel_benefit
          tech_words: tech_words
          product_words: product_words
          char_cap: extraction_text_char_cap
        args:
          kinds:
            - benefit

  - type: Checkbox
    field: refresh_benefit
    args:
      description: Refresh benefit

  - type: SaveButton

---

# Extract concern and benefit phrases

Paper extract settings, plus the interview product-name filter.
