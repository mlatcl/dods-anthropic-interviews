---
layout: referia
permalink: /08_sample/
# =============================================================================
# Anthropic interviews — 08 draw the hand-validation sample
# =============================================================================

referia_config_version: 2
title: "Draw the validation sample"
description: >
  Access. Draw a random sample of interviews, and write one row per
  extracted link with the interview text the coder reads in 08_validate.
date: 2026-12-27
seq: 78

inherit:
  directory: .
  filename: 07_linked.md
  along: output
  ignore:
    - input
    - cache
    - viewer
    - filters
    - sort
    - display

display:
  layout: side_by_side

parameters:
  type: yaml
  directory: _data/08_sample
  filename: parameters.yml
  index: index
  select: anthropic-interviews-v1

# One corpus row to hang the sheet on.
input:
  type: yaml
  filename: coverage.yml
  directory: _data/corpus
  index: Name
  select: corpus

# Read-only: the links to sample from.
links:
  type: parquet
  filename: links.parquet
  directory: _data/corpus
  index: link_id

# Read-only: every interview, including those with no extracted link.
chunks:
  type: yaml
  filename: chunks.yml
  directory: _data/corpus
  index: unit_id

# The sheet is built once for the corpus; Save explodes it. Holds interview
# text, so it stays local (*.parquet is ignored).
cache:
  type: parquet
  filename: _sheet_cache.parquet
  directory: _data/08_sample
  index: Name
  strict_columns: false
  columns:
    - sheet
    - n_sampled

output:
  type: parquet
  filename: validation_sheet.parquet
  directory: _data/corpus
  index: link_id
  strict_columns: false
  explode:
    field: sheet
    index: link_id
  columns:
    - link_id
    - interview_id
    - benefit
    - concern
    - link_type
    - relationship
    - response
    - response_type
    - basis
    - evidence
    - evidence_status
    - position
    - interview_text

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Links from `07_linked` and interview sections from
      `chunks.yml`. Draws `validation_sample` interviews at random from all
      interviews, using `validation_seed`. Interviews with no extracted link
      have nothing to judge, so they get no row.

      **Assess.** None. The coding is in `08_validate`.

      **Address.** None. Interview text stays local.

      A larger `validation_sample` keeps the interviews already drawn and
      adds more. Changing `validation_seed` draws a different sample.

execute:
  - _sheet

review:
  - type: PopulateButton
    field: _sheet
    args:
      grain: corpus
      description: Draw the sample
      target: n_sampled
      compute:
        function: build_validation_sheet
        field:
          - sheet
          - n_sampled
        refresh: true
        row_args:
          validation_sample: validation_sample
          validation_seed: validation_seed
        store_args:
          link_ids: {store: links, column: link_id}
          link_interview_ids: {store: links, column: interview_id}
          benefit: {store: links, column: benefit}
          concern: {store: links, column: concern}
          link_type: {store: links, column: link_type}
          relationship: {store: links, column: relationship}
          response: {store: links, column: response}
          response_type: {store: links, column: response_type}
          basis: {store: links, column: basis}
          evidence: {store: links, column: evidence}
          evidence_status: {store: links, column: evidence_status}
          interview_ids: {store: chunks, column: interview_id}
          section_labels: {store: chunks, column: section_label}
          questions: {store: chunks, column: question}
          answers: {store: chunks, column: answer}

  - type: SaveButton

---

# Draw the validation sample

One row per extracted link from a random sample of interviews. Interview text
stays local.
