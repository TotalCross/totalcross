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

- M0–M3 complete: the small-long minimal case, historical benchmark-shaped `MemorySampler`, and a field-category/class matrix pass on JavaSE and in current/v7.2.2/historical TCZ conversion. Semantic field categories and owner/name symbols agree. No native VM runtime has been executed yet; no production correction is supported.
- M4/M5 in progress: add the focused field-array probe to the existing hosted native startup workflow and validate it on Linux x86_64, macOS ARM64, and Windows Win32. Runtime outcome pending.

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

## Decision Log

- All work belongs in `/Users/flsobral/.codex/worktrees/field-resolution-array-integrity` on `investigation/field-resolution-array-integrity`; preserve the existing main checkout and other worktrees.
- The issue description is discovery context, not proof that current master still fails. Keep field resolution, invalid array lengths, and post-exception failures as separate hypotheses until evidence links them.
- Do not import another agent's unapproved patch.
- `evidence/INDEX.md` is the authoritative compact record for M1–M3 commands, source/TCZ hashes, and ignored full logs. Read its relevant entries when resuming.

## Validation and Acceptance

Acceptance is the mission's M1–M6 criteria: exact starting/final revisions; historical/current reproduction outcomes; minimal structural condition; Java and TCZ field correspondence; runtime-resolution and invalid-array explanation when established; confirmed/discarded hypotheses; regression tests and platform results; #464 relationship; limitations; and a 7.3.0 recommendation. Record each result as PASS, FAIL, BLOCKED, NOT_RUN, or NOT_APPLICABLE. Select the smallest adequate local validation; hosted CI covers native desktop targets.

## Risks and Open Questions

- Current master may not reproduce the historical defect.
- The official historical artifact may be unavailable or require authenticated retrieval.
- Invalid array length may be a downstream symptom of a wrong field/object reference.
- #464 may affect one symptom without explaining field lookup.

## Idempotence and Recovery

The investigation worktree and branch are exclusive. Preserve unrelated data. Keep build, deployment, temporary, and evidence outputs beneath worktree-specific directories. Do not use destructive Git commands or clean shared caches. Before push, verify the branch head and remote branch; retry by fast-forwarding only this branch.

## Outcomes & Retrospective

M1–M3 did not reproduce a field-category/layout defect in the tested JavaSE/converter path. The issue-era converter output also preserves the tested layout, so it is not a historical runtime positive control. M4 remains the discriminator for current native behavior.

## Revision Note

M1–M3 evidence and the hosted runtime probe workset recorded; native runtime result remains pending.
