---
layout: referia
permalink: /07_linked/
# =============================================================================
# Anthropic interviews — 07 linked benefit–concern evaluations
# =============================================================================

referia_config_version: 2
title: "Linked benefit and concern evaluations"
description: >
  Address. One linked-evaluation call per interview, with evidence checked
  against the participant's words. Nothing is reportable until 08_validate.
date: 2026-12-27
seq: 70

inherit:
  directory: .
  filename: 06_quotes.md
  along: output
  ignore:
    - input
    - viewer
    - filters
    - sort
    - display

display:
  layout: inline_list
  list_page_size: 20

parameters:
  type: yaml
  directory: _data/07_linked
  filename: parameters.yml
  index: index
  select: anthropic-interviews-v1

# Interview grain: pack each interview's section lists from chunks.yml.
input:
  type: series
  index: interview_id
  columns:
    - interview_id
    - question
    - answer
    - section
  specifications:
    type: yaml
    filename: chunks.yml
    directory: _data/corpus
    index: unit_id

# Linked writes links on the interview row; Save explodes them.
cache:
  type: yaml
  filename: _linked_cache.yml
  directory: _data/07_linked
  index: interview_id
  strict_columns: false
  columns:
    - links
    - n_links
    - n_verified
    - n_prompt_examples
    - refresh_linked

output:
  type: parquet
  filename: links.parquet
  directory: _data/corpus
  index: link_id
  strict_columns: false
  explode:
    field: links
    index: link_id
    inherit:
      - interview_id
      - n_links
      - n_verified
      - n_prompt_examples
  columns:
    - link_id
    - interview_id
    - item_id
    - benefit
    - concern
    - link_type
    - relationship
    - response
    - response_type
    - basis
    - evidence
    - evidence_status
    - tech_word
    - n_links
    - n_verified
    - n_prompt_examples

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Interview section lists packed from `chunks.yml`.

      **Assess.** Evidence quotes must appear in the participant's answers.

      `n_prompt_examples` counts links whose benefit or concern exactly
      matches an example in the prompt. They are kept.

      **Address.** Linked evaluations are interview-only. Hold reporting
      until `08_validate` has a coded sheet.

execute:
  - _linked

review:
  - type: PopulateButton
    field: _linked
    args:
      description: Extract linked evaluations
      all: true
      once: true
      refresh_if: refresh_linked
      skip_empty: answer
      batch: 20
      concurrency: 4
      target: n_links
      compute:
        function: extract_linked_evaluations
        field:
          - links
          - n_links
          - n_verified
          - n_prompt_examples
        refresh: true
        row_args:
          interview_id: interview_id
          questions: question
          answers: answer
          sections: section
          linked_model: linked_model
          linked_temperature: linked_temperature
          linked_max_chars: linked_max_chars

  - type: Checkbox
    field: refresh_linked
    args:
      description: Refresh linked

  - type: SaveButton

---

# Linked benefit and concern evaluations

Interview-only linked evaluations. Evidence is checked against answers.
