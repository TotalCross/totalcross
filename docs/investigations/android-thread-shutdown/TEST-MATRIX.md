<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Test Matrix

Results use `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`, or `NOT_APPLICABLE`.
Diagnostic and production-configuration results must be listed separately.
The first matrix below is the earlier Android-only candidate; it is historical
and does not validate the POSIX implementation in PR #583.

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

## POSIX Candidate — PR #583

Candidate product code is `8c791d79e8400aa039cf3e1bcd7963db287a0269`;
final PR head `a34e40194e42633f7e1e14241081e394b973c4e8` only adds manual
dispatch to the regression workflow. Full identities and evidence paths are in
`evidence/posix-homologation-results.json`.

| Scenario | Result | Evidence / notes |
| --- | --- | --- |
| Android API 30 ARM64 build | PASS | Candidate AAB hash recorded in result JSON. |
| Exact file data, flush/close, committed SQLite | PASS | Baseline + 10 cycles; 65,553 bytes with identical SHA-256; SQLite integrity `ok`, committed row matches. Exit begins with file and transaction open; worker completes write, flush, close, and commit during drain. |
| Normal shutdown and finalizer | PASS | Finalizer marker observed in baseline, worker-requested, concurrent-exit, and admission-race runs; 8 churn and 8 nested workers plus `Vm.gc()`. |
| Worker-requested exit | PASS | Worker invokes `MainWindow.exit()`; cleanup/persistence complete. |
| Concurrent exit requests | PASS | Two workers request exit; cleanup/persistence complete. |
| Admission race | PASS | Up to 4,096 starts raced shutdown; admission closed and rejected at attempt 117; drain and persistence completed. |
| Blocked worker timeout | PASS | Fail-closed process termination at 2.181 s; no worker release, committed tail, or finalizer; partial file and prior SQLite/settings state recover on restart. Android exposes the existing `System.exit(3)` process path, not a distinct observed native exit status. |
| Normal restart/settings | PASS | Persisted setting verified after normal exit and after timeout restart. |
| External storage grant | PASS | Granted app-op wrote expected external file. |
| External storage denial | PASS | UI/app-op denial produced `Error Code: 1 - Operation not permitted` (EPERM); app handled it and shut down; file absent. |
| Background/foreground | PASS | Disposable integration with #571 `3a200e50cb9a2a49e7f95a68377a45cf938433f8` and #573 `75ddcf43065bed7fa052bcbc913371c362b3f63c`; callbacks, worker drain, exact persistence, and no graphics crash. |
| Linux x86_64/macOS ARM64 deployed runtime | PASS | Native startup regression run `46938095297`; both validator jobs passed, including cooperative shutdown and bounded-timeout checks. |
| Linux x86_64, Linux ARM64/ARM32, Android, macOS ARM64, Windows Win32/I386, iOS compile/link | PASS | Canonical Merge flow `46937956085`; all applicable jobs passed. `linux-arm32v7-cross` remains intentionally skipped by workflow policy. |
| Windows Win32/I386 runtime | NOT_RUN | Existing Windows backend was unchanged; hosted runtime was not available in this run. |
| POSIX backend disabled on a POSIX target | NOT_APPLICABLE | `TC_POSIX_WORKER_LIFECYCLE` is derived from target OS and is always enabled on POSIX/Android. The inactive Windows/I386 branch compiled successfully. |
| Pthread create/join fault injection; embedded host unload/repeated start | NOT_RUN | Code-reviewed fail-closed paths; no deterministic fault harness or embedded-host runtime was available. |
| Broader issue #432 thread/GC safety | NOT_APPLICABLE | This PR addresses shutdown lifetime only; see `POSIX-FINAL-REPORT.md`. |
