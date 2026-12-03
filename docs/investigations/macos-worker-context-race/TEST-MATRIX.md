<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Controlled Reproduction Matrix

All native runs use hosted macOS ARM64 GitHub Actions. Use the same Java source,
test inputs, SDK/compiler configuration, deploy process and runtime assertions
for A/B/C where compatible. Record SDK/VM/launcher hashes and UUIDs before
interpreting a result.

Configurations:

- A: master `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- B: A plus POSIX product correction
  `e152abe8bd8c0f76d013b7372e1551a8456421ac`.
- C: clean integration `b492090f23d7755f9a92b9268207ed6c591dd284`.

| Scenario | A | B | C | Assertion boundary |
|---|---|---|---|---|
| S1 rapid create/natural completion | PASS | PASS | PASS | All workers complete before exit |
| S2 nested create/natural completion | PASS | PASS | PASS | All nested workers complete before exit |
| S3 create plus GC/allocation pressure | PASS | PASS | PASS | Workers complete; no collection/lifetime fault |
| S4 create plus file/SQLite operations | PASS | PASS | PASS | Exact file and committed database state before exit |
| S5 combined create, nesting, GC and I/O | PASS | PASS | PASS | All workers complete; persistence checked |
| S6 concurrent exit requests | OBSERVED: exit 0, 17-byte file | PASS 30/30 | PASS 30/30 | A is observational without B/C's drain contract |
| S7 admission racing with shutdown | OBSERVED, no contract | FAIL: 29/30; one `-11` at attempt 26 | FAIL: 29/30; one `-11` at attempt 19 | A is not required to implement B/C admission semantics |

Historical observations are separate from this matched matrix: C had a 19th
concurrent-exit attempt with status -11; the instrumented POSIX run passed 30
concurrent-exit and 30 admission-race attempts. See `evidence/INDEX.md`.

The optimized B diagnostic run `47046464198` passed S1-S5 and all 30 S6/S7
attempts. Its single LLDB replay reached every shutdown marker and exited 0,
without a native stop reason or stack. The original JSON parser incorrectly
classified LLDB's signal-configuration table as a crash. The parser now
requires an actual process stop reason and the manual route requests five
bounded replays; that revised route has not run on hosted macOS yet.

Before each assertion, record child exit status, wall time, timeout state,
ordered markers, output bytes, and SQLite integrity. Missing readiness markers
must be retained as a pre-readiness failure; do not assert a shutdown contract
that was never reached. For S1–S5, wait for natural completion before asking
the app to exit.

Run A `47044085809` used one S6 and one S7 attempt; B `47044527727` and C
`47044545244` used 30 each. The first A runner record incorrectly applied the
B/C drain assertion to S6; the raw status, markers and 17-byte output are
retained and classified here as an observation. The shared probe source is
compiled once per hosted job against the SDK built from the selected product
revision; the deployed VM and Launcher come from the same canonical build.
Build provenance must match the exact selected A/B/C commit for both SDK and
native artifacts. S1–S5 each run once, followed by the
requested S6/S7 repetitions. S7 on A records behavior without enforcing the
closed-admission contract. B and C each crashed before `TC_WORKER_READY` in one
S7 attempt; because exit is requested only after that barrier, these crashes
occurred before requested shutdown. Neither run retained a `.ips` or `.crash`,
so the native fault is still unsymbolized. Exact run and artifact identities
are in `evidence/INDEX.md`.
