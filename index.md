---
layout: referia
permalink: /
# DODS study hub — stages in seq order. Shared stores: ./_data/corpus/
# Transcripts, quotes, and paper snapshots stay local.

referia_config_version: 2
title: "Anthropic interviews — placement on frozen report themes"
description: >
  Access of the pipeline map. Place Anthropic interview phrases on the
  dods-pub-dialogue paper's frozen clusters and lenses. CIP-0001 implements
  the stage chain. Notebooks remain until a pilot sample matches.
date: 2026-12-26

display:
  layout: inline_list
  filter_defaults:
    _sort: seq:asc

input:
  type: markdown_directory
  index: configPath
  source:
    - directory: .
      glob: "*_*.md"
      recursive: false
      include_start_directory: true
  fields:
    - title
    - description
    - date
    - seq
    - referia_config_version
    - permalink
  store_fields:
    directory: sourceDirectory
    filename: sourceFile
    root: sourceRoot
  compute:
    - field: configPath
      function: render_liquid
      args:
        template: >-
          {% if sourceDirectory == "." %}{{ sourceFile }}{% else %}{{ sourceDirectory }}/{{ sourceFile }}{% endif %}
      row_args:
        sourceDirectory: sourceDirectory
        sourceFile: sourceFile
    - field: config_url
      function: render_liquid
      args:
        template: "{{ permalink }}"
      row_args:
        permalink: permalink
    - field: title
      function: render_liquid
      args:
        template: "{{ title }}"
      row_args:
        title: title

output:
  type: yaml
  index: configPath
  filename: _listing_scores.yml
  directory: .
  columns:
    - complete

review:
  - type: Checkbox
    field: complete
    default: false
    args:
      description: Done
  - type: SaveButton

filters:
  - field: complete
    type: boolean
    label: Complete
  - field: title
    type: contains
    label: Title

sort:
  - field: seq
    order: asc

viewer:
  - liquid: |
      ## Access / Assess / Address

      This hub is **Access** of the pipeline, not of the interviews.

      **Access.** Data: each sibling stage page (`01_chunk.md`, …).
      Loaded as listing rows. Open a row to enter that stage.

      **Assess.** None on the corpus. Each stage states its own Access /
      Assess / Address loop.

      **Address.** Placement of interview phrases on frozen paper themes,
      cluster and lens comparison, quotes, and linked evaluations.

      Stages follow `cip/cip0001.md`. Run
      `referia run --compute-profile development --candidate-path _compute`.
      Notebooks remain in `NOTEBOOKS.md` until a pilot matches.
---

# Anthropic interviews

DODS study that places Anthropic interview phrases on the paper's frozen
report themes. Open stages in seq order. Shared stores live under
`_data/corpus/`. Paper snapshots live under `_data/paper/`.
