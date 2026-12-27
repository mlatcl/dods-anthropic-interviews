---
layout: referia
permalink: /08_validate/
# =============================================================================
# Anthropic interviews — 08 hand-validate linked evaluations
# =============================================================================

referia_config_version: 2
title: "Validate linked evaluations"
description: >
  Address review. Code whether each linked evaluation is real. Precision
  and recall stay empty until the sheet is coded. Quote text stays local.
date: 2026-12-26
seq: 80

inherit:
  directory: .
  filename: 07_linked.md
  along: output
  ignore:
    - cache
    - viewer
    - filters
    - sort
    - display

display:
  layout: inline_list
  list_page_size: 20

parameters:
  type: yaml
  directory: _data/08_validate
  filename: parameters.yml
  index: index
  select: anthropic-interviews-v1

cache:
  type: yaml
  filename: _validation_cache.yml
  directory: _data/08_validate
  index: link_id
  strict_columns: false
  columns:
    - link_is_real
    - link_notes
    - n_missed_links

output:
  type: yaml
  filename: validation.yml
  directory: _data/corpus
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - links_judged
    - true_links
    - precision
    - recall
    - n_missed_links
    - validation_notes

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Linked evaluations inherited from `07_linked`.

      **Assess.** Hand codes on each link: real or not.

      **Address.** Precision from coded rows. Recall needs interview-level
      missed-link counts. Nothing from linked evaluations is reportable
      until this sheet is coded.

      Cite participants by interview ID only.

execute:
  - _score

review:
  - type: Dropdown
    field: link_is_real
    args:
      description: Link is real
      options:
        - ""
        # Quoted: bare yes/no load as YAML booleans, which the scorer cannot read.
        - "yes"
        - "no"
        - unclear

  - type: Textarea
    field: link_notes
    args:
      description: Validation notes
      rows: 2

  - type: BoundedIntText
    field: n_missed_links
    args:
      description: Missed links across coded interviews
      min: 0
      max: 1000

  - type: PopulateButton
    field: _score
    args:
      grain: corpus
      description: Score validation
      target: precision
      compute:
        function: score_linked_validation
        field:
          - links_judged
          - true_links
          - precision
          - recall
        refresh: true
        column_args:
          link_is_real: link_is_real
        row_args:
          n_missed_links: n_missed_links

  - type: SaveButton

  - type: Textarea
    field: validation_notes
    args:
      description: Sheet notes

---

# Validate linked evaluations

Hand-code linked evaluations. Quote text stays local.
