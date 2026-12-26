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
date: 2026-12-26
seq: 70

inherit:
  directory: .
  filename: 06_quotes.md
  along: output
  ignore:
    - viewer
    - filters
    - sort
    - display

display:
  layout: side_by_side

parameters:
  type: yaml
  directory: _data/07_linked
  filename: parameters.yml
  index: index
  select: anthropic-interviews-v1

chunks:
  type: yaml
  filename: chunks.yml
  directory: _data/corpus
  index: unit_id

# Linked writes links on the inherited corpus row; Save explodes them.
cache:
  type: yaml
  filename: _linked_cache.yml
  directory: _data/07_linked
  index: Name
  strict_columns: false
  columns:
    - links
    - n_links
    - n_verified

output:
  type: parquet
  filename: links.parquet
  directory: _data/corpus
  index: link_id
  strict_columns: false
  explode:
    field: links
    index: link_id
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

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Interview section text from the `chunks` sidecar.

      **Assess.** Evidence quotes must appear in the participant's answers.

      **Address.** Linked evaluations are interview-only. Hold reporting
      until `08_validate` has a coded sheet.

execute:
  - _linked

review:
  - type: PopulateButton
    field: _linked
    args:
      grain: corpus
      description: Extract linked evaluations
      target: n_links
      compute:
        function: extract_linked_evaluations
        field:
          - links
          - n_links
          - n_verified
        refresh: true
        row_args:
          linked_model: linked_model
          linked_temperature: linked_temperature
          linked_max_chars: linked_max_chars
        store_args:
          interview_ids:
            store: chunks
            column: interview_id
          questions:
            store: chunks
            column: question
          answers:
            store: chunks
            column: answer
          sections:
            store: chunks
            column: section

  - type: SaveButton

---

# Linked benefit and concern evaluations

Interview-only linked evaluations. Evidence is checked against answers.
