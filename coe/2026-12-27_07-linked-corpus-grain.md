---
id: "2026-12-27_07-linked-corpus-grain"
title: "07_linked ran as one corpus call instead of the LLM populate batch path"
class: 1
owner: "Neil Lawrence"
status: "Closed"
created: "2026-12-27"
last_updated: "2026-12-27"
incident_date: "2026-12-27"
spawned_cips: []
spawned_backlog:
  - "2026-12-27_07-linked-interview-batch"
  - "2026-12-27_llm-stage-batch-tripwire"
spawned_requirements: []
tags:
  - coe
  - 07_linked
  - populate
  - grain
---

# CoE: 07_linked ran as one corpus call instead of the LLM populate batch path

> **Correction of Error** (CIP-0016). CoEs are orthogonal to the WHY→WHAT→HOW→DO
> hierarchy. They examine where the hierarchy broke and produce items at the appropriate
> level to fix it. The CoE itself does not implement fixes — it produces outputs (CIPs,
> backlog tasks, requirements, tripwires) that are implemented separately.
>
> Blameless: focus on process, tooling, and design — not people.

## Summary

On 2026-12-27 the Anthropic interview study ran `07_linked` as one corpus-grain
compute that looped internally over 4733 interviews and wrote results only when
the whole loop returned. About 600 completed interviews were discarded when the
run was stopped. The stage bypassed the populate batch system already used by
`02_extract` and `02_embed` (per-row call, flush after each batch, skip filled
rows, stop after the current batch). CIP-0001 already described linked
evaluation as one call per interview. Follow-up is to rewire `07_linked` onto
interview-grain populate, and to add a tripwire so a later LLM stage cannot
repeat the same grain error.

## Severity

**Class**: 1

- Class 0 — Internal only, easily reversible. No user-facing impact.
- Class 1 — Maintainer/contributor workflow impact (not yet externally impactful).
- Class 2+ — External impact: downstream users, deployed behaviour, customer/legal exposure.

**Blast radius**: Maintainer workflow for this study. A multi-hour chat stage
lost in-memory progress. Downstream `08_validate` could not start from a
complete `links.parquet`. No public release of linked evaluations.

## Impact

The 2026-12-27 `07_linked` run reached about 600 of 4733 interviews, 1578
links, and zero chat errors. A stop discarded that work. Disk still held the
2026-12-26 smoke output (three links, one interview). Resume would have
restarted from interview one. The study owner had expected a stop to lose at
most the current populate batch, with earlier interviews already on disk.

## Timeline

- 2026-12-26 — CIP-0001 stages through `08_validate` land, including `07_linked` as corpus grain with an internal interview loop.
- 2026-12-27 morning–afternoon — Embed 429s, place GC freeze, and refresh of `04`–`06` complete. `07_linked` starts at 14:04 with chat retry and progress logs.
- 2026-12-27 ~14:41 — Progress log: `linked 600/4733 interviews, 1578 links, 0 errors`. Owner asks to stop so the run can restart in a terminal.
- 2026-12-27 ~14:41 — Run stopped with `referia stop --now`. In-memory interviews discarded. Disk `links.parquet` and `_linked_cache.yml` unchanged from 2026-12-26.
- 2026-12-27 — Owner asks why stop discarded interviews. Diagnosis: corpus grain, one populate call, save only at the end.
- 2026-12-27 — Owner judges `07_linked` misimplemented relative to the LLM populate batch path used by extract and embed, and asks for a CoE, backlog, and rewire.
- 2026-12-27 15:11 — First interview-grain run starts. Batches reach disk through the run.
- 2026-12-27 16:15 — Run interrupted with Ctrl-C during a cache write, 2960 of 4733 interviews in. The write had already emptied `_linked_cache.yml`, so the saved interviews were lost. This is a separate fault in the lynguine store writers (see Follow-up outputs).
- 2026-12-27 19:51 — Full run restarts from an absent cache, without `--refresh`.
- 2026-12-27 21:18 — Run completes: 4733 interviews, 0 failed.

