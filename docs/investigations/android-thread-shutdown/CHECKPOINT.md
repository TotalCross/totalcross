<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Active Checkpoint

## State

- Investigation milestones M1–M6 complete; final report and evidence are ready
  for joint human review.
- Tested source commit: `189bb9bcfccdca87f140781129d47fc6a7b7c15a`.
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

No further investigation work is planned. The causal proof, Android candidate,
validation matrix, and closeout are committed on the dedicated branch. It is
ready for joint human review; no PR or issue update was created.

## Validation Completed

- Read the historical I05 report, source fixture, result JSON, and event log.
- Confirmed local repository `master` has unrelated untracked work and is
  behind remote; no changes were made there.
- Confirmed investigation branch did not exist before worktree creation.
- Confirmed PR #571 and #573 were not in the common baseline; no integration
  overlay was needed for the probe modes run.
- Built baseline and candidate Android runtime/AABs and probe APKs. The API 30
  ARM64 emulator is `emulator-5554` with fingerprint
  `google/sdk_gphone_arm64/emulator_arm64:11/RSR1.240422.006/12134477:userdebug/dev-keys`.
- Reproduced the destroyed-mutex abort on common master at 1/1 and later
  established its exact cause with the deterministic barrier. Candidate
  production passed 10 file-I/O cycles, 3 normal exits, active-worker,
  SQLite, permission grant/denial, worker-requested exit, and repeated-exit
  checks. Background/foreground is blocked by an independent Skia/EGL SIGSEGV.
- Restored `MANAGE_EXTERNAL_STORAGE` app-op to `default`, storage permissions
  to denied, removed the two named probe files, and stopped `emulator-5554`.
  No I08 APK was available; only AAB files were found, and none was installed.
- A 2.5-second exit hold without a worker barrier suppressed the failure by
  changing scheduling; this is confounded evidence, not a pass or correction.
- Existing readable tombstones were unrelated older EGL crashes. The initial
  uninstrumented I05 process had `ApplicationExitInfo` reason EXIT_SELF,
  status 3, and no native trace. A later deterministic diagnostic run retained
  a matching tombstone and proved the exact `usageLock` lifecycle.

## Deferred Validation

- Current-master deterministic failure capture and exact mutex owner: PASS;
  see `evidence/causal-context-lock.md`.
- Candidate production build and API 30 scenarios: PASS except independent
  background/foreground Skia/EGL SIGSEGV; see `TEST-MATRIX.md`.
- Hosted desktop compile/link validation: NOT_RUN; all changes are enclosed in
  Android preprocessor branches, and existing workflow dispatch would start
  excluded platform jobs.
- Android 11 retained a `USER_FIXED` denial flag for READ_EXTERNAL_STORAGE;
  the permission remains denied, and this system image has no
  `pm clear-permission-flags` command. A global permission reset was avoided.
- Active flush/close testing and desktop hosted compile/link remain NOT_RUN;
  see `TEST-MATRIX.md` and `FINAL-REPORT.md`.

## Decisions Still Active

- Common baseline remains the exact `origin/master` start commit.
- Do not merge independent PR branches into the candidate worktree.
- Do not use probabilistic stress as causal proof; the deterministic barrier
  is the causal record, while production cycles are regression evidence.

## Resume

Read this checkpoint, then `FINAL-REPORT.md` and `TEST-MATRIX.md`. Use
`evidence/INDEX.md`, `evidence/candidate-validation-results.json`, and
`evidence/causal-context-lock.md` for identities; full logs remain under
`/tmp/android-thread-shutdown`.
