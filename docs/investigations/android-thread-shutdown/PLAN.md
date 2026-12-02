<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Android Thread Shutdown Investigation

This ExecPlan follows `AGENTS.md` and `.agent/PLANS.md`.

## Purpose / Big Picture

Determine whether the Android API 30 ARM64 shutdown failure reported in I05
can be reproduced on the common TotalCross master baseline, identify the
destroyed mutex owner and causal lifetime ordering if possible, and make only
a correction supported by that evidence. Leave a documented investigation
branch ready for joint review. The primary result is one of
`FIX_VALIDATED`, `ROOT_CAUSE_CONFIRMED`, `REPRODUCED`, `NOT_REPRODUCED`, or
`BLOCKED`.

## Working Set and Resume Protocol

The required record set lives in `docs/investigations/android-thread-shutdown/`:

- `CHECKPOINT.md` is the active state; read it first when resuming.
- `evidence/INDEX.md` holds append-only compact evidence and artifact identities.
- `FINDINGS.md` records architecture, comparisons, and causal conclusions.
- `TEST-MATRIX.md` records each scenario and its result.
- `FINAL-REPORT.md` is synthesized after investigation and reconciled at close.
- `evidence/` preserves the historical reproducer and compact prior results.

Read source paths named in the current checkpoint, then inspect only the next
active slice. The historical source report is in the sibling
`totalcross-performance-lab` checkout at branch
`investigation/totalcross-7.3.0-functional-validation`; its exact report,
fixture, results, and event log are copied into this directory for durable
reference.

## Progress

