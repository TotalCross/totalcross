<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Investigate long constant representation

This ExecPlan follows `.agent/PLANS.md` and `AGENTS.md`.

## Purpose / Big Picture

Determine whether issue #464 still reproduces on the shared `origin/master`
revision, find the earliest incorrect representation with bytecode and TCZ
evidence, and make the smallest correction only if the causal chain is proven.
The result is a pushed, documented investigation branch and a release
recommendation; no PR or merge will be created.

## Working Set and Resume Protocol

- `CHECKPOINT.md` is the rewritten active state. Read it first after an
  interruption; it identifies the active milestone, revision, paths, and next
  action.
- `FINDINGS.md` contains confirmed facts, hypotheses, and source tracing.
- `TEST-MATRIX.md` records each scenario and validation status.
- `evidence/INDEX.md` is append-only and indexes source identities, commands,
  logs, hashes, and artifact retrieval instructions. Do not duplicate raw
  evidence in this plan.
- `FINAL-REPORT.md` is completed at closeout as the factual human handoff.
- Large generated files and logs stay outside Git under a task-specific
  temporary artifact directory; preserve compact logs and hashes in evidence.

## Progress

- [x] (2026-12-02) Read issue #464 and the complete repository agent/ExecPlan
  instructions; created the isolated worktree and pinned the shared base.
- [x] (2026-12-02) M1 reproduced the bad converter instruction on the pinned
  baseline and v7.2.2; JavaSE values match the independent reference.
- [x] (2026-12-02) M2 traced the first type loss to `OperandConstant.defineKind`;
  TCZ and VM opcode evidence are indexed.
- [x] (2026-12-02) M3 changed only long immediate classification in a controlled
  differential; the long opcodes changed as predicted and double controls stayed
  on the double opcode.
- [x] (2026-12-02) M4 implemented that narrowly scoped candidate correction.
- [x] (2026-12-02) M5 permanent converter/TCZ regression and SDK tests passed;
  canonical hosted builds passed on macOS ARM64, Linux x86_64, and Windows
  Win32/I386.
- [x] (2026-12-02) M6 compared #465 and completed the original converter
  investigation report.
- [x] (2026-12-02) M7 homologated clean PR #584: focused/full SDK tests and
  distribution passed; canonical CI passed; hosted native baseline reproduced
  and candidate matched all 100 values on Linux x86_64, macOS ARM64, and
  Windows Win32/I386. The final report, matrix, and evidence index record exact
  artifacts and the isolated PR #585 harness revision.

## Current Architecture and Scope

The Java converter is under `TotalCrossSDK/src/main/java/tc/tools/converter/`.
Constant-pool ingestion distinguishes `CONSTANT_Long` from
`CONSTANT_Double`; `BC020_ldc2_w` preserves that distinction and
`Bytecode2TCCode` creates a typed `OperandConstant64`. The type was lost later
when `OperandConstant.defineKind` classified positive values 32768 through
65536 as untyped `opr_u16`. That immediate selects a double load in contexts
without another long type constraint. The correction retains the long suffix
for affected values 32768–65536 while preserving the existing double and
integer encodings.

The TCZ already contains the wrong `MOV_regD_s18` opcode at the bytecode-to-TC
instruction conversion boundary; the VM's existing opcode semantics explain the
observed bits. No native VM change is indicated. Exact generated instructions,
constant-pool data, and TCZ identities are in `evidence/INDEX.md`.

Starting shared revision is `6beef491f28c63aa364d3661dd5c37ccff01fb0d`, tree
`9ddcd0275dad076260e3a60169ab1da870351252`. The original checkout remains on
local `master` and is not the investigation worktree.

## Plan of Work

1. **M1–M4 complete.** The standalone source fixture covers scalar and array
   initialization, instance fields, local values, runtime writes, parameters,
   returns, arithmetic, boundaries, and double controls. Current and v7.2.2
   converter output fail on the same long immediates. A one-branch experiment
   isolates the cause and the correction.
2. **M5 complete.** Permanent SDK tests assert long-vs-double operand kinds,
   generated opcodes across relevant contexts, and TCZ class/constant-pool
   round-trip bytes. Focused and complete SDK tests and hosted platform builds
   passed.
3. **M6 complete.** The original investigation report and issue #465 comparison
   were committed on the investigation branch.
4. **M7 complete.** Clean PR #584 focused/full tests, distribution, and canonical
   CI passed. Hosted baseline and candidate native probes confirmed the defect
   and correction on all three requested desktop platforms.

