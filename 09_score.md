---
layout: referia
permalink: /09_score/
# =============================================================================
# Anthropic interviews — 09 score the hand validation
# =============================================================================

referia_config_version: 2
title: "Score the hand validation"
description: >
  Address. Precision of the linked evaluations, from the codes entered in
  08_validate. Recall is not measured.
date: 2026-12-27
seq: 90

inherit:
  directory: .
  filename: 08_validate.md
  along: output
  ignore:
    - cache
    - viewer
    - filters
    - sort
    - display

display:
  layout: side_by_side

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
    - validation_notes

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Codes from `08_validate`.

      **Assess.** Precision is the share of coded links judged real, with
      "unclear" counted as not real. Recall is not measured: links the
      model missed are hard to find by reading, so a count from the coding
      page would make recall look too high.

      **Address.** Nothing from the linked evaluations is reportable until
      the sample is coded. Finish the sample before reading the scores: a
      part-coded sample gives a part-coded answer.

  - liquid: |
      | Score | Value |
      |---|---|
      | Links coded | {{ links_judged }} |
      | Judged real | {{ true_links }} |
      | Precision | {{ precision }} |
      | Recall | Not measured |

execute:
  - _score

review:
  - type: PopulateButton
    field: _score
    args:
      grain: corpus
      description: Score validation
      target: links_judged
      skip_filled: false
      compute:
        function: score_linked_validation
        field:
          - links_judged
          - true_links
          - precision
        refresh: true
        column_args:
          link_is_real: link_is_real

  - type: SaveButton

  - type: Textarea
    field: validation_notes
    args:
      description: Notes on the validation

---

# Score the hand validation

Precision for the linked evaluations.