- [x] (2026-12-02T07:47:48Z) Read the mission, `.agent/PLANS.md`, historical
  report and evidence; refreshed `origin/master`; created the isolated
  `investigation/android-thread-shutdown` worktree at
  `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- [x] M1: map current and historical shutdown/lifetime paths, establish
  independent-fix baseline, and attempt a clean reproducer on common master.
- [x] M2–M3: captured a matching native tombstone and used a host-controlled
  barrier to prove that the worker's `Context.usageLock` is destroyed before
  its `executeMethod()` return-path lock.
- [x] M4–M5: implement the Android-only active-worker teardown guard after
  causal proof; build and validate the production configuration on API 30
  ARM64. Hosted desktop validation was not run because the code is guarded by
  `ANDROID` and existing dispatch triggers include excluded platform jobs.
- [x] M6: assess issue scope, consolidate evidence and reports, push the final
  documentation checkpoint, verify the remote investigation head, and release
  the emulator.

## Current Architecture and Scope

The failure is `FORTIFY: pthread_mutex_lock called on a destroyed mutex`,
followed by SIGABRT in a worker during a file-I/O shutdown probe. The historical
campaign and first common-master run did not retain a native stack, mutex owner,
or exact failing native operation. The later deterministic diagnostic
reproduction identifies the worker context's `usageLockMutex` and the
`executeMethod()` return-path lock as the concrete failure mechanism.

The source areas to trace are the Java `MainWindow.exit()` request path, Android
`Launcher4A` and native VM termination, Android thread/context lifecycle,
native mutex owners, and file/SQLite operations. The historical fixture is
`evidence/android-shutdown-Main.java.txt`.

The common baseline is `origin/master` at the recorded start commit. PR #571
(Skia/EGL teardown) and PR #573 (missing-image compatibility and TCUI artwork)
were both draft and not present at baseline inspection. First distinguish
startup/graphics blockers from I05 before considering a disposable integration
configuration. Any such configuration must remain separate from the candidate
production diff.

## Plan of Work

1. **M1 — shutdown architecture and comparison.** Trace current and historical
   implementations, compare with v7.2.2, confirm the PR #571/#573 baseline,
   record exact build/device identity, and run the historical reproducer on
   common master where startup allows. Pass when paths and baseline outcomes
   are recorded without conflating independent failures.
2. **M2 — failure capture.** Verify tombstone/logcat/debug-symbol access on the
   named API 30 ARM64 AVD. Retain the crashing thread, native stack, binary
   identity, and mutex address if a failure occurs. Pass when capture is
   validated against a known process/build identity; otherwise record the
   concrete limitation.
3. **M3 — causal evidence.** Instrument only the implicated lifetime paths with
   default-off diagnostics. Correlate initialization, lock/unlock/destruction,
   context publication/removal, worker activity, and shutdown phase. Prefer a
   deterministic barrier. Pass when a specific owner and invalid ordering are
   demonstrated, or classify the cause as unresolved.
4. **M4 — candidate correction.** Change the smallest responsible lifecycle
   boundary only after M3 identifies the defect. Analyze deadlock, self-join,
   lock order, external I/O, worker-requested exit, reentrancy, repeated
   termination, partial initialization, and shared VM effects.
5. **M5 — validation.** Compare corrected and uncorrected ordering when a
   deterministic reproduction exists. Cover the requested bounded shutdown
   scenarios on API 30 ARM64, use default-off diagnostics for production
   configuration, and request hosted CI for affected desktop compile/link
   targets if shared native code changes. Stress success alone cannot establish
   `FIX_VALIDATED`.
6. **M6 — closeout.** Keep the change narrow, isolate all diagnostic hooks,
   record issue #432 relationship and release recommendation, then commit,
   push, and verify the dedicated branch. No PR or merge is in scope.

## Surprises & Discoveries

- The local shared checkout is dirty and 18 commits behind remote master; the
  investigation therefore uses a new worktree and exact refreshed origin head.
- PR #571 and #573 are draft at the start of this run. No emulator was attached
  at first inspection; the API 30 ARM64 AVD exists locally and is stopped.
- Historical clean reproduction occurred in 1 of 10 file-I/O shutdown runs;
  the clean failing event order excludes only the earlier post-exit debug call
  as the sole trigger. It does not identify the locked mutex.
- Common-master baseline reproduced the same abort on the first file-I/O run.
  The normal, active-worker, SQLite, and post-permission-grant modes completed.
- Android teardown does not join worker threads before finalizers and context
  mutex destruction. Separately, finalizers close `File` objects while a
  worker may still be in `fwrite()`. The deterministic barrier later showed
  that the FORTIFY occurs at the worker context mutex after the write loop;
  file finalization is a separate unsafe lifetime window.
- A temporary 2.5-second delay after VM teardown did not reproduce because it
  allowed the worker to finish; without a controlled worker barrier, this is
  scheduling-confounded and not a candidate fix.
- The controlled barrier held `Thread-2` at the `executeMethod()` context
  release, recorded the context and mutex addresses, let main-thread
  `destroyContexts()` destroy that mutex, then released the worker to reproduce
  FORTIFY at the same address. Matching Build ID and disassembly confirm the
  exact lock operation; see `evidence/causal-context-lock.md`.
- The candidate counts Android VM-managed workers from before thread creation
  through their final wrapper cleanup. `destroyAll()` skips destructive VM
  teardown only while that count is nonzero; existing `privateExit()` then
  terminates the process. This avoids waiting, cancellation, and self-join.
- Candidate production passed ten active file-I/O exit cycles, three normal
  exits, active-worker, SQLite, permission grant/denial, worker-requested exit,
  and concurrent repeated-exit checks. Background/foreground still fails in a
  separate Skia/EGL path before I05 exit; see `TEST-MATRIX.md`.

## Decision Log

- Decision: start from fetched `origin/master` rather than the dirty local
  `master` checkout. Rationale: the mission requires the common current baseline
  and preservation of unrelated user files. Date: 2026-12-02.
- Decision: do not integrate draft PRs into the baseline worktree. Rationale:
  establish baseline executability first and keep independent fixes out of the
  I05 production candidate. Date: 2026-12-02.

## Validation and Acceptance

M1 requires a current-baseline probe attempt with exact SDK, native library,
APK, source, ABI, and emulator identity. M2 requires validated crash evidence
capture before repeating a probabilistic case. M3 requires owner and causal
ordering evidence for `FIX_VALIDATED`; otherwise use the strongest supported
lesser outcome. M5 requires the local API 30 ARM64 scenarios named in the
mission, plus hosted desktop compile/link evidence only if shared native code
changes. Use the smallest sufficient build at each slice and preserve full logs
under a separate task-specific directory outside tracked source.

## Risks and Open Questions

- The candidate skips VM finalizers and teardown when an Android managed worker
  is still alive; in-flight application operations may not complete before
  process exit. Maintainers must evaluate this explicit cleanup tradeoff.
- Candidate production validation is on one API 30 ARM64 emulator; ten cycles
  are regression evidence, not a statistical guarantee.
- Active flush/close shutdown was not isolated. Background/foreground testing
  remains blocked by an independent Skia/EGL failure before I05 exit.
- No desktop compile/link CI was run because the code changes are Android-only
  after preprocessing and existing dispatch would start excluded platform
  jobs. No desktop behavior is claimed.

## Idempotence and Recovery

All source and investigation documents live in the dedicated worktree. The
shared dirty `master` checkout is read-only. The only emulator used is
`Codex_TC730_API30_ARM64`; record its serial before every ADB operation. Use
unique output, log, APK, and deployment paths under a task-specific temporary
directory. Never delete global SDK, AVD, Gradle, or dependency caches. Temporary
integration trees and diagnostic code must be clearly named and excluded from
the candidate correction.

## Outcomes & Retrospective

M1–M6 are complete. Historical and common-master runs reproduce I05, the
deterministic diagnostic barrier establishes the exact destroyed mutex and
ordering, and the Android production candidate passes its bounded regression
matrix. The dedicated branch is pushed and verified; emulator access is
released. See `evidence/INDEX.md`,
`evidence/current-master-probe-results.json`,
`evidence/candidate-validation-results.json`, and
`evidence/causal-context-lock.md` for identities and details.

## Revision Note

- Initial plan created before source changes; milestone state and evidence will
  be updated at material boundaries.