## Surprises & Discoveries

- The issue's observed value equals the raw IEEE-754 bits for double 32768.0.
  This narrows hypotheses but does not identify the responsible layer.
- The local checkout's `master` is behind remote `origin/master`; the dedicated
  worktree uses the fetched remote tip required for shared comparison.
- Current and v7.2.2 converter dumps show the same type loss. Long values from
  32768 through 65536 load through `MOV_regD_s18`; surrounding long values use
  long immediates or the long constant pool.
- `MOV_regD_s18` converts its signed-18-bit integer to `double`, while the
  following generic 64-bit array store copies the resulting bits. This matches
  the reported value. Source: `TotalCrossVM/src/tcvm/tcvm.c`.
- Retyping only the long range changes those emitted operations to
  `MOV_regL_s18`; the `double[]` control remains `MOV_regD_s18`.

## Decision Log

- Decision: Base this investigation on fetched `origin/master` commit
  `6beef491f28c63aa364d3661dd5c37ccff01fb0d` and tree
  `9ddcd0275dad076260e3a60169ab1da870351252`.
  Rationale: The user requires a common origin/master baseline; the local
  checkout was behind the remote tip.
  Date: 2026-12-02.
- Decision: Keep all source and documentation changes in the exclusive
  `investigation/long-constant-representation` worktree.
  Rationale: Preserve the shared checkout and other worktrees.
  Date: 2026-12-02.
- Decision: Preserve `opr_u16` for integer and double operands, but classify a
  long in the effective 32768..65536 range as `opr_s18L`.
  Rationale: TC's untyped unsigned immediate defaults to the double load; the
  long-specific signed-18-bit opcode preserves the exact integer and fits every
  affected value.
  Date: 2026-12-02.
- Decision: Do not modify native VM instructions or the TCZ ABI.
  Rationale: The converted instruction is already wrong in the TCZ, and the
  existing long immediate opcode has the required behavior.
  Date: 2026-12-02.

## Validation and Acceptance

Follow the smallest sufficient validation in `AGENTS.md`. JavaSE output,
`javap -c -v`, baseline/v7.2.2/fixed converter dumps, a focused regression test,
TCZ round-trip assertions, and the complete SDK test suite are recorded in the
evidence index. A TCZ inspection alone is insufficient for `FIX_VALIDATED`;
report native app execution separately. Desktop native builds must use hosted
CI (macOS ARM64, Linux x86_64, Windows Win32/I386); no Windows AMD64. No local
native desktop builds, Android emulator access, iOS testing, remote Android
runtime tests, benchmarks, or release publication. Native desktop runtime
validation used hosted CI and the standalone probe.

The homologation continuation used the active 120-minute task budget,
including remote operations, with the final 15 minutes reserved for closeout.
At milestone boundaries update this checkpoint and evidence, then commit, push,
and verify the remote head. The explicit task brief authorizes these operations
and does not require intermediate approval.

## Risks and Open Questions

- Hosted execution covers the standalone regression probe, not a customer
  application. Android and iOS runtime testing was outside scope.
- The canonical `merge.yml` workflow builds platform artifacts but does not run
  this fixture. Native runtime testing used PR #585's harness in an isolated
  validation branch; the exact dependency and result are in the evidence index.
- Issue #465 explicitly treats the earlier long-array constant corruption as
  separate; its reported field/object-layout symptoms do not overlap the
  confirmed operand-kind failure.

## Idempotence and Recovery

The investigation branch is isolated from local `master` and other worktrees.
Use unique temp/build/deploy paths for this task; preserve shared caches. Before
each milestone commit, inspect only the scoped diff and status. Push the named
branch and compare the remote head to the local commit after each checkpoint.
Do not rewrite remote history or modify other branches/worktrees. If a push
fails, fetch and inspect the remote tip before retrying.

## Outcomes & Retrospective

Outcome: `FIX_VALIDATED`. Baseline native execution reproduced the reported
bits, while the PR candidate matched the independent oracle on Linux x86_64,
macOS ARM64, and Windows Win32/I386. See `FINAL-REPORT.md` for the release
recommendation and scope limits. Detailed evidence remains in the supporting
files and evidence index.

## Revision Note

- 2026-12-02: Initial plan created after pinning the remote shared baseline.
- 2026-12-02: Added PR #584 homologation results after hosted baseline/candidate
  execution superseded the deferred native-runtime status.
