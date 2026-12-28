---
id: "2026-12-27_validation-form-shows-no-evidence"
title: "08_validate gives the coder nothing to judge a link against"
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
- 08_validate
- validation
---

# Task: 08_validate gives the coder nothing to judge a link against

## Description

`08_validate` listed every link from `07_linked` with input boxes and no
context. The coder could not see the benefit, the concern, the evidence or the
interview, and the page did not say what counts as a real link or how to code.

The full run also exposed problems that the one-interview smoke test hid:

- The page listed all 12252 links. `validation_sample` and `validation_seed`
  were in its parameters, but nothing read them. The notebook sheet draws 60
  interviews.
- Missed links were one total for the whole corpus, and interviews with no
  extracted link never appeared. Recall could not be measured.
- Recall came out as 1.0 when links were coded and no missed-link count had been
  entered.

## Acceptance Criteria

- [x] Each page shows the link, its evidence and, in a collapsible section, the
      whole interview with the evidence highlighted
- [x] The form says what counts as a link, how to choose a code, and the order
      to work in
- [x] The coder sees only a random sample of interviews, repeatable from the
      seed, and a larger sample keeps the interviews already coded
- [x] The form asks only about the links shown, and `09_score` says recall is not
      measured
- [x] Recall scoring uses only interviews read for missed links, and a blank is
      not read as 0
- [x] Redrawing the same sample keeps the codes already entered
- [x] The sample is drawn in the study and a first few links are coded

## Implementation Notes

A page that writes a one-row score shows one record, so coding and scoring are
separate stages:

- `08_sample` draws the sample and explodes one row per link, with the text.
- `08_validate` holds the hand codes, one row per link.
- `09_score` reduces the codes to precision.

A first version also asked how many links the model had missed. The answers are
long and the connections are hard to find in a quick read, so that count would
have been too low and recall too high. It moves to
`2026-12-27_measure-missed-links`.

The sheet and the codes hold participant text or notes about it. Both are
ignored by git.

The notebook sheet also asked whether each phrase and the link type were right.
Those columns are not carried over.

## Related

- CIP: 0001
- `dialogue_interviews/linked.py` (`validation_sheet`)
- Follow-up: `backlog/features/2026-12-27_measure-missed-links.md`

## Progress Updates

### 2026-12-27

Task created and implemented on branch `validation-coding-form`. Checked in a
copy of the study: 60 interviews gave 128 links and 20 interviews with none.

Made precision-only after trying the form.
