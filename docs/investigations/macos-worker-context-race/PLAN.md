<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Investigate macOS Worker Context Crashes

This investigation follows `AGENTS.md` and `.agent/PLANS.md`.

## Purpose / Big Picture

Establish whether the three reported macOS ARM64 failures share a cause, and
whether that cause existed on the original master revision, entered with the
POSIX worker lifecycle correction, or appears only in the integrated tree.
Obtain a symbolized native fault when possible. Make a product correction only
when a controlled comparison and causal evidence support it.

## Working Set and Resume Protocol

- `CHECKPOINT.md` is the current resume state. Read it first after any pause.
- `FINDINGS.md` records causal hypotheses and observed source behavior.
- `TEST-MATRIX.md` tracks the same seven scenarios on configurations A/B/C.
- `evidence/INDEX.md` owns exact source, artifact, toolchain and run identities.
  Add compact records there; full logs remain outside Git under
  `/tmp/macos-worker-context-race/` or as bounded hosted CI artifacts.
- `FINAL-REPORT.md` is a handoff, kept explicitly incomplete until M6.
- Historical Android I05 evidence is separate. Read its reports only when
  evaluating the already-known context lifetime mechanism, not as proof about
  these macOS failures.

## Progress

- [x] (2026-12-03T03:52Z) Read both PR discussions, fetched the clean integrated
  head, and created the isolated investigation worktree.
- [x] (2026-12-03T05:25Z) Added shared S1-S5 natural-completion scenarios,
  exact A/B/C source selection in canonical builds, and a branch-only hosted
  dispatch path. M1 scenarios are implemented; no matched hosted run has been
  dispatched yet.
- [x] (2026-12-03T05:41Z) Fixed the caller/callee type mismatch found in the
  first workflow dispatch preflight. Those failed runs stopped before native
  build or execution. The corrected matched A/B/C matrix is complete: A passed
  S1-S5 and produced an observational S6 incomplete-write result; B and C
  passed S1-S6 and each reproduced one pre-readiness SIGSEGV in 30 S7 attempts.
- [x] (2026-12-03T06:00Z) Pushed the optimized `-g`/dSYM build and bounded LLDB
  capture path. Run `47046464198` completed with matching VM and Launcher UUIDs,
  30/30 S6 and 30/30 S7, but its one LLDB replay exited normally without a fault
  stop reason. Corrected the false-positive parser and added five-replay support;
  that route still needs a hosted run.
- [ ] M2/M3: obtain a matching native stack and establish causal ordering. No
  production change is supported by the current observations.
- [ ] M4/M5: conditional on causal evidence; no production correction was made.
- [x] (2026-12-03T06:12Z) M6: classified the available observations and
  published an actionable follow-up recommendation. Report and evidence index
  record the unresolved fault, parser correction, skipped hosted rerun, and
  readiness limits.

Budget reset after the task correction at 2026-12-03T04:52:19Z; stop new
experiments by 06:12:19Z and reserve the final ten minutes for closeout. The
hard limit is 06:22:19Z.

## Current Architecture and Scope

