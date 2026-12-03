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
- No product or diagnostic edits have been made yet.
- Time budget: started 2026-12-03T03:52Z; stop experiments by 05:12Z; hard
  limit 05:22Z.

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

## Next Actions

1. Inspect the original `PosixShutdownProbe.java`, both platform validators,
   and the C test/workflow changes before designing scenario selectors.
2. Confirm POSIX production commit `e152abe8bd8c0f76d013b7372e1551a8456421ac`
   is parented directly on baseline `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
3. Determine a canonical hosted dispatch route for A/B/C without building
   desktop code locally or creating a PR.
4. Run the highest-information small comparison first; capture status and time
   before marker assertions, then preserve raw logs and any crash reports.

## Resume Protocol

Read this checkpoint, then only the active sections of `PLAN.md`. Use
`TEST-MATRIX.md` for pending scenarios and `evidence/INDEX.md` for exact run and
artifact identities. Full CI logs and downloaded artifacts live outside the
repository under `/tmp/macos-worker-context-race/`.
