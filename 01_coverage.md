---
layout: referia
permalink: /01_coverage/
# =============================================================================
# Anthropic interviews — 01 coverage of guide sections
# =============================================================================

referia_config_version: 2
title: "Interview coverage — section found and skip counts"
description: >
  Assess. Question-agnostic coverage of the nine guide sections, short-answer
  skips, and content-warning counts.
date: 2026-12-26
seq: 15

inherit:
  directory: .
  filename: 01_chunk.md
  along: output
  ignore:
    - viewer
    - filters
    - sort
    - display

display:
  layout: side_by_side

output:
  type: yaml
  filename: coverage.yml
  directory: _data/corpus
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - n_interviews
    - n_chunks
    - mean_sections_found
    - n_short_skips
    - n_content_warning_interviews
    - section_found_rates

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Section units from `01_chunk`.

      **Assess.** How often each guide section was found, how many
      sections fell below `min_answer_words`, and how many interviews
      carry a content warning. Placement does not need these counts.

      **Address.** None.

execute:
  - _coverage

review:
  - type: PopulateButton
    field: _coverage
    args:
      grain: corpus
      description: Coverage
      target: n_interviews
      compute:
        function: coverage_from_chunks
        field:
          - n_interviews
          - n_chunks
          - mean_sections_found
          - n_short_skips
          - n_content_warning_interviews
          - section_found_rates
        refresh: true
        column_args:
          interview_ids: interview_id
          sections: section
          short_skips: interview_short_skips
          n_sections: interview_n_sections
          content_warnings: content_warnings
          interview_sections: interview_sections

  - type: SaveButton

---

# Interview coverage — section found and skip counts

Assess. Coverage of the interview guide, independent of placement.
