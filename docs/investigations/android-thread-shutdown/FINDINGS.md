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
Concurrent finalizer close and worker write is another plausible lifetime
violation. The common-master file-I/O probe did fail during a 1 MiB write, but
the reported mutex address has not yet been matched to either owner.

The relevant shutdown files compared with historical product revision
`5464c21e3107e3f1ce9c287b724829e2bb870c1d` have no material change to the
`MainWindow`, thread/context destruction, or Android exit ordering. The
identified relevant historical difference is the storage-permission helper
exposure in `File_c.h`; it does not alter `fileWriteBytes()`. Draft PR #571 and
#573 are absent from the common baseline. All executed I05 modes started on
common master without either overlay.

## Causal Assessment

The current-master failure is reproduced once on the clean historical fixture
and retains the same FORTIFY/SIGABRT signature. It occurs on `Thread-2` while
the probe reports `WRITE_BEGIN`; this establishes timing correlation only. The
mutex owner, native frame, and exact lock call remain unknown. Context
`usageLock` teardown and concurrent `FILE` finalization remain competing
hypotheses. A delayed-exit experiment without a deterministic worker barrier
did not reproduce and is scheduling-confounded; it is neither fix evidence nor
evidence against either hypothesis.

## Scope and Issue #432

Issue #432 broadly covers thread/context/GC safety and recommends cooperative
Android shutdown. The I05 signature is a narrower observed destroyed-mutex
abort. Whether they share a specific cause remains unproven.
