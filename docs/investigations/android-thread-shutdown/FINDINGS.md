<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Findings

## Baseline

- Common source commit: `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- Common source tree: `9ddcd0275dad076260e3a60169ab1da870351252`.
- Starting branch: `investigation/android-thread-shutdown`.
- Historical failing product revision: `5464c21e3107e3f1ce9c287b724829e2bb870c1d`.
- Historical package and runtime hashes are recorded in `evidence/INDEX.md`.

## Historical Observation

The prior clean API 30 ARM64 file-I/O shutdown probe produced one
`FORTIFY: pthread_mutex_lock called on a destroyed mutex` SIGABRT in `Thread-2`
out of ten runs. A worker-side debug call after the exit request was absent in
that clean reproducer. The exact native stack, operation, and mutex owner were
not captured. Normal exit, SQLite, active foreground worker, and permission
controls passed under the historical conditions. See copied evidence and the
source report noted in `evidence/INDEX.md`.

## Current Architecture and Comparison

`MainWindow.exit()` maps to native `tuMW_exit_i`, which clears `keepRunning`.
After the event loop returns, `exitProgram()` calls `destroyAll()` and then the
Android `privateExit()` path in `Launcher4A`.

`destroyAll()` calls `threadDestroyAll()`, sets `destroyingApplication`, runs
all finalizers, and destroys contexts. Android's `privateThreadDestroy()` does
not cancel or join. `threadDestroyAll()` clears each context's thread handle
after `threadDestroy()`, but that does not wait for the worker to finish.
`destroyContexts()` then removes each context, destroys `usageLock`, and frees
its heap. This leaves a plausible use-after-destroy window for worker code.

`runFinalizers()` invokes finalizers for objects in use and on the lock list.
The `File` finalizer closes an open file. The POSIX implementation of
`fileWriteBytes()` calls `fwrite()` using a copied `NATIVE_FILE` handle.
Concurrent finalizer close and worker write is a separate unsafe lifetime
window observed in the trace; it is not the owner of the destroyed mutex
identified below.

The relevant shutdown files compared with historical product revision
`5464c21e3107e3f1ce9c287b724829e2bb870c1d` have no material change to the
`MainWindow`, thread/context destruction, or Android exit ordering. The
identified relevant historical difference is the storage-permission helper
exposure in `File_c.h`; it does not alter `fileWriteBytes()`. Draft PR #571 and
#573 are absent from the common baseline. All executed I05 modes started on
common master without either overlay.

## Causal Assessment

The current-master uninstrumented failure reproduced on `Thread-2` with the
historical FORTIFY/SIGABRT signature, but its own native stack was not retained.
The deterministic diagnostic reproduction identifies the destroyed mutex as
the worker context's `usageLockMutex` and the failing operation as the
`pthread_mutex_lock()` in `executeMethod()` while releasing the context after
the Java `run()` method returns.

The proven order is: Android main-thread exit begins; `threadDestroyAll()` does
not cancel or join Android workers; finalizers and `destroyContexts()` run;
`deleteContext()` destroys the worker context's `usageLockMutex` and frees its
heap; the still-running worker resumes and locks that destroyed mutex. The
host-controlled barrier captured the context and mutex addresses, then released
the worker and reproduced FORTIFY at the same mutex. The matching tombstone
Build ID and disassembly map the lock to `executeMethod()+0x3970` and
`context + 0x610`. Detailed evidence is in
`evidence/causal-context-lock.md`.

The trace separately observed a file finalizer closing the file while the
worker wrote. The deterministic FORTIFY happened later, after the write loop,
at the context mutex. Concurrent file finalization remains an unsafe shutdown
ordering in the same scenario, but it is not the established owner of the
reported mutex. The earlier delayed-exit run remains scheduling-confounded and
is not evidence for or against the cause.

## Candidate Correction and Risk

The Android-only candidate counts VM-managed Java workers atomically from
before `pthread_create()` makes the worker runnable until the POSIX thread
wrapper has finished using its thread arguments and VM state. If
`destroyAll()` sees a live worker, it returns before `threadDestroyAll()`,
finalizers, context destruction, or global teardown. The existing Android
`privateExit()` then calls `System.exit(3)` as before. When the count is zero,
the existing cleanup path runs. No cancellation, join, global lock, sleep, or
unbounded wait was added; the non-Android branches preserve their prior
thread-count behavior.

The cause and teardown order are established by the diagnostic barrier. A
candidate diagnostic run with the active-thread guard recorded the cleanup
skip while the worker was live, then the worker destroyed its own context
after the host released it. The final production configuration has diagnostics
disabled and passed ten file-I/O shutdown cycles plus normal, active-worker,
SQLite, permission grant/denial, worker-requested exit, and concurrent repeated
exit requests. Artifact hashes and process IDs are in
`evidence/candidate-validation-results.json`.

This correction relies on immediate process termination when a worker remains
live. In that path it deliberately leaves native VM cleanup and application
finalizers to process reclamation, so an in-flight application write or other
finalizer-dependent work may not complete. This is limited to Android exit
with at least one live VM-managed worker; normal exit with no live workers
retains existing cleanup. The candidate introduces no self-join or lock-order
risk, but maintainers should retain the finalizer tradeoff in the release
decision.

## Scope and Issue #432

Issue #432 broadly covers thread/context/GC safety and recommends cooperative
Android shutdown. This candidate addresses the confirmed I05 destroyed-mutex
ordering only; it does not redesign general thread, context, or GC lifecycle.
The broader issue remains open for separate investigation.

## POSIX Candidate (PR #583)

- Product code was reviewed at `8c791d79e8400aa039cf3e1bcd7963db287a0269`;
  final PR head `a34e40194e42633f7e1e14241081e394b973c4e8` changes only the
  regression workflow trigger. Admission is reserved before creation and kept
  visible through publication; the lifecycle mutex is not held during Java
  work or joins. The reaper owns native worker records until successful
  `pthread_join`; worker-side context cleanup finishes before the native wrapper
  publishes completion. Drain closes admission, joins all workers and the
  reaper, and verifies no worker context remains before normal teardown.
- A join/condition failure or two-second drain timeout is not treated as
  termination: the code takes the process-exit fallback rather than finalizing
  VM resources or returning to a host that may unload the library. Linux and
  macOS validators exercised status 124 and the bounded interval; Android
  exercised process termination through its existing `System.exit(3)` path.
- Android baseline plus ten repeated runs preserved the exact 65,553-byte file
  (SHA-256 `1f0d3fdddd45f0983fb7c054c661f5f5b17efcd619ef782ae511cfad6bf17a2e`)
  and committed SQLite row with `integrity_check=ok`. The worker is released
  only after exit starts, then writes, flushes, closes, commits, and returns.
- Worker-requested exit, two concurrent exit requests, 8 churn workers, 8
  nested workers, `Vm.gc()`, and a 4,096-attempt admission race all passed on
  API 30 ARM64. Race admission was rejected at attempt 117 after shutdown.
- Grant and denial controls passed. Denial surfaced as TotalCross error code 1
  (`Operation not permitted`/EPERM), rather than the earlier probe's expected
  EACCES text; the denied path was handled and no external file was created.
- The clean API 30 graphics baseline failed before exit in Skia/EGL. The same
  callback path passed in a disposable integration using exact PR #571 and
  #573 heads. Neither unrelated change was applied to the candidate branch.
- Canonical hosted builds passed for Android, Linux x86_64/ARM64/ARM32,
  macOS ARM64, Windows Win32/I386, and iOS. Hosted deployed Linux/macOS
  validators passed. Windows runtime, pthread fault injection, and an
  embedded-host unload/repeated-start scenario were not run.
- No independent POSIX-off configuration exists: the compile-time selector is
  derived from platform macros. Windows/I386 compiled the legacy inactive path.
  The two-second grace period is bounded and tested, but its product policy and
  Android's exit-status contract still require maintainer acceptance. See
  `POSIX-FINAL-REPORT.md` for the recommendation.
