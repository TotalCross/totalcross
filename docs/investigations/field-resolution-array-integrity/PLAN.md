<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# TotalCross 7.3.0 — Issue #465 Investigation

This ExecPlan follows repository `AGENTS.md` and `.agent/PLANS.md`. The user-provided mission is authoritative for scope, the 180-minute wall-clock limit, and required outputs.

## Purpose / Big Picture

Establish whether valid instance fields or array state become corrupted after Java-to-TCZ conversion, identify the earliest proven divergence, and implement a minimal correction only if causal evidence supports it. End with a reproducible report and a candidate commit recommendation; do not create a PR or merge.

## Working Set and Resume Protocol

- `CHECKPOINT.md`: first read on resume; current milestone, revision, next safe action, and deferrals.
- `FINDINGS.md`: concise factual observations and hypothesis disposition.
- `TEST-MATRIX.md`: structural case inventory and per-case result.
- `evidence/INDEX.md`: authoritative command outcomes, artifact paths, and hashes; consult selectively.
- `FINAL-REPORT.md`: fill at closeout after reconciling all mission requirements.
- Immutable or bulky outputs, when needed, live in `evidence/`; do not commit generated binaries or crash dumps.

## Progress

- M0–M6 complete: the minimal case, benchmark-shaped `MemorySampler`, and field-category/class matrix pass on JavaSE and current/v7.2.2/historical TCZ conversion. The hosted deployed probe passes on Linux x86_64, macOS ARM64, and Windows Win32. Historical app startup was attempted but the field/array self-test was blocked before its assertions. PR #585 owns the permanent test/CI changes and passed a focused final-head workflow dispatch; no production correction is supported.

## Current Architecture and Scope

The local investigation can exercise JavaSE reference behavior, converter tests, class-file inspection, and TCZ metadata. Hosted GitHub CI is required for native desktop runtime validation. Do not run local native desktop builds, Windows AMD64 release validation, remote Android, iOS, or performance benchmarks.

## Plan of Work

1. **M1 — Reproduction and controlled reduction:** establish JavaSE reference results, compile/deploy the supplied minimal nested-class case, compare current master with v7.2.2 where practical, and use the historical revision as positive control if obtainable. If it passes, recover complexity from the benchmark incrementally.
2. **M2 — Structural isolation:** exercise the field/type/order/class/instance matrix in `TEST-MATRIX.md`; identify the smallest condition that fails.
3. **M3 — Class and field representation:** inspect source class files with `javap -c -v`, trace converter layout and TCZ serialization, and compare semantic field/category/offset correspondence.
4. **M4 — Runtime resolution and object integrity:** only if metadata is correct, trace VM lookup, bound-field state, references, and array headers; examine exception or GC paths only with evidence.
5. **M5 — Candidate correction:** make the smallest causally supported change and add focused regression coverage; validate proportionally and use hosted desktop CI for native behavior when required.
6. **M6 — Dependency and consolidation:** assess #464, #432, and I05 overlap from independent evidence; complete the report and recommended commit list.

## Surprises & Discoveries

- The current checkout is locally dirty and on a different commit; it is not being used.
- At baseline capture, `origin/master` was the exact common revision supplied to the independent #464 investigator.
- The minimal class and historical `MemorySampler` shape convert to the expected TCZ field categories on all three source revisions. This does not prove runtime binding or array-header integrity.
- GitHub requires a manual workflow trigger to exist on the default branch. The branch's existing `merge.yml` dispatch will call the existing native-startup reusable workflow without a PR or a default-branch change.
- Hosted CI run `46844026769` passed the current field-array probe on all three requested desktop targets. Linux's five path cases and file/SQLite/JPEG controls passed; macOS's normal/symlink cases passed; Windows Win32 returned exit code 0 and its deployed VM hash matched the build artifact.
- PR #585's final head `a86f510bb853bab6ca357cfb33ebe26552269547` passed focused run `46933025713`, including controlled failure propagation on all three targets and PE32/I386 identity checks on Windows. Its `[skip ci]` commits leave no PR-attached check suite; the PR remains draft for maintainer review.
- The exact historical benchmark was compiled/deployed from archived SDK artifacts in hosted runs. Its old VM stopped while creating the UI chime file; the current VM with that old deployment could not load `RuntimeConfigurationStartup`. Neither attempt reached the field/array assertions, so this is a blocked reproduction and not a product failure.

## Decision Log

- All work belongs in `/Users/flsobral/.codex/worktrees/field-resolution-array-integrity` on `investigation/field-resolution-array-integrity`; preserve the existing main checkout and other worktrees.
- The issue description is discovery context, not proof that current master still fails. Keep field resolution, invalid array lengths, and post-exception failures as separate hypotheses until evidence links them.
- Do not import another agent's unapproved patch.
- `evidence/INDEX.md` is the authoritative compact record for M1–M3 commands, source/TCZ hashes, and ignored full logs. Read its relevant entries when resuming.

## Validation and Acceptance

Acceptance is the mission's M1–M6 criteria: exact starting/final revisions; historical/current reproduction outcomes; minimal structural condition; Java and TCZ field correspondence; runtime-resolution and invalid-array explanation when established; confirmed/discarded hypotheses; regression tests and platform results; #464 relationship; limitations; and a 7.3.0 recommendation. Record each result as PASS, FAIL, BLOCKED, NOT_RUN, or NOT_APPLICABLE. Select the smallest adequate local validation; hosted CI covers native desktop targets.

## Risks and Open Questions

- The current reduced and deployed probes did not reproduce the historical defect. The exact historical benchmark was attempted with archived native artifacts but did not reach its field/array assertions because of startup/compatibility blockers.
- The issue-era official artifacts on Actions run `34860170844` were retrieved and metadata-verified. Runtime execution was attempted; see the startup blockers above and `evidence/INDEX.md`.
- Invalid array length may be a downstream symptom of a wrong field/object reference.
- #464 may affect one symptom without explaining field lookup.

## Idempotence and Recovery

The investigation worktree and branch are exclusive. Preserve unrelated data. Keep build, deployment, temporary, and evidence outputs beneath worktree-specific directories. Do not use destructive Git commands or clean shared caches. Before push, verify the branch head and remote branch; retry by fast-forwarding only this branch.

## Outcomes & Retrospective

The reduced JavaSE/converter cases preserve the tested field layout, and the current hosted native probe passes. This is `NOT_REPRODUCED`, not proof the historical defect is fixed: the exact benchmark app did not reach its field/array assertions on either historical or current native binaries. Issue #464 explains a separate long-constant conversion bug; no causal link to missing fields or invalid array lengths was found. Permanent regression coverage resides on PR #585's test branch, while this branch retains the issue report, evidence, and historical harness.

## Revision Note

M0–M6 and PR #585 homologation evidence are recorded. The investigation branch retains the report, evidence, and historical harness; the permanent test/CI changes remain on PR #585. The closeout message records the final pushed branch head and verification.
