<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Findings

## Confirmed reproduction

On the shared baseline 6beef491f28c63aa364d3661dd5c37ccff01fb0d, the
standalone fixture's JavaSE output matches every requested boundary value,
including values above 2^53, and the double controls. javap -c -v shows 32768L
as CONSTANT_Long, loaded with ldc2_w and stored with lastore in the static
initializer.

The baseline converter emits MOV_regD_s18 for long values 32768, 32769, 65535,
and 65536 in static and instance initialization and runtime long-array writes.
The v7.2.2 converter reproduces the same instruction selection. Locals, direct
long parameters, literal returns, and long arithmetic retain long operations.
Double controls use the expected double opcode.

The native homologation ran the same standalone probe with an uncorrected SDK
built from the shared baseline and the candidate SDK on three hosted native
platforms. The independent Python oracle compared 100 values per run. Every
baseline produced 18 predicted double-bit mismatches in affected scalar or
array contexts, including 32768L as 0x40e0000000000000. Every candidate
matched all 100 values exactly. The comparison included static and instance
fields, arrays, runtime writes, array values passed through a method parameter,
direct parameter and return controls, arithmetic above 2^53, signed and
32-bit boundaries, Long.MIN_VALUE, Long.MAX_VALUE, int controls, and double
arrays.

## Confirmed root cause

1. JavaConstantPool reads constant-pool tag 5 into java.lang.Long and tag 6
   into java.lang.Double, advancing over the second constant-pool slot for both.
2. BC020_ldc2_w inherits BC018_ldc, which stores a Long as TCValue.LONG and a
   Double as TCValue.DOUBLE.
3. Bytecode2TCCode passes a long ldc2_w value to
   OperandConstant64(value, type_Long).
4. OperandConstant.defineKind classified positive values through 65536 as
   generic opr_u16. For values 32768–65536, earlier signed-width cases do not
   apply, so the generic kind drops the long type.
5. Operand promotion selects MOV_regD_s18 in affected untyped contexts. The VM
   converts the signed immediate to double; the following 64-bit array store
   copies those bits. Double 32768.0 has raw bits 0x40e0000000000000, matching
   issue #464.

Global constant-pool serialization is not the failing step: values outside the
immediate range use the long constant pool and writeLong. Double constants use
the separate double pool and writer. No TCZ format, VM opcode, public API, or
ABI change is required.

## Causal differential and candidate correction

The correction classifies long operands in the affected unsigned-16 interval as
opr_s18L while retaining existing integer and double encodings. The candidate
emits MOV_regL_s18 for affected long contexts and preserves MOV_regD_s18 for
double controls. The converter regression test also checks TCZ chunk round-trip
bytes.

The clean PR SDK artifact and the SDK artifact used for hosted native runtime
validation contain identical entries except META-INF/MANIFEST.MF.
OperandConstant.class is byte-identical. Thus the native run exercises the
candidate compiler code in PR #584; the runtime SDK's full JAR hash differs
because of the manifest.

## Hosted native homologation

Run 46932712066 completed successfully. Baseline and candidate probes ran on
Linux x86_64, macOS ARM64, and Windows Win32/I386. All three baselines
reproduced the known defect, and all three candidates matched the independent
oracle exactly. The run used isolated PR #585 harness revision
6d9346288e64deb5315a6302b3461cfba059451d. That revision supplies workflows,
runner scripts, and its Java test fixture; it changes no native VM
implementation source. The isolated validation branch is not part of the
production PR.

The first hosted attempt, run 46932344110, did not execute the Linux probe
because the runner validated the default executable name instead of the
custom probe name. The issue was in validation harness setup, not the product.
The isolated harness was corrected in commit
62d245d65f8e910afcd72d3b6ef94a20cf52b31d and the complete three-platform run
then passed.

## Remaining limits

This validates the standalone probe on hosted desktop runtimes, not an
application-specific device package. Android and iOS runtime tests, Windows
AMD64, local native desktop builds, and benchmarks were not run or required.
The canonical PR build workflow itself builds platform artifacts; the
long-constant native comparison was run separately through the isolated
validation branch.

## Relationship to issue #465

Issue #465 describes field resolution and invalid object/array state and
distinguishes the earlier long-array constant corruption. Issue #464 is
reproduced by a long immediate selecting a double-load opcode; this correction
changes only converter operand-kind classification. It does not change field
layout or lookup, object references, array headers, VM storage, or TCZ ABI. No
#465 code or unapproved correction was imported.
