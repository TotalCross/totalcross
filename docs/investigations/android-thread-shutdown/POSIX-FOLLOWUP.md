<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Follow-up candidate — shared POSIX worker shutdown

This is a new, unvalidated candidate, superseding the Android-only production
patch 189bb9bc in the investigation branch. The prior causal evidence and
Android candidate results remain historical and must not be attributed to this
revision.

## Design

- A process-lifetime POSIX mutex serializes admission and shutdown.
- A start reservation covers creation and publication; a worker record covers
  execution through the native wrapper's return. A native reaper joins
  completed workers and releases records. The shutdown owner never joins
  an active worker or cancels one.
- The gate closes before appEnding/onExit; existing workers can stop naturally
  in response to application shutdown signals. No new Java interrupt API.
- A nominal 2-second drain budget (monotonic clock plus finite polling)
  precedes event, settings, finalizer, context and global destruction.
  Native reaper completion is observed before joining the reaper itself.
- Timeout, failed join or remaining worker context: do not run destructive
  cleanup or return to the launcher. Android retains its existing Java exit
  path with a native exit fallback. Other POSIX launchers fail closed through
  _exit (124 when the requested exit code is zero); this intentionally does
  not promise pending write/finalizer completion or reboot on timeout.
  Linux/macOS launchers dlclose the VM after return; the iOS host normally
  exits after startProgram returns. Embedded/custom host behavior needs
  explicit review. No Windows backend changes.
- This covers VM-managed Java workers, not arbitrary native/JNI callbacks.
  Inspect their lifecycle and the native exit handoff before approval.

## Validation gate (all NOT_RUN on this new candidate)

Use the clean PR head, exact source/SDK/VM provenance, local ARM64 Android
emulator and hosted desktop CI only. Preserve the old deterministic causal
evidence; no need to repeat the historical investigation.

1. Baseline deterministic I05 barrier and candidate ordering: context/lock
   remains live until worker return, join precedes finalizers and context
   destruction. Verify default-off build separately.
2. Cooperative onExit signaling, successful short worker drain with finalizers
   and settings preserved; blocked worker timeout with no destructive cleanup,
   bounded elapsed time and platform exit status; admission rejection from
   onExit and while draining, including a creation/publication race.
3. Rapid create/return, nested starts, failed pthread_create and context
   allocation, repeated exit, worker-requested exit, multiple workers,
   GC pressure and short-lived thread churn; verify reaping, object rooting,
   thread count and no self-join, deadlock or leaked joinable threads.
4. Exact file bytes and close/flush persistence on successful drain; SQLite
   committed data and integrity_check after restart; in-flight transaction
   rollback/recovery on timeout. Do not claim unfinished writes persisted.
5. Android API 30 ARM64, 10 clean write-shutdown cycles, normal exit/restart,
   permission grant/denial, flush/close barrier, SQLite, worker-requested and
   concurrent exit. Background/foreground only on an explicitly identified
   integration with #571/#573 if baseline remains blocked by graphics.
6. Linux x86_64 and macOS ARM64 deployed equivalents via hosted CI, using the
   #465 infrastructure where applicable. Verify launcher exit status and
   successful dlclose only after native joins. Windows I386 compile/runtime
   regression (legacy backend unchanged); Linux ARM32/ARM64 and iOS compile
   compatibility, no iOS functional claim.
7. Review non-managed native/JNI callbacks, partial startup, onExit semantics,
   shutdown reentrancy and fallback host contract. Verify reaper join cannot
   introduce unacceptable wait, including native TLS cleanup. Fix only
   demonstrated deficiencies. No general GC redesign.
8. Keep diagnostic hooks out of the PR or default-off. Document tests and
   limits with exact SHAs; no merge, release, or issue closure.

The 2-second grace period and fail-closed exit status are candidate policy
choices, subject to maintainer review. A process exit without cleanup is a
fallback, not a promise of graceful shutdown.
