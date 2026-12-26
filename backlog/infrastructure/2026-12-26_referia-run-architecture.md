---
id: "2026-12-26_referia-run-architecture"
title: "Enable referia run and the architecture test"
status: "Completed"
priority: "High"
created: "2026-12-26"
last_updated: "2026-12-26"
category: "infrastructure"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-26_quotes-linked-validate"]
tags:
- backlog
- dods
- referia-run
---

# Task: Enable referia run and the architecture test

## Description

Give every stage an `execute:` list and enable
`tests/test_dataflow_architecture.py`. Document
`referia run --compute-profile development --candidate-path _compute`.

## Acceptance Criteria

- [x] Architecture test passes on the stage chain
- [x] Every interview stage declares `execute:`
- [x] README names the `referia run` command

## Related

- CIP: 0001

## Progress Updates

### 2026-12-26
Stage pages written; architecture test being verified.

### 2026-12-26
Architecture test passed. Dry-run listed every stage. `00_fetch` and
`00_themes` saved. Later stages wait on `files/transcripts.parquet` and
an API key.
