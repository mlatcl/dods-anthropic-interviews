---
id: "2026-12-26_chunk-coverage"
title: "Segment interview sections and write coverage"
status: "Completed"
priority: "High"
created: "2026-12-26"
last_updated: "2026-12-26"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-26_snapshot-fetch"]
tags:
- backlog
- dods
- access
- assess
---

# Task: Segment interview sections and write coverage

## Description

Port nine-section segmentation into `01_chunk` and add question-agnostic
`01_coverage`.

## Acceptance Criteria

- [x] `01_chunk.md` explodes one unit per guide section
- [x] Long answers split to the 8000-character cap
- [x] `01_coverage.md` reports section-found rates, short skips, and warnings

## Related

- CIP: 0001

## Progress Updates

### 2026-12-26
Implemented with CIP-0001.
