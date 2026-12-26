---
layout: referia
permalink: /00_fetch/
# =============================================================================
# Anthropic interviews — 00 record the local interview release
# =============================================================================
#
# Stores
# ------
#   constants     _data/corpus/constants.yml
#   parameters    _data/00_fetch/parameters.yml
#   input         _data/corpus/interview_sources.yml
#   output        _data/corpus/interview_metadata.yml
#
# Access only. Records whether transcripts.parquet is on disk. Never downloads.
# =============================================================================

referia_config_version: 2
title: "Interview release — record local transcripts"
description: >
  Access. Record provenance of the Anthropic interview parquet in files/.
  The file is never committed.
date: 2026-12-26
seq: 5

display:
  layout: inline_list
  list_page_size: 5

constants:
  type: yaml
  directory: _data/corpus
  filename: constants.yml
  index: index
  select: anthropic-interviews-v1

parameters:
  type: yaml
  directory: _data/00_fetch
  filename: parameters.yml
  index: index
  select: anthropic-interviews-v1

input:
  type: yaml
  filename: interview_sources.yml
  directory: _data/corpus
  index: Name
  mapping: {}

output:
  type: yaml
  filename: interview_metadata.yml
  directory: _data/corpus
  index: Name
  strict_columns: false
  columns:
    - filename
    - kind
    - source_url
    - local_file
    - fetched
    - bytes
    - sha256_fetched
    - n_interviews
    - retrieved
    - status

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** `_data/corpus/interview_sources.yml` names the local
      parquet. **Record** writes presence, bytes, sha256, and interview
      count to `_data/corpus/interview_metadata.yml`.

      **Assess.** None beyond presence of the file.

      **Address.** None.

      Place `transcripts.parquet` in `files/` before running. See
      `files/README.md`.

execute:
  - _record

review:
  - type: PopulateButton
    field: _record
    args:
      description: Record
      target: fetched
      compute:
        function: record_interview_source
        field:
          - local_file
          - fetched
          - bytes
          - sha256_fetched
          - n_interviews
          - retrieved
          - status
        refresh: true
        row_args:
          filename: filename
          source_url: source_url
          kind: kind
          root: root

  - type: SaveButton

---

# Interview release — record local transcripts

Access. Record whether `files/transcripts.parquet` is present. The release
stays local.
