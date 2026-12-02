<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# Test Matrix

Use known expected values and preserve exact class, SDK, converter, and TCZ identities for each run. Do not infer deployment behavior from JavaSE alone.

| Case | Dimensions | Expected assertion | Status | Evidence |
|---|---|---|---|---|
| JavaSE minimal | Nested static class; object/long arrays; int and small long fields; repeated writes | lengths 64, initial count 0, exact identity/content/value after writes | PASS | `evidence/reproducers/FieldArrayRepro.java`; output and hash in `evidence/INDEX.md` |
| Current master converter | Same nested issue shape through Java compile and TCZ conversion | Correct owner/name symbols and field categories | PASS (TCZ); NOT_RUN (native) | Current TCZ SHA and parser record in `evidence/INDEX.md` |
| v7.2.2 converter | Same nested issue shape | Correct owner/name symbols and field categories | PASS (TCZ); NOT_RUN (native) | TCZ SHA in `evidence/INDEX.md` |
| Historical issue-era converter/source control | Same nested issue shape at `abd74a8` | Establish source/TCZ metadata; native positive control requires historical runtime execution | PASS (TCZ); BLOCKED (native assertions) | TCZ matches v7.2.2; startup blocked before the field/array assertions; exact identity in `evidence/INDEX.md` |
| Historical benchmark native attempt | Exact `ImageScrollRealWorkloadBenchmarkApp` and old/current Linux native artifacts | Reach self-test field/array assertions and compare field values | BLOCKED | Old VM stopped during `Resources.uiStyleChanged` file creation; current VM with old deployment missed `RuntimeConfigurationStartup`; run `46933669138` |
| Scalar categories | int, long, double, object; mutable/final; static/instance | Exact known sentinels | PASS (JavaSE/TCZ); NOT_RUN (native) | `FieldMatrixModel.java`; metadata in `evidence/INDEX.md` |
| Arrays | Object and primitive arrays, fixed lengths, identity, contents | Exact class, length, identity, and values | PASS (JavaSE/TCZ); NOT_RUN (native) | Minimal, MemorySampler, and matrix records in `evidence/INDEX.md` |
| Layout ordering | Mixed categories, declaration permutations, neighboring sentinels | Each source field maps to its category and symbol | PASS (JavaSE/TCZ); NOT_RUN (native) | `FieldMatrixApp.java`; matrix TCZ hashes in `evidence/INDEX.md` |
| Class structure | Nested/top-level, inheritance, hidden same-name fields | Owner-aware lookup and inherited layout work | PASS (JavaSE/TCZ); NOT_RUN (native) | Matrix TCZ records in `evidence/INDEX.md` |
| Resolution reuse | Repeated access; distinct instances/runtime classes; method boundaries | No stale/wrong binding; each instance remains isolated | PASS (JavaSE); NOT_RUN (native binding cache) | Matrix fixture and VM path notes in `FINDINGS.md` |
| Exception path | Catch exception, then access fields; only after baseline passes | Receiver and field state remain correct | NOT_RUN | — |
| GC path | Only if allocation/lifetime evidence warrants it | Relevant references remain valid | NOT_APPLICABLE | No allocation/lifetime symptom was demonstrated; no GC path was tested. |
| Cross-platform native CI | Linux x86_64, macOS ARM64, Windows Win32/I386 via PR #585's focused workflow | Deployed issue-shaped regression passes; forced assertion exits nonzero without a completion marker | PASS | Runs `46844026769`, `46845369669`, and exact PR-head run `46933025713`; all three desktop runtimes passed |

## Result rules

Record each run as PASS, FAIL, BLOCKED, NOT_RUN, or NOT_APPLICABLE, including a short reason for non-runs and an evidence-index entry. Keep structural cases independent from benchmark workloads.
