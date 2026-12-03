<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# macOS ARM64 Worker Context Crash Investigation — Final Report

**Status: IN PROGRESS.** This file is not a release recommendation.

## Revisions and Build Identity

To be completed with the exact A/B/C source revisions, SDK/VM/launcher hashes,
Mach-O UUIDs, architecture and matching symbols.

## Failure Classifications

| Failure | Reproduction status | Source class | Cause |
|---|---|---|---|
| A — admission-race missing markers | NOT_RUN in matched matrix | UNKNOWN | Unknown |
| B — concurrent exit status -10 | NOT_RUN in matched matrix | UNKNOWN | Unknown |
| C — concurrent exit SIGSEGV | Historical failure; matched matrix NOT_RUN | UNKNOWN | Unknown |

## Native Evidence and Causal Analysis

Pending controlled capture and A/B/C comparison.

## Correction and Regression Tests

No production correction proposed until causal evidence exists.

## CI and Recommendations

Pending. Final recommendations must separately cover PR #583, PR #587, the
TotalCross 7.3.0 release, and whether a separate issue/correction is needed.

## Limitations

No native stack has been captured in the historical runs. The historical
instrumented and uninstrumented runs use different product revisions.
