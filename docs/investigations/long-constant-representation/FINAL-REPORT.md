<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Final report

**Primary outcome:** FIX_VALIDATED
**PR recommendation:** APPROVE

## Starting and final revisions

The shared baseline was commit 6beef491f28c63aa364d3661dd5c37ccff01fb0d,
tree 9ddcd0275dad076260e3a60169ab1da870351252.

PR #584 production branch fix/long-constant-representation started at
f00294b5248b84383b203a542d3c0872bfc9c466 and is now at
b7c3b288136577e8140bcd42af402fc2762f2314, tree
28ce522be4e5da85bc3d1a1f093fc43281eadfc9. That head is the exact candidate
submitted to PR #584. The investigation branch preserves the report and
evidence; its local and remote heads were verified equal after closeout.

PR #584 remains OPEN and Draft. The recommendation is for joint review of the
completed evidence. No merge, ready-for-review action, issue edit, or release
publication was performed.

## Reproduction and causal finding

The independent JavaSE reference and javap -c -v confirmed that 32768L is
correct in the Java class file as CONSTANT_Long, ldc2_w, and lastore. Both the
shared baseline and v7.2.2 converter emitted MOV_regD_s18 for affected long
immediates 32768–65536 in scalar or array initialization contexts. The native
baseline probes on all three requested desktop platforms produced
0x40e0000000000000 for 32768L, the IEEE-754 bits of double 32768.0. This is
the reported failure, reproduced end to end.

The earliest incorrect representation is OperandConstant.defineKind: its
generic opr_u16 classification lost the Long operand type for positive values
in the affected interval. Operand promotion then selected the double opcode.
The existing VM opcode converted the immediate to double, and the 64-bit store
preserved its bits. Constant-pool serialization and the native VM
implementation were not the cause.

## Candidate correction and coverage

Production commit f00294b5248b84383b203a542d3c0872bfc9c466 preserves the long
operand type by using opr_s18L for the affected long constants. Regression
commit b7c3b288136577e8140bcd42af402fc2762f2314 expands the converter/TCZ tests
and adds a standalone native probe plus an independent Python oracle.

The deployed probe covers static and instance scalars and arrays, runtime array
writes, values passed through a method parameter, direct parameter and literal
return controls, arithmetic above 2^53, signed and 32-bit boundaries,
Long.MIN_VALUE, Long.MAX_VALUE, int values, and double arrays. The native
oracle compared 100 output keys on each requested platform. Each baseline
produced 18 predicted affected mismatches, including the original bit pattern;
each candidate produced zero mismatches and matched all 100 expected values.

The clean PR SDK artifact has SHA-256
97296104b72d3c6d12a7079ed0ba64e7da4f084c5f08c00df13ddd546edf58c4. The
runtime-tested candidate SDK artifact has SHA-256
f0cc41e72e405746c8c41279fd6fd85c6515e99f116b9c0d18fcade2e1fd71b1. The
uncompressed SDK JAR entries are identical except META-INF/MANIFEST.MF;
OperandConstant.class is byte-identical. The runtime baseline SDK was built
from the exact shared baseline commit and has SHA-256
970876eb5223c494b5b4a5465fb51a1be9fab4e19cab742b53d4f59301a52f5a.

## Validation results

- Focused converter test on the clean PR: PASS.
- Complete SDK test suite on the clean PR: PASS.
- SDK distribution build on the clean PR: PASS.
- Copyright validation and diff checks for the production changes: PASS.
- Canonical merge.yml workflow on PR head b7c3b288: PASS. Required Linux
  x86_64, macOS ARM64, and Windows Win32/I386 builds passed; additional
  configured builds passed, except Linux ARM32 cross, which was skipped by
  workflow policy.
- Hosted baseline/candidate native probes in run 46932712066: PASS. The
  baseline defect reproduced and the candidate matched all values on Linux
  x86_64, macOS ARM64, and Windows Win32/I386.
- Independent oracle, native binary identities, validation JSON hashes, and
  artifact names are recorded in evidence/INDEX.md.

The first isolated runtime run failed before Linux execution because its
harness looked for the default startup executable name. The validation-only
harness was fixed on commit 62d245d65f8e910afcd72d3b6ef94a20cf52b31d. The
subsequent full three-platform run passed. This did not require or produce a
production-code change.

## Validation infrastructure and scope

Native runtime validation reused PR #585's test infrastructure at exact
revision 6d9346288e64deb5315a6302b3461cfba059451d in an isolated branch. The
dependency changes workflows, runner scripts, and its Java fixture; it does
not change native VM implementation sources. The isolated validation wiring
and fix are not in the production PR.

No Android or iOS runtime test, Windows AMD64 test, local native desktop build,
benchmark, or release publication was performed. These are outside the
authorized scope. The tested app was the standalone regression probe rather
than a customer application.

## Relationship to issue #465 and release recommendation

Issue #465 concerns separate field-resolution and object/array-state failures.
This correction changes only converter operand-kind classification and does
not alter field lookup, object references, array headers, VM storage, or the
TCZ ABI. No #465 code or correction was imported.

The production change and regression evidence are suitable for approval and
inclusion in the 7.3.0 functional release after human review. Keep PR #584 in
Draft until that review is complete. No PR-ready action or merge has been
performed.

## Recommended production commits

- f00294b5248b84383b203a542d3c0872bfc9c466 — preserve typed long immediates.
- b7c3b288136577e8140bcd42af402fc2762f2314 — expand regression tests and add
  the standalone native probe and output oracle.
