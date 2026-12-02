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
