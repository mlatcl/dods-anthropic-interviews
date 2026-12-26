---
layout: referia
permalink: /03_place/
# =============================================================================
# Anthropic interviews — 03 place phrases on frozen paper clusters and lenses
# =============================================================================

referia_config_version: 2
title: "Place phrases on frozen paper themes"
description: >
  Address. Assign each interview phrase to a frozen paper cluster of the
  same kind, using k-means on rebuilt member means. No re-clustering.
date: 2026-12-26
seq: 30

inherit:
  directory: .
  filename: 02_embed.md
  along: output
  ignore:
    - viewer
    - cache
    - compute
    - filters
    - sort
    - display

display:
  layout: inline_list
  list_page_size: 25
  list_paging: append

parameters:
  type: yaml
  directory: _data/03_place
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

paper_phrases:
  type: parquet
  filename: phrases.parquet
  directory: _data/paper
  index: phrase_id

paper_snapshot:
  type: yaml
  filename: paper_snapshot.yml
  directory: _data/corpus
  index: Name

output:
  type: parquet
  filename: placed_phrases.parquet
  directory: _data/corpus
  index: phrase_id
  strict_columns: false
  columns:
    - cluster_id
    - similarity
    - best_similarity
    - second_similarity
    - lens_id
    - place_rule_used
    - snapshot_ok
    - place_back_n
    - place_back_agreement
    - place_back_ok
    - far_threshold

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Interview phrase embeddings from `02_embed`. Frozen
      paper codebook, lenses, phrases, and snapshot hashes as sidecars.

      **Assess.** Place-back: every snapshotted report phrase should
      recover its stored cluster id. `03_place` refuses to run if
      snapshot hashes no longer match `_data/paper/`.

      **Address.** k-means assignment onto rebuilt paper member means.
      Cosine similarity to the assigned centre ranks quotes.

execute:
  - _assert_snapshot
  - _place
  - _place_back

review:
  - type: PopulateButton
    field: _assert_snapshot
    args:
      description: Check snapshot hashes
      target: snapshot_ok
      compute:
        function: assert_paper_snapshot
        field: snapshot_ok
        refresh: true
        row_args:
          paper_directory: paper_directory
        store_args:
          paper_hashes:
            store: paper_snapshot
            column: paper_hashes

  - type: PopulateButton
    field: _place
    args:
      description: Place
      all: true
      target: cluster_id
      compute:
        function: place_interview_phrase
        field:
          - cluster_id
          - similarity
          - best_similarity
          - second_similarity
          - lens_id
          - place_rule_used
        refresh: true
        row_args:
          embedding: embedding
          kind: kind
          place_rule: place_rule
        store_args:
          concern_centroids:
            store: paper_codebook
            column: concern_centroids
          benefit_centroids:
            store: paper_codebook
            column: benefit_centroids
          concern_soft_weights:
            store: paper_lenses
            column: concern_soft_weights
          benefit_soft_weights:
            store: paper_lenses
            column: benefit_soft_weights
          paper_embeddings:
            store: paper_phrases
            column: embedding
          paper_kinds:
            store: paper_phrases
            column: kind
          paper_cluster_ids:
            store: paper_codebook
            column: cluster_ids

  - type: PopulateButton
    field: _place_back
    args:
      grain: corpus
      description: Place-back report phrases
      target: place_back_ok
      compute:
        function: place_back_report_phrases
        field:
          - place_back_n
          - place_back_agreement
          - place_back_ok
          - far_threshold
        refresh: true
        row_args:
          far_quantile: far_quantile
        store_args:
          paper_embeddings:
            store: paper_phrases
            column: embedding
          paper_kinds:
            store: paper_phrases
            column: kind
          paper_cluster_ids:
            store: paper_codebook
            column: cluster_ids
          paper_codebook_kinds:
            store: paper_codebook
            column: kinds
          concern_centroids:
            store: paper_codebook
            column: concern_centroids
          benefit_centroids:
            store: paper_codebook
            column: benefit_centroids

  - type: SaveButton

---

# Place phrases on frozen paper themes

Assign interview phrases to frozen paper clusters and lenses. Do not
re-cluster.
