---
id: "2026-12-27_07-linked-interview-batch"
title: "Rewire 07_linked onto interview-grain populate batches"
status: "Completed"
priority: "High"
created: "2026-12-27"
last_updated: "2026-12-27"
category: "bugs"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: []
tags:
- backlog
- dods
- 07_linked
- populate
---

# Task: Rewire 07_linked onto interview-grain populate batches

## Description

`07_linked` currently inherits the corpus row from `06_quotes` and runs one
compute that loops every interview. CIP-0001 specifies one linked-evaluation
call per interview. Extract and embed already use PopulateButton `all`,
`batch`, `concurrency`, skip filled, and flush after each batch.

Rewire `07_linked` so the working table is interview grain, compute handles
one interview, the cache is keyed by `interview_id`, and Save still explodes
`links.parquet` by `link_id`. A retry-budget failure must leave `n_links`
missing so resume retries that interview.

## Acceptance Criteria

- [x] `07_linked` inherit keeps the linear chain from `06_quotes` and replaces the corpus input with interview-grain section lists from `chunks.yml`
- [x] PopulateButton `_linked` uses `all`, `batch`, `concurrency`, target `n_links`, and does not set `grain: corpus`
- [x] Cache index is `interview_id`; output still explodes to `_data/corpus/links.parquet` by `link_id`
- [x] Compute takes one interview's section lists and returns that interview's links
- [x] Chat retry still runs; exhausted retries raise so the row stays unfilled
- [x] CIP-0001 implemented chain records interview-grain `07_linked`
- [x] Architecture tests still load the stage Interface

## Implementation Notes

Keep inherit from `06_quotes` along output so `referia run` still walks the
linear chain. Put `input` in `inherit.ignore` and declare a series input of
`chunks.yml` indexed by `interview_id`, which packs each interview's
question, answer, and section lists onto one row.

`08_validate` still inherits `07_linked` along output, because explode
produces link grain.

Do not re-extract. Do not `--refresh` `02_embed` or `03_place`. After the
rewire, `07_linked` needs `--refresh --yes` because cache shape changes.
Do not start that run until asked.

## Related

- CIP: 0001
- CoE: `coe/2026-12-27_07-linked-corpus-grain.md`
- Documentation: `02_extract.md` populate batch keys

## Progress Updates

### 2026-12-27

Task created from CoE `2026-12-27_07-linked-corpus-grain`. Status In Progress.

### 2026-12-27

Rewire landed. `07_linked` inherits `06_quotes` along output, ignores the
corpus input, and reads `chunks.yml` as a series indexed by `interview_id`.
PopulateButton `_linked` uses `all`, `batch: 20`, `concurrency: 4`, target
`n_links`. Cache index is `interview_id`. Compute handles one interview and
raises when chat retries are exhausted. CIP-0001 records the interview-grain
chain. Live `from_flow` loaded 4733 interview rows. Architecture tests load
the stage. Status Completed. The refreshed `07_linked` run waits until asked.
