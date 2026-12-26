---
id: "2026-12-26_extract-embed"
title: "Extract and embed interview phrases with paper settings"
status: "Completed"
priority: "High"
created: "2026-12-26"
last_updated: "2026-12-26"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-26_chunk-coverage"]
tags:
- backlog
- dods
- address
---

# Task: Extract and embed interview phrases with paper settings

## Description

Add `02_extract` and `02_embed` using the paper prompt, temperature 0,
8000-character cap, tech-word filter, product-name filter, and
`text-embedding-3-large`.

## Acceptance Criteria

- [x] Extract parameters match the paper run plus `product_words`
- [x] Embed parameters match the paper embedding model and L2 flag
- [x] Tall `phrases.parquet` is the phrase store

## Related

- CIP: 0001

## Progress Updates

### 2026-12-26
Implemented with CIP-0001.