The POSIX correction is commit `e152abe8bd8c0f76d013b7372e1551a8456421ac`,
whose parent is original master `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
It adds worker admission, start reservations, a reaper and bounded drain before
VM teardown. Its lifecycle code is in `TotalCrossVM/src/tcvm/posix/tcthread_c.h`,
with startup and context changes in `TotalCrossVM/src/init/startup.c`,
`TotalCrossVM/src/tcvm/context.c`, `tcthread.c`, and `tcthread.h`.

The exact comparison sources are:

- A: original master `6beef491f28c63aa364d3661dd5c37ccff01fb0d`, tree
  `9ddcd0275dad076260e3a60169ab1da870351252`.
- B: A plus only the POSIX production change, `e152abe8bd8c0f76d013b7372e1551a8456421ac`,
  tree `5770da7ebffb29c4bbbf24eb2555869f65e00cbd`.
- C: clean integrated PR #587 head `b492090f23d7755f9a92b9268207ed6c591dd284`,
  tree `2090674b5b500ae3118d61b0ef15872e6521ca0b`.

Use the same Java reproducer source, test inputs, compiler, deployment steps and
runtime assertions across A/B/C. Separate assertions about ordinary worker
correctness from the POSIX shutdown contract that does not exist on A.

## Plan of Work

### M1 — Controlled Reproduction Matrix

Inspect `PosixShutdownProbe.java`, both host validators, and workflow history.
Record SDK, VM, launcher, architecture, build flags and artifact identities.
Create scenario selection for S1–S7 without changing worker behavior. S1–S5
must wait for natural worker completion before requesting exit. Run small
hosted macOS ARM64 comparisons first; preserve exact process status, elapsed
time, markers, file and SQLite results. Do not require A to meet B/C's admission
contract. Use the first divergence to choose further instrumentation.

### M2 — Native Failure Capture

Use only hosted macOS ARM64 runners for native execution. Preserve Release
optimization and add `-g` plus matching dSYM generation to an optional
diagnostic build. Add bounded crash-report retention or LLDB capture for a
reproducible failure, including all thread backtraces, registers, fault address,
loaded images, and matching executable/VM UUIDs. Keep normal Release as a
control. Try AddressSanitizer only if a cheap workflow preflight shows it is
feasible within budget. Do not attach to unrelated processes.

### M3 — Causal Comparison

Follow context creation/publication/removal, worker record and Java object
lifetime, GC and exception boundaries, nested starts, exit admission and
macOS launch behavior. Instrument only the narrowest implicated boundary.
When a candidate is identified, use a deterministic barrier or controlled
scheduling test. A delay or a quiet stress run is not causal proof.

### M4 — Candidate Correction (conditional)

If evidence identifies a defect, change its owning source branch and keep the
fix narrow. Preserve the existing worker drain, root retention, admission
closure, reaper and timeout behavior. Do not alter timeout policy or broaden
GC/thread design. If evidence is insufficient, do not change production code.

### M5 — Validation (conditional)

Demonstrate the same failure on the uncorrected source and causal ordering on
the fixed source. Then run the uninstrumented Release reproducer and the
existing 30-cycle concurrent-exit and admission-race checks where appropriate.
Use hosted canonical Linux x86_64 and macOS ARM64 checks; include Windows
PE32/I386 if shared code changes. Revalidate Android only for a shared change
that can affect its already-homologated behavior.

### M6 — Closeout

Classify failures A, B and C independently by reproduction status and source
class. Give separate readiness recommendations for PR #583, PR #587, the 7.3.0
release, and any follow-up issue. State limits and instrumentation scheduling
effects. Push only the dedicated investigation branch; do not merge to master,
modify issues, change PR readiness, or publish a release.

## Surprises & Discoveries

- PR #587's uninstrumented failure and PR #583's instrumented pass use different
  product revisions, so they cannot isolate the effect of instrumentation.
- The C SIGSEGV occurs before `TC_WORKER_READY`; this is not evidence of a
  failure during POSIX drain.
- The older admission-race validator asserts expected markers before reporting
  process exit status; its missing-marker output alone cannot distinguish a
  process crash from an early test-harness exit.

## Decision Log

- Decision: keep A, B and C as exact product revisions and transport only test
  harness/workflow files when needed. Rationale: avoid silently changing the
  product under test. Date: 2026-12-03.
- Decision: native desktop execution and builds run only on hosted macOS CI;
  local source inspection and script preflight remain allowed. Date:
  2026-12-03.
- Decision: keep test inputs and the same compiled Java probe on branch C while
  selecting only A/B/C product artifacts through the reusable canonical build;
  source identity is checked from both SDK and native build provenance. Date:
  2026-12-03.

## Validation and Acceptance

Use the smallest hosted comparison that identifies a useful first divergence.
Acceptance requires exact source and binary identity plus at least one of:
causal symbolized fault evidence; a controlled A/B/C transition locating the
regression; or a documented, actionable blocker when the runner cannot capture
native state. Do not call stress-only success a fix. Any production fix needs a
same-reproducer failure/pass comparison and normal Release validation.

## Risks and Open Questions

- Can an optimized `-g` build plus `dsymutil` produce matching dSYM artifacts
  quickly enough on the hosted macOS runner?
- Does SIGSEGV C share any mechanism with the admission-race and SIGBUS-like
  failures, given both earlier crashes occurred before worker readiness?
- Does the clean integration contain any production change beyond the POSIX
  correction that can affect thread creation or context teardown?
- Can the canonical `workflow_dispatch` path select A/B/C product revisions
  without duplicating the platform build setup?

## Idempotence and Recovery

Use unique work directories and artifact names under
`/tmp/macos-worker-context-race/`. Never clean shared SDK, AVD, dependency or
build caches. Keep root `master` and all existing worktrees untouched. Before
each push, verify the branch name and expected parent; use normal fast-forward
pushes only. If a CI run is still active, poll that run rather than dispatching
a duplicate.

## Outcomes & Retrospective

This execution closes with the cause unresolved and no production correction
proposed. The required follow-up is a hosted run of the corrected five-replay
LLDB path, then comparison of any captured pre-readiness fault with the A/B
thread lifecycle changes. See `FINAL-REPORT.md`, `FINDINGS.md`, `TEST-MATRIX.md`,
and `evidence/INDEX.md` for results and recommendations.

## Revision Note

Initial plan created from the clean integrated PR #587 revision, with A/B/C
revisions pinned before experiments.
