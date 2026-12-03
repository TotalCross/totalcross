<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Findings

## Confirmed Observations

1. Admission-race failure A is a failed macOS run on PR #583 revision
   `50e8df2629272e7a899b27447a692aeb550a91ee`. The log ends after
   `TC_ADMISSION_RACE_REJECTED attempts=61`; expected onExit, worker completion
   and finalizer markers are missing. The validator checked markers before
   process status, so this excerpt does not establish why they are absent.
2. Failure B returned `-10` in concurrent exit before the worker-ready barrier
   and before exit requests were observed. The available evidence is consistent
   with SIGBUS but does not prove its cause.
3. Failure C is an uninstrumented integrated run: attempt 19 returned `-11`
   after 1.023 seconds, before `TC_WORKER_READY`; only `TC_STARTUP_MARKER` was
   captured and the output file contained its 17-byte initial prefix.
4. The instrumented POSIX candidate passed 30 concurrent-exit and 30
   admission-race repetitions. It is a different product revision and adds
   Java probe diagnostics; this does not isolate instrumentation as the reason
   for the different outcomes.
5. The clean integrated candidate's canonical build passed; its hosted macOS
   deployed runtime failed, while its Linux and Windows runtime controls
   passed.
6. The failed C process record contains exit code `-11` after 1.023 seconds
   with only `TC_STARTUP_MARKER`. Its artifact has no crash report or dSYM.
   The matching canonical C Release dylib has UUID
   `7B6D70BD-5507-3877-BE33-64AAE92CDE27` but no DWARF entries. M2 therefore
   requires a symbol-enabled, still-optimized build and fresh failure capture.
7. The first hosted matrix dispatches failed while evaluating reusable-workflow
   inputs: the caller sent numeric repetition values where the reusable inputs
   were resolved as strings. GitHub annotations named `merge.yml` lines 54–55
   and reported `Unexpected value '30'`. They produced no native builds or
   runtime observations. Commit `7153a03ee` formats the values as strings.
8. Corrected A run `47044085809` passed S1–S5. Its S6 process returned 0 after
   1.340 s, logged `TC_ON_EXIT_RELEASE_SENT`, but did not log
   `TC_WORKER_WRITE_COMPLETE`; the retained worker file was 17 bytes. The
   runner's initial `observed-failure` label came from applying the B/C drain
   assertion to baseline A. Treat this as an observation of A's pre-fix exit
   behavior, not as a native crash.
9. B run `47044527727` reproduced SIGSEGV-compatible status `-11` on S7 attempt
   26 of 30 in 0.821 s. C run `47044545244` reproduced it on attempt 19 of 30
   in 0.873 s. Each raw log contains `TC_PATH_MARKER` and `TC_STARTUP_MARKER`,
   but no `TC_WORKER_READY`; both saved file prefixes are 17 bytes. Neither
   artifact contains `.ips` or `.crash`, and the native fault has no stack yet.
   Each run passed all S1–S6 attempts and 29 other S7 attempts.
10. In S7, `ShutdownWorker` and `AdmissionRaceWorker` start before the main
    thread prints `TC_WORKER_READY`. The probe requests exit only after that
    barrier. The B/C crashes have no `TC_WORKER_READY` or exit-request markers,
    so these observations occurred before the probe requested shutdown. This
    is an inference from the probe's ordering; it does not identify the fault.
11. The implicated POSIX lifecycle files are identical between B and C. A to B
    changes `startup.c`, `context.c`, `tcthread.c`, `tcthread.h`, and
    `posix/tcthread_c.h` (320 insertions, 67 deletions); B to C has no diff in
    those files. The shared change is a candidate area, not causal evidence.
12. Symbol-enabled B diagnostic run `47046464198` passed S1-S5, all 30 S6
    attempts, and all 30 S7 attempts. Its LLDB replay printed the worker-ready,
    shutdown, write-complete and finalizer markers, then the application exited
    with status 0.
    No stop reason, fault address, thread stacks or register dump were captured.
13. The LLDB JSON initially said `captured-fault` because its parser matched
    `SIGBUS` and `SIGSEGV` in LLDB's signal-configuration table. The raw log
    shows a normal application exit. The parser now requires an actual LLDB
    process stop reason. The five-replay hosted path has not yet been exercised.

## Source Comparison

The comparison is pinned to:

- A, original master: `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- B, A plus POSIX product correction: `e152abe8bd8c0f76d013b7372e1551a8456421ac`.
- C, clean integration: `b492090f23d7755f9a92b9268207ed6c591dd284`.

The POSIX correction introduces a process-lifetime admission gate, start
reservations, worker records, a native reaper, bounded worker drain, and
fail-closed timeout behavior. It also changes Android and POSIX context cleanup
ordering under `TC_POSIX_WORKER_LIFECYCLE`. No causal link to any macOS crash is
established yet.

## Hypotheses (Unconfirmed)

- Worker context or Java thread state is published before all roots/fields are
  stable, or is removed while GC or another worker can still access it.
- Nested thread creation races with native record publication or reaping.
- Concurrent exception construction or exit requests touch invalid context
  state before the explicit worker-ready barrier.
- The shared POSIX shutdown change changes startup or native lifecycle timing,
  but the failure precedes the observed worker-ready marker.
- A macOS launcher/runtime issue or another integration component causes a
  separate failure.

## Causal Status

No failure has a captured native stack. The single symbolized B replay did not
reproduce the fault; this does not establish that the race is absent. No
hypothesis is confirmed and no production change is justified.
