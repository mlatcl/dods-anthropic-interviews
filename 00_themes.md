---
layout: referia
permalink: /00_themes/
# =============================================================================
# Anthropic interviews — 00 snapshot frozen paper stores
# =============================================================================
#
# Stores
# ------
#   inherit       00_fetch.md along output
#   cache         _data/00_themes/_snapshot_cache.yml  (refresh flag)
#   output        _data/corpus/paper_snapshot.yml  (select corpus)
#
# Copies selected dods-pub-dialogue stores into _data/paper/ and records
# commit, hashes, prompt, temperature, k, and report count.
# =============================================================================

referia_config_version: 2
title: "Paper snapshot — freeze report themes"
description: >
  Access. Copy frozen paper stores into _data/paper/ and record hashes.
  Later stages read the snapshot; they never open the sibling checkout.
date: 2026-12-26
seq: 8

inherit:
  directory: .
  filename: 00_fetch.md
  along: output
  ignore:
    - viewer
    - filters
    - sort
    - display

display:
  layout: side_by_side

# paper_snapshot.yml is committed but the copies it describes are not, so a
# fresh clone looks filled. This flag reruns the snapshot when copies are absent.
cache:
  type: yaml
  filename: _snapshot_cache.yml
  directory: _data/00_themes
  index: Name
  strict_columns: false
  columns:
    - refresh_snapshot

output:
  type: yaml
  filename: paper_snapshot.yml
  directory: _data/corpus
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - paper_commit
    - snapshot_index
    - snapshot_k
    - snapshot_n_reports
    - prompt_variant
    - extract_temperature
    - embedding_model
    - paper_hashes
    - snapshot_ok
    - snapshot_note

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Copy codebook, lenses, phrases, extract parameters, and
      embed parameters from the sibling paper study named in constants
      (`paper_study`). Write hashes to `_data/corpus/paper_snapshot.yml`.

      **Assess.** `snapshot_ok` is true only when every required paper
      store was copied.

      **Address.** None. Themes stay frozen.

      Switching paper run is a new snapshot, then a rerun from `03_place`.

compute:
  - function: paper_snapshot_missing
    field: refresh_snapshot
    refresh: true
    row_args:
      paper_directory: paper_directory
      paper_hashes: paper_hashes

execute:
  - _snapshot

review:
  - type: PopulateButton
    field: _snapshot
    args:
      grain: corpus
      description: Snapshot paper stores
      refresh_if: refresh_snapshot
      target: snapshot_ok
      compute:
        function: snapshot_paper_stores
        field:
          - paper_commit
          - snapshot_index
          - snapshot_k
          - snapshot_n_reports
          - prompt_variant
          - extract_temperature
          - embedding_model
          - paper_hashes
          - snapshot_ok
          - snapshot_note
        refresh: true
        row_args:
          paper_study: paper_study
          paper_directory: paper_directory
          paper_index: paper_index
          primary_k: primary_k
          n_paper_reports: n_paper_reports

  - type: Checkbox
    field: refresh_snapshot
    args:
      description: Refresh snapshot

  - type: SaveButton

---

# Paper snapshot — freeze report themes

Access. Copy the paper run's frozen stores into `_data/paper/` and record
hashes. Downstream stages refuse to place phrases if those hashes change.
