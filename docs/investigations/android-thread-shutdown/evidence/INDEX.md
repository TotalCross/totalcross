<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Evidence Index

## Historical Campaign

- Source repository: `TotalCross/totalcross-performance-lab`.
- Source branch: `investigation/totalcross-7.3.0-functional-validation`.
- Source branch commit: `6ce6c8fa0b2bbd8fdb6ac81a423ab332f9342483`.
- Product source revision: `5464c21e3107e3f1ce9c287b724829e2bb870c1d`.
- Official workflow: [Actions run 40878222908](https://github.com/TotalCross/totalcross/actions/runs/40878222908), artifact `12899147776`.
- Official artifact SHA-256: `a966f79d9193c7ee5757cfd66d17d73fbd73a478f7debe9394d898c413f044d5`.
- Nested package SHA-256: `c9552cb95e1a09798637ad74266f91b62c6ea0ddc3d8dafa8402ac987f70288e`.
- SDK jar SHA-256: `23a0e5f16146414419c43f418d554f494d6acad362aa0e03ca11e11bfd430475`.
- Android `libtcvm.so` SHA-256: `bf630c7bf8a7a33323631c3b59699157d621a4f4587aac77779931a2de2544ad`.
- Environment: API 30 / Android 11, ARM64 AVD, emulator 36.3.10, Apple M1 Pro
  GPU renderer.
- Result: 1/10 clean file-I/O shutdown cycles aborted on `Thread-2` with the
  destroyed-mutex FORTIFY message. The native stack and mutex owner were not
  retained. Historical source fixture and original results/log are copied
  alongside this index.
- The copied source fixture, build helper, JSON, and event log have SHA-256
  values `594a3c6d31f243d6c3c2de3426b546a4acd3cb1591efaee29b88e5f6bfe708ff`,
  `6f2a3bcf7dad52818537bab973dd3c6cddb8651271285b2a566982523d0f80c1`,
  `fce8b33fdcf78d0ac545800524f3940d017c42b0ea924bfc34e8709dd0afb2c9`, and
  `66aded4222f7137d7db2b28803973294094aad89d8f4c94f1599cd3e0cf72ac6`,
  respectively. `.txt` suffixes preserve these historical files as evidence,
  not active product/test sources.

## Current Investigation

| Time (UTC) | Revision/configuration | Evidence | Result |
| --- | --- | --- | --- |
| 2026-12-02 | Common `origin/master` `6beef491f28c63aa364d3661dd5c37ccff01fb0d`, tree `9ddcd0275dad076260e3a60169ab1da870351252`; baseline SDK/runtime and probe APKs | `current-master-probe-results.json`; full logs under `/tmp/android-thread-shutdown/current-master/` | File-I/O: FAIL 1/1 with FORTIFY/SIGABRT on Thread-2; normal, active-worker, SQLite, and permission-grant scenarios passed once each |

### Current Master Probe Details

- SDK jar SHA-256: `eaa08b053592d00ec7332fcf4e808680ac3e71c501879d13037076eff3d085ed`.
- Android AAB SHA-256: `c9dc6748e5afb11f68459dc4af2e43b93e027762268a199586e70295f185e4ce`.
- Probe `libtcvm.so` SHA-256: `f02fdfb432d83d5647fe9071953873ab1048d0175c193fff93d41a8bd787f136`; BuildID `7184a0e54d30b0417011da9d8fa853543f8b707a`.
- Emulator: `emulator-5554`, API 30 / ARM64, fingerprint
  `google/sdk_gphone_arm64/emulator_arm64:11/RSR1.240422.006/12134477:userdebug/dev-keys`, emulator 36.3.10.
- Per-mode APK SHA-256, process IDs, outcomes, and log paths are in
  `current-master-probe-results.json`. The fatal line reported mutex
  `0xb400007a1cc58ec8` in PID 5698, TID 5729 (`Thread-2`); no tombstone or
  `ApplicationExitInfo` native trace was retained.
- The 2.5-second delayed-exit diagnostic run is documented as confounded in
  `CHECKPOINT.md`; its patch is preserved for provenance, not as product code.

Append one compact record per material experiment. Store full logs outside
tracked source; preserve only short relevant excerpts, hashes, and retrieval
instructions here.

## M2–M3: Native Capture and Causal Ordering

- Deterministic diagnostic baseline: source
  `6beef491f28c63aa364d3661dd5c37ccff01fb0d`, API 30 ARM64 emulator
  `emulator-5554`.
- Diagnostic APK SHA-256
  `5a85892306eabd8544214511bc07dc746150b1039d6a3cbf3e67d8e1e1dce7d7`;
  diagnostic `libtcvm.so` SHA-256
  `e82933c1c08fcbfe4f5cebe3c413313f12f8a13a6f6c4047c39031e10e3e4983`;
  Build ID `07379ca004714c6d86570ef4f05ced6452ffa68b`.
- Process 6944, worker `Thread-2` TID 6977. The barrier held context
  `0xb400007a1cc66df8` before its return-path usage lock; mutex
  `0xb400007a1cc67408`. Main-thread `destroyContexts()` destroyed this mutex
  while the worker waited. Releasing the worker produced FORTIFY at the same
  address. The tombstone stack is recorded in
  `causal-context-lock.md`; raw trace and tombstone remain under
  `/tmp/android-thread-shutdown/barrier4/`.
- `diagnostic-trace.patch` preserves the temporary capture changes. All
  instrumentation, compile definitions, and exit holds were removed from the
  production candidate.
- Candidate diagnostic hold run (earlier Android active-thread guard): APK
  SHA-256 `ed85c9825169a3ad5e489b7f208246d8c067a1125811931b5ff26c5d63af36c0`.
  It logged cleanup skipped with a live worker and no destroyed-mutex abort;
  the 20-second hold makes it diagnostic-only, not production evidence.

## M4–M5: Candidate Production Validation

- Candidate source commit: `189bb9bcfccdca87f140781129d47fc6a7b7c15a`.
  Candidate Android AAB SHA-256
  `5d4e15f53778a43bc44f5791c1d6bdea60197cfa0c93645b7a3f2cc0e7c404fd`;
  `libtcvm.so` SHA-256
  `54f93c042e1d87d534de2d076a8822495e98157040b3031bd44404d518eb431e`,
  Build ID `ef669cdac292cb7d9aec24e818c03acd6cee8b77`. The SDK jar SHA-256 is
  `eaa08b053592d00ec7332fcf4e808680ac3e71c501879d13037076eff3d085ed`.
- Production-config Android command passed from
  `TotalCrossVM/android`:
  `ANDROID_HOME=/Users/flsobral/Library/Android/sdk ANDROID_SDK_ROOT=/Users/flsobral/Library/Android/sdk ./gradlew assembleAssets bundleRelease --warning-mode=none --console=plain`.
  Full log: `/tmp/android-thread-shutdown/candidate-final/build.log`.
- Candidate production file-I/O shutdown passed 10/10 cycles on the API 30
  ARM64 emulator. PIDs: 9361, 9420, 9476, 9531, 9587, 9645, 9703, 9758,
  9813, and 9870. All recorded `WRITE_BEGIN` and `EXIT_REQUEST`, all
  terminated, and none recorded FORTIFY or a fatal signal. Log snapshots are
  `/tmp/android-thread-shutdown/candidate-final/fileio-cycles/`.
- Other production passes: normal exit/restart 3/3 (PIDs 9939, 10023, 10088);
  active Java worker (10164); SQLite activity (10260); external permission
  grant (10410); external permission denial/EACCES (10822); worker-requested
  exit (11083); two simultaneous worker exit requests (11287). Per-mode APK
  hashes, status details, and log paths are in
  `candidate-validation-results.json`.
- Background/foreground attempt failed before the I05 exit path with an
  independent `TC Event Thread` SIGSEGV in Skia/EGL surface teardown (PID
  8711, Build ID `c2d4fbdc0e72a7e15f1e5dcf1dd5fe2a1dd595cd`). This remains
  separate from the destroyed-mutex cause. An active flush/close barrier was
  not run.
- The first concurrent-exit test harness used `Object.notifyAll()`, which the
  TotalCross converter rejects as unavailable on devices. The probe was
  changed to a volatile readiness gate; that production APK deployed and the
  repeated-exit scenario passed. This was a harness limitation, not a VM
  candidate failure.
- Desktop hosted CI was not run: all product edits are guarded by
  `ANDROID`; the repository's available dispatch path runs a broader platform
  matrix including excluded jobs, and no narrow desktop-only trigger exists.
  No desktop runtime claim is made. The background/foreground, flush/close,
  and desktop validation limits remain explicit in `TEST-MATRIX.md`.
- The minimal current file-I/O probe source is preserved as
  `candidate-fileio-probe-Main.java.txt` (SHA-256
  `304b96bd9fa1a95efa7577de8fc781498b76ae56337366bce39ad61df8ac96df`).
  APKs and full logs remain outside the repository under
  `/tmp/android-thread-shutdown/candidate-final/`.

## POSIX PR #583 Homologation

- Candidate product source: `8c791d79e8400aa039cf3e1bcd7963db287a0269`.
  Final PR head `a34e40194e42633f7e1e14241081e394b973c4e8` adds only the manual
  workflow trigger. Common master baseline is `6beef491f28c63aa364d3661dd5c37ccff01fb0d`
  (tree `9ddcd0275dad076260e3a60169ab1da870351252`). PR #583 remains open and
  draft.
- The Android API 30 ARM64 candidate AAB SHA-256 is
  `cdd2ce93db4b44a5783b100ef12bccfd3c76ccd655e50ca4d93c8fc9fccf7f35`; the
  installed probe APK SHA-256 is
  `5aadf68446e1dbaeee852abcbfbdd3efee781e15cf0068c04fae8f4f0d326084`.
  Baseline + 10 repeated normal shutdowns wrote identical 65,553-byte files
  with SHA-256
  `1f0d3fdddd45f0983fb7c054c661f5f5b17efcd619ef782ae511cfad6bf17a2e`.
  SQLite `integrity_check` returned `ok`, with row
  `(1, worker-shutdown-committed)` on all 11 captures.
- Android runtime details: `/tmp/posix-worker-shutdown-homologation/android-final-run/`
  contains baseline, worker-requested exit, concurrent exit, admission race,
  timeout, and settings restart captures. Ten additional cycles are in
  `android-probe-vmsleep/cycles/cycle-01` through `cycle-10`. Timeout lasted
  2.181 seconds for the exact blocked-worker PID; the 17-byte file prefix,
  prior SQLite commit, and prior setting survived restart. Android's process
  status is not separately observable beyond the existing `System.exit(3)`
  path. Permission denial evidence reports Error Code 1 / EPERM, app-op deny,
  and no external file; grant output is under `android-permission-probe/`.
- Background/foreground integration was disposable and used exact PR #571 head
  `3a200e50cb9a2a49e7f95a68377a45cf938433f8` and PR #573 head
  `75ddcf43065bed7fa052bcbc913371c362b3f63c`. Integration APK/AAB hashes are
  `d05cebb7629e8860e95a84d598b8b203f3999e12269e04c0ff8c7cf76dc17f11` and
  `5fb48d41db594714b54a66d9e3038f6aa01681cd0d01e9c9769a4e6fa6f9661e`.
  Callback, persistence, and shutdown evidence is in
  `/tmp/posix-worker-shutdown-homologation/android-graphics-integration-probe/background-foreground-run/`.
- Hosted canonical Merge flow run
  [46937956085](https://github.com/TotalCross/totalcross/actions/runs/46937956085)
  passed on product commit `8c791d79`. Applicable builds passed for SDK,
  Android, Linux x86_64/ARM64/ARM32, macOS ARM64, Windows Win32/I386, and iOS;
  `linux-arm32v7-cross` was intentionally skipped. Native startup regression
  run [46938095297](https://github.com/TotalCross/totalcross/actions/runs/46938095297)
  passed on final PR head `a34e4019`, including deployed Linux x86_64 and
  macOS ARM64 worker-shutdown and timeout validators.
- Build logs: `/tmp/posix-worker-shutdown-homologation-sdk.log`,
  `...-android-clean-final.log`, `...-graphics-sdk.log`, and
  `...-graphics-android.log`. The CI validators extend the repository's
  existing deployed native startup harness; their source and provenance remain
  in Git history rather than copied log files.
- Full structured cases, artifact hashes, exact paths, and limitations:
  `posix-homologation-results.json`. Windows runtime, pthread create/join
  fault injection, and embedded-host unload/repeated-start remain NOT_RUN.
- Closeout restored `MANAGE_EXTERNAL_STORAGE` to `default`; READ/WRITE storage
  permissions remained denied; the external probe file was absent; adbd was
  unrooted; `emulator-5554` was stopped. PR #583 remained open/draft, and both
  target branch refs were checked after push.
