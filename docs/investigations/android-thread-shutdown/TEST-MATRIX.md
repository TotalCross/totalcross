<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Test Matrix

Results use `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`, or `NOT_APPLICABLE`.
Diagnostic and production-configuration results must be listed separately.

| Scenario | Common master | Diagnostic | Candidate production | Notes |
| --- | --- | --- | --- | --- |
| Clean historical file-I/O shutdown reproducer | FAIL | FAIL | NOT_RUN | Common master: uninstrumented 1/1 abort; diagnostic barrier deterministically aborts on the same context mutex |
| Normal `MainWindow.exit()` | PASS | NOT_RUN | NOT_RUN | Common master: 1 run |
| Repeated startup and graceful termination | NOT_RUN | NOT_RUN | NOT_RUN | |
| Exit during active file writes | NOT_RUN | NOT_RUN | NOT_RUN | |
| Exit during flush or close | NOT_RUN | NOT_RUN | NOT_RUN | If implicated |
| Exit with active Java worker | PASS | NOT_RUN | NOT_RUN | Common master: worker ready, then user tap exit |
| Exit during SQLite activity | PASS | NOT_RUN | NOT_RUN | Common master: 1 run |
| Exit after permission grant or denial | PASS / NOT_RUN | NOT_RUN | NOT_RUN | Grant passed; denial not run |
| Background/foreground followed by exit | NOT_RUN | NOT_RUN | NOT_RUN | Independent EGL issue may block |
| Repeated exit requests | NOT_RUN | NOT_RUN | NOT_RUN | |
| Worker-requested exit | NOT_RUN | NOT_RUN | NOT_RUN | If supported by existing contract |
| Hosted Linux x86_64 compile/link | NOT_RUN | NOT_RUN | NOT_RUN | Only if shared native code changes |
| Hosted macOS ARM64 compile/link | NOT_RUN | NOT_RUN | NOT_RUN | Only if shared native code changes |
| Hosted Windows Win32/I386 compile/link | NOT_RUN | NOT_RUN | NOT_RUN | Only if shared native code changes |

Record process identity, exit behavior, thread completion, destroyed-mutex
signature, resource order, unexpected delay, artifact hashes, and the exact
baseline/integration configuration for every executed scenario in
`evidence/INDEX.md` and a compact result file.
