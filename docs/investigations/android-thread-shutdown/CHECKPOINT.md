<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Active Checkpoint

## State

- Android-only investigation and POSIX PR #583 homologation complete; final
  report: `POSIX-FINAL-REPORT.md`.
- POSIX candidate product source: `8c791d79e8400aa039cf3e1bcd7963db287a0269`;
  final PR head `a34e40194e42633f7e1e14241081e394b973c4e8` adds only a workflow
  trigger. The Android-only candidate source remains documented below as
  `189bb9bcfccdca87f140781129d47fc6a7b7c15a`.
- Starting source: `6beef491f28c63aa364d3661dd5c37ccff01fb0d`; tree:
  `9ddcd0275dad076260e3a60169ab1da870351252`.
- Worktree: `/Users/flsobral/.codex/worktrees/android-thread-shutdown`;
  branch: `investigation/android-thread-shutdown`.
- Final closeout: both remote branches matched the pushed commits; PR #583 is
  open/draft. The API 30 emulator was unrooted and stopped, the all-files
  app-op restored to default, storage permissions left denied, and external
  probe file absent.

## Active Paths

- `TotalCrossSDK/src/main/java/totalcross/ui/MainWindow.java`
- `TotalCrossVM/android/app/src/main/java/totalcross/Launcher4A.java`
- Android VM termination and native thread/context/mutex implementations under
  `TotalCrossVM/src/` and `TotalCrossVM/android/`.
- Historical fixture and evidence under this directory's `evidence/`.

## Next Concrete Action

No further homologation work remains. Hand off the recommendation and stated
policy limits for maintainer review. PR #583 remains open/draft; no merge or
issue update was performed.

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

### POSIX PR #583

- Candidate product revision `8c791d79e8400aa039cf3e1bcd7963db287a0269` and
  workflow-only final head `a34e40194e42633f7e1e14241081e394b973c4e8` passed
  the Android API 30 ARM64, hosted runtime, and cross-platform build matrices.
- Android persisted exact file bytes and committed SQLite values in baseline +
  10 repeated cycles. Worker exit modes, admission race, timeout recovery,
  settings restart, finalizers, and permission controls passed. Denial emitted
  EPERM (`Operation not permitted`).
- Disposable #571/#573 background/foreground integration passed callbacks,
  exact persistence, and shutdown without graphics failure.
- Full hosted compatibility run `46937956085` and deployed native startup run
  `46938095297` both succeeded. See `evidence/posix-homologation-results.json`.
- Remaining limits: Windows runtime, pthread fault injection, embedded host
  unload/repeated startup, and the product acceptability of the two-second
  timeout and Android exit status need maintainer review.

## Deferred Validation

- Current-master deterministic failure capture and exact mutex owner: PASS;
  see `evidence/causal-context-lock.md`.
- Android-only candidate build and API 30 scenarios: PASS except its original
  independent background/foreground Skia/EGL SIGSEGV; see `TEST-MATRIX.md`.
- POSIX candidate build/runtime matrix: PASS with limits in
  `POSIX-FINAL-REPORT.md`.
- POSIX hosted desktop compile/link validation: PASS through the canonical
  workflows. The earlier Android-only candidate's historical desktop result
  remains NOT_RUN and does not apply to PR #583.
- Android 11 retained a `USER_FIXED` denial flag for READ_EXTERNAL_STORAGE;
  the permission remains denied, and this system image has no
  `pm clear-permission-flags` command. A global permission reset was avoided.
- Windows runtime, pthread failure injection, and embedded-host unload/restart
  remain NOT_RUN; see `POSIX-FINAL-REPORT.md`.

## Decisions Still Active

- Common baseline remains the exact `origin/master` start commit.
- Do not merge independent PR branches into the candidate worktree.
- Do not use probabilistic stress as causal proof; the deterministic barrier
  is the causal record, while production cycles are regression evidence.

## Resume

Read this checkpoint, then `POSIX-FINAL-REPORT.md` and `TEST-MATRIX.md`. Use
`evidence/INDEX.md`, `evidence/posix-homologation-results.json`, and
`evidence/causal-context-lock.md` for identities; full logs remain under
`/tmp/posix-worker-shutdown-homologation/` and `/tmp/android-thread-shutdown/`.
