<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Investigation Checkpoint

## Current State

- Active milestone: M2/M3 — native fault capture and causal comparison.
- Worktree: `/Users/flsobral/.codex/worktrees/macos-worker-context-race`.
- Branch: `investigation/macos-worker-context-race`.
- Starting source: `b492090f23d7755f9a92b9268207ed6c591dd284`, tree
  `2090674b5b500ae3118d61b0ef15872e6521ca0b`.
- Initial worktree was clean. Root master has unrelated untracked `.agent/state`
  files; leave them untouched.
- The M1 harness and branch-only workflow route are committed and pushed:
  `7f585fa728faa92775b9a531ab9c0123d5dc95b0`. It adds S1-S5 natural-completion
  cases; the hosted runner records S6 concurrent exits and S7 admission races.
  One shared probe source is compiled against SDK and VM artifacts built from
  exact A/B/C revisions. No production lifecycle source is changed.
- Commit `7153a03ee` fixes reusable workflow repetition-input typing after the
  first three dispatches failed during workflow evaluation, before native
  build or runtime jobs.
- Matched A/B/C runtime observations completed: A S1-S5 passed; B and C each
  passed S1-S6 and 29/30 S7 admission-race attempts, then reproduced a pre-
  readiness SIGSEGV on S7. A's S6 exit returned 0 with a 17-byte worker file;
  A is observational because it has no B/C drain contract.
- B/C failure artifacts contain no `.ips` or `.crash`; no native stack was
  captured. The opt-in Release-optimized `-g`/dSYM build and one-shot LLDB
  capture path are implemented locally but not yet committed or dispatched.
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
- A `47044085809`, B `47044527727`, and C `47044545244` all have matching SDK
  and native provenance for their pinned revisions. B failed S7 attempt 26
  (`-11`, 0.821 s); C failed S7 attempt 19 (`-11`, 0.873 s). Both raw logs
  contain only the path/startup markers before the crash; neither has a retained
  native report. Exact identities are in `evidence/INDEX.md`.
- The original M1 runner labeled A's S6 missing drain marker as an assertion
  failure. Its raw process record is intact; the local runner now records A S6
  observationally and preserves the startup markers on early crashes.

## Next Actions

1. Validate and push the M2 optimized symbol/dSYM and bounded LLDB capture path.
2. Run the B S7 capture on hosted macOS ARM64, preserving the ordinary Release
   matrix as control; inspect signal, fault address, all thread stacks/registers,
   images, and exact UUID matches.
3. Compare the captured native location with C and the A/B lifecycle changes.
   Make no production change without causal ordering evidence.

## Resume Protocol

Read this checkpoint, then only the active sections of `PLAN.md`. Use
`TEST-MATRIX.md` for pending scenarios and `evidence/INDEX.md` for exact run and
artifact identities. Full CI logs and downloaded artifacts live outside the
repository under `/tmp/macos-worker-context-race/`.
