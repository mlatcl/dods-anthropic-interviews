---
id: "2026-12-26_snapshot-fetch"
title: "Record interview provenance and snapshot frozen paper stores"
status: "Completed"
priority: "High"
created: "2026-12-26"
last_updated: "2026-12-26"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: []
tags:
- backlog
- dods
- access
---

# Task: Record interview provenance and snapshot frozen paper stores

## Description

Implement `00_fetch` and `00_themes`: record the local interview parquet and
copy frozen `dods-pub-dialogue` stores into `_data/paper/` with hashes.

## Acceptance Criteria

- [x] `00_fetch.md` records presence, bytes, sha256, and interview count
- [x] `00_themes.md` copies required paper stores and writes `paper_snapshot.yml`
- [x] Compute uses `filename` and `root`, not forbidden path arguments

## Implementation Notes

`00_themes` inherits `00_fetch` along output so the chain stays linear for
`referia run`.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-26
Implemented with CIP-0001.
