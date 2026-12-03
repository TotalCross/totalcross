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

No failure has a captured native stack. No hypothesis is confirmed. Do not
classify any run as proof that the race is absent.
