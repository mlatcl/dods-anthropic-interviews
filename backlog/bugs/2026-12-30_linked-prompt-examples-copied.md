---
id: "2026-12-30_linked-prompt-examples-copied"
title: "The linked prompt's examples are copied into the links"
status: "Completed"
priority: "High"
created: "2026-12-30"
last_updated: "2026-12-30"
category: "bugs"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: []
tags:
- backlog
- dods
- linked
- prompt
---

# Task: The linked prompt's examples are copied into the links

## Description

Rule 3 of the linked-evaluations prompt gives two example pairs that would suit an interview about AI, and the model copies them into its answers. The two example concerns are the two most common concerns in the output, at 805 and 611 of 12,252 links; the next most common has 161. In all, 1,488 links (12.1%) have a copied benefit or concern. The evidence check tests only the quotes, so it misses most of them.

CIP-0005 in `dods-pub-dialogue` (section 6) sets out the change: use example pairs that are unlikely to come up in an interview about AI, and count exact matches so that copying can be seen.

## Acceptance Criteria

- [x] Both copies of the prompt (`_compute/linked.py`, `dialogue_interviews/linked.py`) use the new examples.
- [x] `07_linked` reports the number of links whose benefit or concern exactly matches a prompt example, read from the prompt text. No link is dropped.
- [x] Tests cover the two copies, a planted example and a near match.

## Implementation Notes

`n_prompt_examples` sits beside `n_links` and `n_verified`. Applied to the links already stored, with the old examples, the count is 1,488.

The stored links still come from the old prompt. Testing the new one on a sample, and repeating the linked evaluations, are paid steps in `dods-pub-dialogue` CIP-0005 and have not been run.
