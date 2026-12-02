<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# Test Matrix

Use known expected values and preserve exact class, SDK, converter, and TCZ identities for each run. Do not infer deployment behavior from JavaSE alone.

| Case | Dimensions | Expected assertion | Status | Evidence |
|---|---|---|---|---|
| JavaSE minimal | Nested static class; object/long arrays; int and small long fields; repeated writes | lengths 64, initialized count 0, exact identity/content/value after writes | NOT_RUN | — |
| Current master minimal | Same as issue reproducer through conversion/deployment | Output matches JavaSE | NOT_RUN | — |
| Historical product/source control | Historical SDK/source when available | Reproduce or record unavailable | NOT_RUN | — |
| Scalar categories | int, long, double, object; mutable/final; static/instance | Exact known sentinels | NOT_RUN | — |
| Arrays | Object and primitive arrays, fixed lengths, identity, contents | Exact runtime class, length, identity, and values | NOT_RUN | — |
| Layout ordering | Mixed categories, declaration permutations, neighboring sentinels | Each source field maps to its own value/offset | NOT_RUN | — |
| Class structure | Nested/top-level, inheritance, hidden same-name fields | Owner-aware lookup and inherited layout work | NOT_RUN | — |
| Resolution reuse | Repeated lookup; distinct instances and runtime classes; method boundaries | No stale/wrong bound entry; each instance remains isolated | NOT_RUN | — |
| Exception path | Catch exception, then access fields; only after baseline passes | Receiver and field state remain correct | NOT_RUN | — |
| GC path | Only if allocation/lifetime evidence warrants it | Relevant references remain valid | NOT_APPLICABLE_PENDING | — |
| Cross-platform native CI | macOS ARM64, Linux x86_64, Windows Win32/I386 via existing workflow | Focused regression succeeds on supported targets | NOT_RUN | — |

## Result rules

Record each run as PASS, FAIL, BLOCKED, NOT_RUN, or NOT_APPLICABLE, including a short reason for non-runs and an evidence-index entry. Keep structural cases independent from benchmark workloads.
