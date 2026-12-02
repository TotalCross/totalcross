<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Final report

**Primary outcome:** `ROOT_CAUSE_CONFIRMED`

## Starting and final revisions

The investigation started from shared `origin/master` commit
`6beef491f28c63aa364d3661dd5c37ccff01fb0d`, tree
`9ddcd0275dad076260e3a60169ab1da870351252`. The repository's pre-existing local
checkout remained on `master` at `61034a7562e7fa43df076dcc38bcd48128605395`.

The final candidate production revision is
`3173939f9560cadbabe8192d38417575eed69986`, also the hosted workflow head.
It is on the isolated `investigation/long-constant-representation` branch.
Final documentation closeout is committed separately. The local and remote
branch heads were verified against each other after the final push.

## Reproduction results

JavaSE reference output passed for the requested long boundaries, scalar and
array contexts, and double controls. On the shared baseline, current converter
output selects `MOV_regD_s18` for long 32768, 32769, 65535, and 65536 in static
and instance initialization and runtime `long[]` writes; a static scalar using
the same immediate also selects the double opcode. Local, direct-parameter,
literal-return, and arithmetic paths retain long operations. v7.2.2 reproduces
the same conversion defect. The historical issue commit
`abd74a8be83cbbdbd8a00e7356c8df267f7f7cc5` was identified but not separately
built because current baseline and v7.2.2 provided converter positive controls.

This establishes a converter-level reproduction on the tested revisions. The
reported device value was not independently observed by running the custom app
on a native runtime in this investigation.

## Root cause and earliest incorrect representation

The original class file is correct: `32768L` is a `CONSTANT_Long`, loaded with
`ldc2_w`, and stored with `lastore`. Long and double pool categories remain
distinct through constant-pool ingestion and bytecode conversion. The earliest
incorrect representation is `OperandConstant.defineKind`: positive long
immediates in 32768–65536 fall into the generic `opr_u16` classification, which
loses the long type. The converter consequently emits `MOV_regD_s18`. The VM
converts that immediate to double; the subsequent 64-bit array store preserves
its raw bits, producing `0x40e0000000000000` for 32768.0. The constant-pool
serialization path for non-immediate longs is separate and correct.

## Candidate correction and regression coverage

Commit `3173939f9560cadbabe8192d38417575eed69986` classifies long operands in
the affected unsigned-16 interval as `opr_s18L`, while retaining existing
integer and double encodings. The differential converter output changes the
affected long instructions to `MOV_regL_s18`; the double-array control remains
`MOV_regD_s18`.

Permanent converter tests cover all requested boundary values, static scalar
and array initialization, instance initialization, runtime array writes, local
values, direct parameter/return paths, arithmetic, representative doubles, and
TCZ class/constant-pool chunk round-trip. The focused test and full SDK test
suite passed. SDK distribution builds passed before and after the candidate
change.

## Platform validation and limitations

The canonical `merge.yml` workflow passed its macOS ARM64, Linux x86_64, and
Windows Win32/I386 build jobs for candidate head
`3173939f9560cadbabe8192d38417575eed69986`. Android, Linux ARM64, Linux ARM32,
Windows legacy, and iOS build jobs also passed; the Linux ARM32 cross job was
skipped by the workflow. These jobs compile platform artifacts and do not
execute the custom long-constant app. Native runtime validation is `NOT_RUN`;
no local native desktop build, emulator run, remote Android runtime test, iOS
app test, or benchmark was performed. The historical issue commit was not built
separately.

## Relationship to issue #465

Issue #465 concerns field resolution and invalid object/array state and
explicitly distinguishes the earlier long-array constant corruption. This
candidate changes converter operand-kind classification only; it does not
change field layout or lookup, object references, array headers, VM storage, or
TCZ ABI. The reported mechanisms are separate. No code or unapproved correction
from the #465 investigation was used.

## Release recommendation

The cause is established and the candidate passes converter, TCZ round-trip,
SDK, and hosted native build checks. It is suitable for joint review and a
clean PR carrying the narrow production fix and regression coverage. Keep the
7.3.0 release decision conditional on review and an end-to-end smoke run of the
reproducer on a supported native runtime; build success and TCZ inspection alone
do not establish device output. No PR was created and no release was published.

## Recommended commits for a clean PR

- Candidate correction, regression tests, and standalone reproducer:
  `3173939f9560cadbabe8192d38417575eed69986`.
- Final investigation report and evidence closeout are in a separate
  documentation commit on `investigation/long-constant-representation`. That
  commit is investigation material and is not required to carry the fix.
