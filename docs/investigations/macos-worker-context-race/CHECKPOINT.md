<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Investigation Checkpoint

## Current State

- Active milestone: M1 — controlled reproduction matrix.
- Worktree: `/Users/flsobral/.codex/worktrees/macos-worker-context-race`.
- Branch: `investigation/macos-worker-context-race`.
- Starting source: `b492090f23d7755f9a92b9268207ed6c591dd284`, tree
  `2090674b5b500ae3118d61b0ef15872e6521ca0b`.
- Initial worktree was clean. Root master has unrelated untracked `.agent/state`
  files; leave them untouched.
- The M1 test harness and branch-only workflow dispatch path are implemented
  but not yet committed or run. The probe adds S1-S5 natural-completion cases;
  the hosted runner records S6 concurrent exits and S7 admission races. One
  shared probe source is compiled against SDK and VM artifacts built from exact
  A/B/C revisions. No production lifecycle source is changed.
- Time budget reset after the task correction: started 2026-12-03T04:52:19Z;
  stop experiments by 06:12:19Z; hard limit 06:22:19Z.

## Evidence In Hand

- The maintainer discussion for PR #583 identifies two distinct historical
  outcomes: admission-race missing markers in run 46960540614 and concurrent
  exit status -10 in run 46938777509. Neither has a native stack.
- Clean PR #587 run 47024539632 fails on uninstrumented concurrent exit at
  attempt 19 with status -11, 1.023 seconds, only `TC_STARTUP_MARKER`, and a
  17-byte initial file prefix.
- Instrumented PR #583 run 47024554679 passes 30 concurrent-exit and 30
  admission-race attempts and its shutdown matrix. It uses a different product
  revision and probe instrumentation.
- Canonical builds passed on both heads. The native regression failed only on
  the clean integrated macOS runtime job; Linux and Windows runtime controls
  passed on that run.
- Exact revisions and artifact digests are in `evidence/INDEX.md`.
- The canonical C Release artifacts match the downloaded run artifact:
  `libtcvm.dylib` SHA-256 `da20f2c557419f42d1ecf0e4885d3f22cad787511c80805ec9a9ac4377e20e96`,
  UUID `7B6D70BD-5507-3877-BE33-64AAE92CDE27`; Launcher UUID
  `F8828975-9080-3CA1-93E9-FD5BB9547386`. The dylib has no DWARF entries and
  the failure artifact contains no `.ips`, `.crash`, or dSYM, so M2 needs a
  Release-optimized symbol build and bounded native report capture.
- The C failure process record is `exitCode=-11`, `elapsedSeconds=1.023`,
  `markers=[TC_STARTUP_MARKER]`; see `/tmp/macos-worker-context-race/run-c-macos/`.

## Next Actions

1. Finish review and focused checks for the new M1 harness and source-ref build
   selection; commit and push the checkpoint.
2. Dispatch the hosted A/B/C comparison only through the investigation branch's
   manual Merge flow route, and verify the run picked the intended inputs before
   running the full matrix.
3. Add Release-optimized DWARF/dSYM generation and bounded crash report capture
   for M2, keeping the ordinary Release build as control.
4. Compare first-divergence and native fault evidence; make no product change
   without a causal ordering trace.

## Resume Protocol

Read this checkpoint, then only the active sections of `PLAN.md`. Use
`TEST-MATRIX.md` for pending scenarios and `evidence/INDEX.md` for exact run and
artifact identities. Full CI logs and downloaded artifacts live outside the
repository under `/tmp/macos-worker-context-race/`.
