<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Active Checkpoint

## State

- Active milestone: M4–M5 — candidate correction and production validation.
- Last pushed milestone commit: `c952590d2` (`docs(android): record shutdown baseline`).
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

M2–M3 are complete. The common-master diagnostic barrier proves that
`destroyContexts()` destroys a worker's `Context.usageLock` while the worker is
held inside the `executeMethod()` return path; releasing it deterministically
reproduces FORTIFY at that same mutex. See `evidence/causal-context-lock.md`
and `evidence/diagnostic-trace.patch`. Temporary instrumentation has been
removed from the candidate source. Complete M4–M5 review, record final
production artifact hashes and API 30 results, then commit and push the
candidate/final report. Closeout must restore emulator app-op/runtime
permission state, restore the prior I08 app only if a verified APK is
available, and stop `emulator-5554`.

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
- Existing readable tombstones were unrelated older EGL crashes. The initial
  uninstrumented I05 process had `ApplicationExitInfo` reason EXIT_SELF,
  status 3, and no native trace. A later deterministic diagnostic run retained
  a matching tombstone and proved the exact `usageLock` lifecycle.

## Deferred Validation

- Current-master deterministic failure capture and exact mutex owner: PASS;
  see `evidence/causal-context-lock.md`.
- Candidate production build and API 30 scenario matrix: active; results will
  be recorded in `TEST-MATRIX.md` and `evidence/INDEX.md`.
- Hosted desktop compile/link validation: pending; current candidate changes
  are enclosed in Android preprocessor branches, and no narrow reusable
  workflow trigger has been identified.
- Restore emulator app/op state and prior I08 app package at closeout if its
  original APK remains available.

## Decisions Still Active

- Common baseline remains the exact `origin/master` start commit.
- Do not merge independent PR branches into the candidate worktree.
- Do not use probabilistic stress as causal proof; the deterministic barrier
  is the causal record, while production cycles are regression evidence.

## Resume

Read this checkpoint, then the candidate diff and final validation table. Use
`evidence/INDEX.md`, `evidence/current-master-probe-results.json`, and
`evidence/causal-context-lock.md` for baseline and causal identities; keep the
full logs under `/tmp/android-thread-shutdown`.
