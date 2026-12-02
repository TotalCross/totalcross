<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Test Matrix

Results use `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`, or `NOT_APPLICABLE`.
Diagnostic and production-configuration results must be listed separately.

| Scenario | Common master | Diagnostic | Candidate production | Notes |
| --- | --- | --- | --- | --- |
| Clean historical file-I/O shutdown reproducer | FAIL | FAIL | PASS | Common master uninstrumented: 1/1 abort. Diagnostic barrier: exact mutex abort. Candidate production: 10/10 no FORTIFY. |
| Candidate diagnostic guard ordering | NOT_RUN | PASS | NOT_RUN | Earlier diagnostic guard build logged cleanup skip with worker live; worker then destroyed its own context. |
| Normal `MainWindow.exit()` | PASS | NOT_RUN | PASS | Baseline 1/1; candidate production 3/3. |
| Repeated startup and graceful termination | NOT_RUN | NOT_RUN | PASS | Candidate normal-exit probe 3/3; PIDs and logs in `candidate-validation-results.json`. |
| Exit during active file writes | NOT_RUN | NOT_RUN | PASS | Candidate production file-I/O probe 10/10; each run exited while worker was in its write loop. |
| Exit during flush or close | NOT_RUN | NOT_RUN | NOT_RUN | No separate active flush/close barrier; the file-I/O probe requests exit during writes. |
| Exit with active Java worker | PASS | NOT_RUN | PASS | Baseline 1 run; candidate UI exit with active worker 1 run. |
| Exit during SQLite activity | PASS | NOT_RUN | PASS | One run on each configuration. |
| Exit after permission grant | PASS | NOT_RUN | PASS | One run on baseline and candidate. |
| Exit after permission denial | NOT_RUN | NOT_RUN | PASS | Candidate receives expected EACCES, requests exit, and exits without FORTIFY. |
| Background/foreground followed by exit | NOT_RUN | NOT_RUN | BLOCKED | Candidate attempt hit independent Skia/EGL SIGSEGV in `TC Event Thread` before I05 exit. |
| Repeated exit requests | NOT_RUN | NOT_RUN | PASS | Two ready Java workers issued concurrent `MainWindow.exit()` requests; process exited without FORTIFY. |
| Worker-requested exit | NOT_RUN | NOT_RUN | PASS | One worker issued `MainWindow.exit()`; process exited without FORTIFY. |
| Hosted Linux x86_64 compile/link | NOT_RUN | NOT_RUN | NOT_RUN | All changed code is Android-guarded; no scoped desktop-only dispatch was available. |
| Hosted macOS ARM64 compile/link | NOT_RUN | NOT_RUN | NOT_RUN | All changed code is Android-guarded; no scoped desktop-only dispatch was available. |
| Hosted Windows Win32/I386 compile/link | NOT_RUN | NOT_RUN | NOT_RUN | Non-Android thread-count branch is unchanged; no scoped desktop-only dispatch was available. |

Record process identity, exit behavior, thread completion, destroyed-mutex
signature, resource order, unexpected delay, artifact hashes, and the exact
baseline/integration configuration for every executed scenario in
`evidence/INDEX.md` and a compact result file.
