<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Findings

## Confirmed reproduction

On the shared baseline `6beef491f28c63aa364d3661dd5c37ccff01fb0d`, the
standalone fixture's JavaSE output matches every requested boundary value,
including values above `2^53`, and the double controls. `javap -c -v` shows
`32768L` as `CONSTANT_Long`, `ldc2_w`, and `lastore` in the static initializer.

Converting the same fixture with the baseline SDK emits `MOV_regD_s18` for long
values 32768, 32769, 65535, and 65536 in static initialization, instance
initialization, and runtime long-array writes. The static scalar initialized
from the same literal also gets the double opcode. Locals, a direct long
parameter, a direct literal return, and long arithmetic retain long operations.
Double array initialization correctly uses `MOV_regD_s18` for `32768.0`.

The v7.2.2 converter reproduces the same opcode selection. Its
`OperandConstant.java` has the same untyped unsigned-16 classification as the
current baseline. Both SDK versions report converter version 7.2.2.0. The
historical issue commit `abd74a8be83cbbdbd8a00e7356c8df267f7f7cc5` is present
locally but was not separately built; current and tagged converter positives
made that unnecessary for locating this defect.

No native app was run locally. The baseline and candidate TCZ files were
generated and inspected, but this is converter evidence, not end-to-end runtime
validation.

## Confirmed root cause

1. `JavaConstantPool` reads tag 5 into `java.lang.Long` and tag 6 into
   `java.lang.Double`, advancing over the second constant-pool slot for both.
2. `BC020_ldc2_w` inherits `BC018_ldc`, which stores a `Long` as `TCValue.LONG`
   and a `Double` as `TCValue.DOUBLE`.
3. `Bytecode2TCCode` passes a long `ldc2_w` value to
   `new OperandConstant64(value, type_Long)`.
4. `OperandConstant.defineKind` classified positive values through 65536 as
   generic `opr_u16`. For values 32768–65536, earlier signed-width cases do
   not apply, so this generic kind discards the long suffix.
5. Operand promotion then selects `MOV_regD_s18` in otherwise untyped contexts.
   The VM implementation in `TotalCrossVM/src/tcvm/tcvm.c` assigns
   `(int32) s18` to `REGD`, converting it to double. The following
   `MOV_arc_reg64` copies those 64 bits into the long array. Double 32768.0 has
   raw bits `0x40e0000000000000`, matching issue #464.

Global constant-pool serialization is not the failing step: values outside the
immediate range are emitted via `MOV_regL_sym` and the `i64` pool, whose writer
uses `writeLong`. Double constants use the separate double pool and writer.
There is no evidence requiring a TCZ format, VM opcode, public API, or ABI
change.

## Causal differential and candidate correction

The controlled source change keeps `opr_u16` for integer and double values but
returns `opr_s18L` for a long in the unsigned-16 classification interval that
reaches that branch (32768–65536). Re-converting the same fixture changes all
affected long instructions to `MOV_regL_s18`; the double array retains
`MOV_regD_s18`. This matches the predicted behavior and confirms the operand
kind classification as the earliest incorrect representation.

The candidate change is in
`TotalCrossSDK/src/main/java/tc/tools/converter/oper/OperandConstant.java`.
Permanent SDK coverage is in `LongConstantRepresentationConverterTest` and its
fixture. Focused and complete SDK tests passed. Hosted macOS ARM64, Linux
x86_64, and Windows Win32/I386 builds passed; end-to-end native execution
remains unverified and is tracked separately in the test matrix.

## Hypotheses and open questions

- Native runtime output for the candidate has not been observed. The existing
  VM opcode implementation and converted instruction stream predict the exact
  correction, but hosted build success alone will not establish runtime output.

## Relationship to issue #465

Issue #465 describes missing instance-field resolution and invalid array object
state, and explicitly distinguishes the earlier `long[]` constant corruption
from that problem. Issue #464 is reproduced by a long immediate selecting a
double-load opcode; this correction changes only converter operand-kind
classification. It does not change field layout, field lookup, object
references, array headers, or VM array storage. The issues share the benchmark
and long-array context, but the confirmed failure mechanisms are separate. No
code or unapproved correction from the #465 investigation was used.