## Evidence / metrics

- `07_linked.md`: PopulateButton `_linked` with `grain: corpus`, store_args over the whole `chunks` sidecar, cache index `Name`.
- `_compute/linked.py`: `extract_linked_evaluations` builds a DataFrame, `groupby` interview, one chat call per interview, returns after the full loop.
- `referia.assess.runner`: `grain: corpus` visits one row; populate-all flushes after `args.batch` rows only when the button is not corpus grain.
- `02_extract.md` / `02_embed.md`: `all: true`, `batch`, `concurrency`, per-unit compute, skip filled.
- Run log at stop: 600/4733 interviews done in memory; `_data/corpus/links.parquet` still 2026-12-26 14:34.

## What happened

`07_linked` was wired like later corpus reductions (`04_compare`, `06_quotes`). The LLM work for every interview ran inside that one call. Stopping the stage, even after the current batch, could not persist interviews that had already finished, because the stage had not yet saved.

## Incident questions

### Detection

1. **When did you learn there was impact?**
   - 2026-12-27, after the stop, when the owner asked why completed interviews were gone.
2. **How did you learn there was impact?** (validator, `whats-next`, human review, user report, …)
   - Human review of the stop behaviour against the expected populate-batch contract.
3. **How can we reduce the time-to-detect in half?**
   - A config tripwire that LLM PopulateButtons must declare `all`, `batch`, and `concurrency`, and must not set `grain: corpus`.

### Diagnosis

4. **What was the underlying cause of the impact?**
   - `07_linked` used corpus grain and an internal interview loop, so populate never flushed per interview and stop-after-batch waited on the whole stage.
5. **Was an internal activity underway during the incident?** (install/update, CIP work, rule change, refactor, …)
   - Resuming the Anthropic pipeline through `08_validate` after embed and place repairs.
6. **How can we reduce the time-to-diagnose in half?**
   - Compare every LLM PopulateButton to `02_extract` in the architecture tests, and document interview grain for `07_linked` in the implemented CIP chain.

### Mitigation

7. **When did impact return to pre-incident levels (or when will it)?**
   - After `07_linked` is interview-grain, cache keyed by `interview_id`, and a refreshed run writes batches to disk. Until then, linked output stays the 2026-12-26 smoke file.
8. **How does the owner know the system/process is properly restored?**
   - Tripwire tests pass; a short `07_linked` run shows cache rows appearing after the first batch; a stop after that batch leaves those interviews on disk; resume skips filled interviews.
9. **How did you determine where and how to mitigate?**
   - Owner judgement that LLM stages should use the existing populate batch path, matching CIP-0001's "one call per interview".
10. **How can we reduce the time-to-mitigate in half?**
    - Keep `07_linked` on the same PopulateButton keys as `02_extract`, so a grain mistake fails tests before a live chat run.

## 5 Whys

1. **Why** were about 600 completed interviews lost on stop?
   - Because they existed only in the in-memory list returned by one corpus compute, and that compute had not returned.
2. **Why** did the corpus compute hold every interview until the end?
   - Because `07_linked` asked populate for `grain: corpus`, so the runner treated the whole stage as one row and one call.
3. **Why** was `07_linked` corpus grain?
   - Because it inherited `06_quotes` along output, which is a corpus singleton, and the stage then looped interviews inside compute rather than changing the working grain.
4. **Why** did that internal loop pass implementation?
   - Because CIP-0001's implemented chain recorded `07_linked` along output at corpus grain, and no test required LLM stages to use populate `batch` / `concurrency` / per-unit cache keys.
5. **Why** did the LLM batch path not apply?
   - Because later stages were copied from local corpus reductions, while extract and embed (the LLM examples) sat earlier in the chain and were not used as the template for `07_linked`.
6. **Why** did stop-after-batch fail to protect progress even as a fallback?
   - Because stop-after-batch finishes and writes the current populate batch. For this stage that batch was the entire corpus call, so only stop-now was usable, and stop-now drops unwritten work.

