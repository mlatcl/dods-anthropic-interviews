---
id: "2026-12-26_place-compare-distance"
title: "Place interview phrases and compare with reports"
status: "Completed"
priority: "High"
created: "2026-12-26"
last_updated: "2026-12-26"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-26_extract-embed"]
tags:
- backlog
- dods
- address
---

# Task: Place interview phrases and compare with reports

## Description

Add `03_place`, `04_compare`, and `05_distance` against frozen paper
clusters, lenses, and distances. No re-clustering.

## Acceptance Criteria

- [x] Placement uses frozen centroids and refuses a mutated snapshot
- [x] Place-back readout is declared on `03_place`
- [x] Compare and distance stages write corpus singletons

## Related

- CIP: 0001

## Progress Updates

### 2026-12-26
Implemented with CIP-0001.
