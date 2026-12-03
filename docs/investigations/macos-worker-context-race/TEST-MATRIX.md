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
| S1 rapid create/natural completion | NOT_RUN | NOT_RUN | NOT_RUN | All workers complete before exit |
| S2 nested create/natural completion | NOT_RUN | NOT_RUN | NOT_RUN | All nested workers complete before exit |
| S3 create plus GC/allocation pressure | NOT_RUN | NOT_RUN | NOT_RUN | Workers complete; no collection/lifetime fault |
| S4 create plus file/SQLite operations | NOT_RUN | NOT_RUN | NOT_RUN | Exact file and committed database state before exit |
| S5 combined create, nesting, GC and I/O | NOT_RUN | NOT_RUN | NOT_RUN | All workers complete; persistence checked |
| S6 concurrent exit requests | NOT_RUN | NOT_RUN | NOT_RUN | Record request ordering and actual process status |
| S7 admission racing with shutdown | NOT_RUN | NOT_RUN | NOT_RUN | A is not required to implement B/C admission semantics |

Historical observations are separate from this matched matrix: C had a 19th
concurrent-exit attempt with status -11; the instrumented POSIX run passed 30
concurrent-exit and 30 admission-race attempts. See `evidence/INDEX.md`.

Before each assertion, record child exit status, wall time, timeout state,
ordered markers, output bytes, and SQLite integrity. Missing readiness markers
must be retained as a pre-readiness failure; do not assert a shutdown contract
that was never reached. For S1–S5, wait for natural completion before asking
the app to exit.

The shared probe source is compiled once per hosted job against the SDK built
from the selected product revision; the deployed VM and Launcher come from the
same canonical build. Build provenance must match the exact selected A/B/C
commit for both SDK and native artifacts. S1–S5 each run once, followed by the
requested S6/S7 repetitions. S7 on A records behavior without enforcing the
closed-admission contract. All rows remain `NOT_RUN` until the hosted results
and their artifact identities are reviewed.
