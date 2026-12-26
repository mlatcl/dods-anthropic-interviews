---
layout: referia
permalink: /04_compare/
# =============================================================================
# Anthropic interviews — 04 cluster and lens shares vs reports
# =============================================================================

referia_config_version: 2
title: "Compare cluster and lens shares"
description: >
  Address. Interview cluster and lens shares against AI and non-AI reports,
  using frozen paper cluster ids.
date: 2026-12-26
seq: 40

inherit:
  directory: .
  filename: 03_place.md
  along: output
  ignore:
    - viewer
    - cache
    - filters
    - sort
    - display

display:
  layout: side_by_side

parameters:
  type: yaml
  directory: _data/04_compare
  filename: parameters.yml
  index: index
  select: anthropic-interviews-v1

paper_codebook:
  type: parquet
  filename: codebook.parquet
  directory: _data/paper
  index: Name

paper_lenses:
  type: yaml
  filename: lenses.yml
  directory: _data/paper
  index: Name

paper_shared:
  type: yaml
  filename: shared_structure.yml
  directory: _data/paper
  index: Name

output:
  type: yaml
  filename: compare.yml
  directory: _data/corpus
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - concern_cluster_table
    - benefit_cluster_table
    - concern_lens_table
    - benefit_lens_table
    - crosscut_table

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Placed interview phrases and frozen paper codebook,
      lenses, and shared-structure sidecars.

      **Assess.** None beyond share tables.

      **Address.** Cluster and lens shares versus AI and non-AI reports,
      including the cross-cutting share.

execute:
  - _compare

review:
  - type: PopulateButton
    field: _compare
    args:
      grain: corpus
      description: Compare shares
      target: concern_cluster_table
      compute:
        function: compare_cluster_lens_shares
        field:
          - concern_cluster_table
          - benefit_cluster_table
          - concern_lens_table
          - benefit_lens_table
          - crosscut_table
        refresh: true
        column_args:
          interview_cluster_ids: cluster_id
          interview_kinds: kind
        row_args:
          ai_label: ai_label
          primary_k: primary_k
        store_args:
          paper_cluster_ids:
            store: paper_codebook
            column: cluster_ids
          paper_kinds:
            store: paper_codebook
            column: kinds
          paper_technologies:
            store: paper_codebook
            column: technologies
          concern_labels:
            store: paper_codebook
            column: concern_labels
          benefit_labels:
            store: paper_codebook
            column: benefit_labels
          concern_soft_weights:
            store: paper_lenses
            column: concern_soft_weights
          benefit_soft_weights:
            store: paper_lenses
            column: benefit_soft_weights
          concern_lens_names:
            store: paper_lenses
            column: concern_lens_names
          benefit_lens_names:
            store: paper_lenses
            column: benefit_lens_names
          concern_cross_cutting:
            store: paper_shared
            column: concern_shared

  - type: SaveButton

---

# Compare cluster and lens shares

Interview shares against AI and non-AI reports on frozen paper themes.
