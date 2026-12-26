---
layout: referia
permalink: /05_distance/
# =============================================================================
# Anthropic interviews — 05 pseudo-document EMD / MDS
# =============================================================================

referia_config_version: 2
title: "Interview pseudo-documents on the report map"
description: >
  Address. Group interviews into pseudo-documents and project them onto the
  frozen report EMD/MDS map.
date: 2026-12-26
seq: 50

inherit:
  directory: .
  filename: 04_compare.md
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
  directory: _data/05_distance
  filename: parameters.yml
  index: index
  select: anthropic-interviews-v1

paper_codebook:
  type: parquet
  filename: codebook.parquet
  directory: _data/paper
  index: Name

paper_distance:
  type: yaml
  filename: document_distance.yml
  directory: _data/paper
  index: Name

output:
  type: yaml
  filename: interview_distance.yml
  directory: _data/corpus
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - pseudo_docs
    - concern_points
    - benefit_points
    - distance_summary
    - emd_check

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Placed phrases restored along the parent input grain.
      Frozen paper codebook and distance stores as sidecars.

      **Assess.** EMD geometry of interview pseudo-documents against
      report documents.

      **Address.** Interview groups on the report MDS map without moving
      the report embedding.

execute:
  - _distance

review:
  - type: PopulateButton
    field: _distance
    args:
      grain: corpus
      description: Distance map
      target: concern_points
      compute:
        function: interview_document_distance
        field:
          - pseudo_docs
          - concern_points
          - benefit_points
          - distance_summary
          - emd_check
        refresh: true
        column_args:
          interview_ids: interview_id
          interview_countries: country
          interview_cluster_ids: cluster_id
          interview_kinds: kind
        row_args:
          pseudo_doc_size: pseudo_doc_size
          min_phrases_per_doc: min_phrases_per_doc
          n_perm: n_perm
          distance_seed: distance_seed
          ai_label: ai_label
          primary_k: primary_k
        store_args:
          paper_doc_ids:
            store: paper_codebook
            column: doc_ids
          paper_technologies:
            store: paper_codebook
            column: technologies
          paper_cluster_ids:
            store: paper_codebook
            column: cluster_ids
          paper_kinds:
            store: paper_codebook
            column: kinds
          concern_centroids:
            store: paper_codebook
            column: concern_centroids
          benefit_centroids:
            store: paper_codebook
            column: benefit_centroids
          paper_concern_emd:
            store: paper_distance
            column: concern_emd_matrix
            default: []

  - type: SaveButton

---

# Interview pseudo-documents on the report map

EMD/MDS of interview groups against frozen report distances.
