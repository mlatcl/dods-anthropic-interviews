---
id: "2026-12-27_llm-stage-batch-tripwire"
title: "Tripwire that LLM stages use populate batches"
status: "Completed"
priority: "High"
created: "2026-12-27"
last_updated: "2026-12-27"
category: "bugs"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-27_07-linked-interview-batch"]
tags:
- backlog
- dods
- populate
- tests
---

# Task: Tripwire that LLM stages use populate batches

## Description

`02_extract` and `02_embed` call an LLM or embedding API once per unit
through PopulateButton `all`, `batch`, and `concurrency`. `07_linked` used
`grain: corpus` and looped interviews inside one call, so stop and resume
could not save completed interviews.

Add tests that the per-unit LLM buttons keep those batch keys and that
`07_linked` is interview grain. Corpus-grain buttons remain valid for local
reductions such as compare, quotes, and validation scores.

## Acceptance Criteria

- [x] Tests assert `02_extract`, `02_embed`, and `07_linked` PopulateButtons declare `all`, `batch`, and `concurrency`
- [x] Those LLM buttons do not set `grain: corpus`
- [x] `07_linked` cache index is `interview_id`
- [x] Per-interview linked extract tests cover success, empty links, and retry-budget failure
- [x] Existing architecture tests still pass

## Implementation Notes

Name the LLM buttons explicitly. `04_compare`, `05_distance`, `06_quotes`,
and `08_validate` stay corpus grain because they reduce a table locally.

## Related

- CIP: 0001
- CoE: `coe/2026-12-27_07-linked-corpus-grain.md`
- Depends on: 2026-12-27_07-linked-interview-batch

## Progress Updates

### 2026-12-27

Task created from CoE `2026-12-27_07-linked-corpus-grain`. Status In Progress.

### 2026-12-27

`tests/test_llm_batch.py` names the extract, embed, and linked buttons and
checks batch keys plus interview-grain `07_linked`. Per-interview extract
tests cover success, empty links, and retry failure. Architecture tests
still pass. Status Completed.
