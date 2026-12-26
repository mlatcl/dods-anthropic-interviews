---
layout: referia
permalink: /06_quotes/
# =============================================================================
# Anthropic interviews — 06 candidate quotes (local only)
# =============================================================================

referia_config_version: 2
title: "Candidate quotes and far-from-report groups"
description: >
  Address. Pick typical answers per frozen cluster. Quote text stays local.
  Cite participants by interview ID only.
date: 2026-12-26
seq: 60

inherit:
  directory: .
  filename: 05_distance.md
  along: input
  ignore:
    - viewer
    - filters
    - sort
    - display

display:
  layout: side_by_side

parameters:
  type: yaml
  directory: _data/06_quotes
  filename: parameters.yml
  index: index
  select: anthropic-interviews-v1

paper_codebook:
  type: parquet
  filename: codebook.parquet
  directory: _data/paper
  index: Name

output:
  type: yaml
  filename: quotes.yml
  directory: _data/corpus
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - concern_quotes
    - benefit_quotes
    - far_groups
    - n_quotes

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Placed phrases with local answer text.

      **Assess.** Far-from-report counts use stored best similarity.
      Interview and report phrases are not mixed into one k-means.

      **Address.** Candidate quotes per frozen cluster. Content-warned
      interviews are excluded from quote picking. Quote packs stay local.

execute:
  - _quotes

review:
  - type: PopulateButton
    field: _quotes
    args:
      grain: corpus
      description: Pick quotes
      target: n_quotes
      compute:
        function: pick_interview_quotes
        field:
          - concern_quotes
          - benefit_quotes
          - far_groups
          - n_quotes
        refresh: true
        column_args:
          phrase_ids: phrase_id
          phrases: phrase
          kinds: kind
          cluster_ids: cluster_id
          similarities: similarity
          best_similarities: best_similarity
          interview_ids: interview_id
          unit_ids: unit_id
          content_warnings: content_warnings
          answers: answer
          questions: question
        row_args:
          far_threshold: far_threshold
          far_quantile: far_quantile
          quotes_per_cluster: quotes_per_cluster
          quotes_exclude_warnings: quotes_exclude_warnings
          quote_max_words: quote_max_words
          far_n_groups: far_n_groups
          kmeans_seed: kmeans_seed
        store_args:
          concern_labels:
            store: paper_codebook
            column: concern_labels
          benefit_labels:
            store: paper_codebook
            column: benefit_labels

  - type: SaveButton

---

# Candidate quotes and far-from-report groups

Quote text stays local. Cite by interview ID only.
