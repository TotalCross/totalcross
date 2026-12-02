<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Active Checkpoint

## State

- Active milestone: M1 — baseline, architecture, and historical comparison.
- Last commit: plan/bootstrap commit pending.
- Starting source: `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- Starting tree: `9ddcd0275dad076260e3a60169ab1da870351252`.
- Worktree: `/Users/flsobral/.codex/worktrees/android-thread-shutdown`.
- Branch: `investigation/android-thread-shutdown`.
- Common remote: `origin/master` at the same starting commit.

## Active Paths

- `TotalCrossSDK/src/main/java/totalcross/ui/MainWindow.java`
- `TotalCrossVM/android/app/src/main/java/totalcross/Launcher4A.java`
- Android VM termination and native thread/context/mutex implementations under
  `TotalCrossVM/src/` and `TotalCrossVM/android/`.
- Historical fixture and evidence under this directory's `evidence/`.

## Next Concrete Action

Copy the exact historical fixture and compact evidence into `evidence/`, then
trace the current shutdown call path and compare it to historical revision
`5464c21e3107e3f1ce9c287b724829e2bb870c1d` and tag `v7.2.2`. Inspect the
current `origin/master` implementation of PR #571/#573 affected paths and
determine which probe modes can run without an integration overlay. Start the
API 30 ARM64 AVD only after build artifacts and a capture harness are ready.

## Validation Completed

- Read the historical I05 report, source fixture, result JSON, and event log.
- Confirmed local repository `master` has unrelated untracked work and is
  behind remote; no changes were made there.
- Confirmed investigation branch did not exist before worktree creation.
- Confirmed no ADB device was attached; the intended API 30 ARM64 AVD is
  installed.

## Deferred Validation

- Historical reproducer on current master: not run; harness SDK/build identity
  not yet established.
- Native stack capture: not run; emulator not yet started.
- No source changes or correction made.

## Decisions Still Active

- Common baseline remains the exact `origin/master` start commit.
- Do not merge independent PR branches into the candidate worktree.
- Repeated probabilistic runs wait until capture is improved.

## Resume

Read this checkpoint, then the active M1 paths in `PLAN.md`. Do not reread the
whole historical report; use the copied evidence index for the findings.