**Root cause(s)**: `07_linked` was implemented as a corpus reduction with an internal LLM loop. The study's populate batch system already provides per-unit calls, disk flush, skip-filled resume, and stop-after-batch. Grain and tests did not enforce that path for later LLM stages.

## Closing evidence

Run `run-20261227T185108Z-39009-abb1`, 2026-12-27 19:51 to 21:18:

- 4733 of 4733 interviews ran, 0 failed, in 1 hour 27 minutes.
- `links.parquet` holds 12252 links from 3603 interviews. Evidence is `verified`
  for 11570 and `partial` for 682. The other 1130 interviews have no saved links.
- Links whose evidence check is `failed` are dropped and not counted, so these
  figures do not give the overall rate of evidence failures.

Against the restoration checks in question 8:

| Check | Result |
|---|---|
| Tripwire tests pass | Met. Architecture, LLM batch, retry, linked and chain tests: 96 passed |
| Cache rows appear after the first batch | Met. The log shows 238 cache saves, the first within a minute of the start |
| Resume skips filled interviews | Met by dry run. Without `--refresh`, 0 of 4733 rows are left to run |
| A stop after a batch leaves its interviews on disk | Not tested on a live run |

The linked evaluations are still not reportable until `08_validate` is hand-coded.

## Traceability artifacts missing or incorrect

- [x] Missing tenet (WHY) — DODS tenet `populate-unit-is-the-call` records that the populate row is the unit of work; `grain: corpus` is only a singleton reduction
- [ ] Missing requirement (WHAT)
- [x] Missing CIP (HOW) — CIP-0001 states one call per interview, then records the implemented chain as corpus grain
- [x] Missing backlog task (DO) — the quotes/linked/validate task accepted the corpus wiring
- [ ] Incorrect/forbidden link direction
- [ ] Template/runtime drift
- [x] Other: no tripwire that LLM PopulateButtons use per-unit populate batch keys rather than `grain: corpus`
- [x] Other: architecture test now checks that corpus-grain buttons omit `all`/`batch`/`concurrency` and that `all: true` buttons declare both batch keys and omit `grain: corpus`

## Follow-up outputs

### Backlog tasks

- [x] Rewire `07_linked` to interview-grain populate with batch flush and cache keyed by `interview_id` — owner: Neil Lawrence — `backlog/bugs/2026-12-27_07-linked-interview-batch.md`
- [x] Tripwire: LLM stages use populate batch, not corpus internal loops — owner: Neil Lawrence — `backlog/bugs/2026-12-27_llm-stage-batch-tripwire.md`

- [ ] Separate fault, tracked in lynguine and not needed to close this CoE: an interrupted write leaves a store empty — owner: Neil Lawrence — lynguine `backlog/bugs/2026-12-27_interrupted-write-truncates-store.md`

### Tenets

- [x] Record the populate-unit grain rule as DODS tenet `populate-unit-is-the-call`, and copy it into this study

### CIPs

- [x] Update the CIP-0001 implemented chain note for `07_linked` as part of the rewire (no new CIP)

### Requirements

- [ ] None

### Validation tripwires

- [x] Tests: `07_linked` is not corpus grain; cache index `interview_id`; extract/embed/linked buttons declare `batch` and `concurrency` and omit `grain: corpus`
- [x] Portable tripwire: `tests/test_dataflow_architecture.py` checks populate grain against batch keys for every stage

## Checklist

- [x] Severity class assigned
- [x] Single-threaded owner named
- [x] Summary written (stand-alone)
- [x] Impact documented
- [x] Timeline documented (required Class 1+; optional Class 0)
- [x] Incident questions answered (Detect / Diagnose / Mitigate)
- [x] 5 Whys completed (abbreviated OK for Class 0; full for Class 1+)
- [x] Missing/incorrect traceability artifacts identified
- [x] Follow-up outputs listed with owners (and created)
- [x] CoE status updated to Analysed once outputs are created
- [x] CoE status updated to Closed once outputs are implemented
