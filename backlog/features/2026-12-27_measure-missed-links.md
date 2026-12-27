---
id: "2026-12-27_measure-missed-links"
title: "Measure missed links with a stronger-model pass"
status: "Proposed"
priority: "Medium"
created: "2026-12-27"
last_updated: "2026-12-27"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-27_validation-form-shows-no-evidence"]
tags:
- backlog
- dods
- validation
- recall
---

# Task: Measure missed links with a stronger-model pass

## Description

`08_validate` measures precision only. Recall also needs the links that
`07_linked` missed. The answers are long and the connections are hard to pick
out, so a coder reading quickly will miss links too. Those are never counted, and
recall comes out too high.

Have a stronger model read the same sampled interviews and propose links. The
coder then judges each new one with the same rules as `08_validate`, which
replaces searching with checking.

## Acceptance Criteria

- [ ] A stronger model is run on every sampled interview, including those where
      `07_linked` found no link
- [ ] Its model name and settings are in the stage parameters
- [ ] Proposed links that match one from `07_linked` are not coded twice, and the
      matching rule is written down
- [ ] The coder judges the new links without being told which model proposed them
- [ ] Recall is reported as relative to the links found by the two models
      together, and described as an upper limit
- [ ] Interviews that were not read this way do not count towards recall

## Implementation Notes

- About 60 paid calls at the current `validation_sample`. Get agreement before
  running it.
- `08_sample` gives no row to an interview without links. This stage needs all
  the sampled interviews, and `sample_interviews` draws the same ones from the
  same seed.
- Give the model `extract_linked_evaluations` with a different `linked_model`,
  at interview grain with `batch` and `concurrency`, as in `07_linked`.
- `score_linked_validation` already limits recall to interviews with a
  missed-link count. `09_score` does not pass it any yet.
- Both models can miss the same link. Reading a small subset closely, one
  section at a time and ideally with two coders, would show how often. It is
  slow, and about 15 interviews would give only a rough figure.

## Related

- CIP: 0001
- `backlog/bugs/2026-12-27_validation-form-shows-no-evidence.md`
- `NOTEBOOKS.md`, which suggests piloting `gpt-4o-mini` against a stronger model

## Progress Updates

### 2026-12-27

Task created with Proposed status.
