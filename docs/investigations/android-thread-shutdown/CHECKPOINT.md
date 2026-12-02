<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Active Checkpoint

## State

- Active milestone: M2–M3 — diagnostic capture and causal ordering.
- Last commit: `a340ea05c` (`docs(android): start thread shutdown investigation`).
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

Add temporary, default-off native trace points for `Context.usageLock`
initialization/destruction and `executeMethod()` lock attempts, plus file-write
and file-close entry/return. Build a diagnostic Android ARM64 package and run
one file-I/O shutdown probe. Correlate its FORTIFY address with the traced
mutex/resource lifecycle. If the trace is not decisive, add a FIFO barrier
before `fwrite()` and hold Android exit after VM teardown so the host can
release the worker deterministically. Keep all diagnostic source changes out
of the production candidate.

## Validation Completed

- Read the historical I05 report, source fixture, result JSON, and event log.
- Confirmed local repository `master` has unrelated untracked work and is
  behind remote; no changes were made there.
- Confirmed investigation branch did not exist before worktree creation.
- Confirmed PR #571 and #573 were not in the common baseline; no integration
  overlay was needed for the probe modes run.
- Built the current SDK, Android runtime/AAB, and five I05 APK modes on common
  master. The API 30 ARM64 emulator is `emulator-5554` with fingerprint
  `google/sdk_gphone_arm64/emulator_arm64:11/RSR1.240422.006/12134477:userdebug/dev-keys`.
- Reproduced the destroyed-mutex abort in 1/1 current-master file-I/O run.
  Normal exit, active Java worker, SQLite, and external-storage permission
  grant completed. Background/foreground, permission denial, repeated exit,
  and worker-requested exit remain untested.
- A 2.5-second exit hold without a worker barrier suppressed the failure by
  changing scheduling; this is confounded evidence, not a pass or correction.
- Existing readable tombstones were unrelated older EGL crashes. The I05
  process had `ApplicationExitInfo` reason EXIT_SELF, status 3, and no trace.

## Deferred Validation

- Actionable I05 native stack and mutex owner: not captured; trace experiment
  is the next step.
- Ten clean file-I/O cycles: deferred until diagnostic capture is improved.
- Candidate fix and regression matrix: not started; no causal correction is
  justified yet.
- Restore emulator app/op state and prior I08 app package at closeout if its
  original APK remains available.

## Decisions Still Active

- Common baseline remains the exact `origin/master` start commit.
- Do not merge independent PR branches into the candidate worktree.
- Repeated probabilistic runs wait until capture is improved.

## Resume

Read this checkpoint, then the diagnostic trace and barrier paths in
`PLAN.md`. Use `evidence/INDEX.md` and `evidence/current-master-probe-results.json`
for baseline identities; keep the full logs under `/tmp/android-thread-shutdown`.
