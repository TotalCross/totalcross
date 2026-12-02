<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# Final Report — Issue #465

**Primary outcome: NOT_REPRODUCED**

This means the reported behavior did not recur in the tested reduced and
current deployed paths. It is not proof that the historical defect is fixed.

## Summary

The issue reports `NoSuchFieldError` for a valid nested `MemorySampler.count`,
array lengths of zero or a large negative value, and later null-related errors.
The reduced JavaSE case and field-category matrix pass. Current converter output
preserves the tested fields, categories, and owner/name symbols. The current
deployed probe also passes on Linux x86_64, macOS ARM64, and Windows Win32/I386.

The issue-era source at `abd74a8be83cbbdbd8a00e7356c8df267f7f7cc5` converts the
same reduced fixtures with expected TCZ metadata, but that historical native
artifact was not executed. The runtime cause of the original failure and the
impossible array lengths therefore remain unknown. No product-runtime fix was
made.

## Revision identities

- Starting source revision/tree: `6beef491f28c63aa364d3661dd5c37ccff01fb0d` /
  `9ddcd0275dad076260e3a60169ab1da870351252` (`origin/master`).
- Historical issue-era source: `abd74a8be83cbbdbd8a00e7356c8df267f7f7cc5`.
- v7.2.2 source: `153fd11b03ea7004b08d2f61183650faeaf0bc16`.
- Hosted runtime validation commit: `f03082977054d8b69200c910f242480f96eedbca`.
- Opt-in dispatch commit: `1074553e020bc9c49ba3f39bbffe3dc7c252bfdc`.
- Investigation branch: `investigation/field-resolution-array-integrity`.
- Final local and remote branch heads were verified equal after the closeout
  commit; the final SHA is reported in the closeout message.

The branch contains documentation, regression coverage, and CI wiring only.
The product-runtime source files are unchanged from the starting revision.

## Reproduction and conditions

- The issue report records the historical `NoSuchFieldError` at
  `ImageScrollRealWorkloadBenchmarkApp$MemorySampler count` and invalid array
  state from the SDK produced by Actions run `34860170844` at the historical
  source revision. This investigation did not rerun that binary.
- The isolated JavaSE case uses `12345L`, initializes `lastValue` to `-1L`,
  writes four times, and verifies count, array lengths, identities, and contents.
  It passed with the expected values.
- A benchmark-shaped `MemorySampler` with six arrays, mutable count, three long
  scalars, repeated sampling, and a second instance passed on JavaSE.
- No smallest failing structure was found in the local converter matrix or the
  current hosted runtime probes. The full benchmark and its surrounding UI and
  workload were not rerun.

## Class and TCZ metadata

`javap -c -v` confirms the minimal nested class's field owners, names,
descriptors, and `getfield`/`putfield` references. For current, v7.2.2, and
issue-era source, the TCZ parser reports the nested `State` as
`instance=(1 int, 2 object refs, 1 v64)` with `count`, `names`, `values`, and
`lastValue` references owned by that class.

The benchmark-shaped `MemorySampler` converts as `instance=(1,6,3)` and
`static=(1,0,0)`. The structural matrix also passes for primitive and object
fields, arrays, static and instance state, inheritance, hidden names, nested
and top-level classes, repeated access, and multiple instances. These results
do not show a converter field omission or category mismatch for the tested
shapes.

## Runtime field resolution and array state

Static inspection traces class loading through `tcclass.c::readClass` and
instance lookup through `tcfield.c::getIField_Index` /
`getInstanceFieldIndex`. The lookup uses the constant-pool owner/name and
runtime class hierarchy, caches the resolved index in `boundIField`, and then
performs typed access in `tcvm.c::GET_INSTANCE_FIELD`.

Hosted run `46844026769` passed all current deployed probes:

- Linux x86_64 passed five launch-path cases: normal, short, bounded-long,
  symlink, and relative. Every case reported the field-array and startup
  markers; file, SQLite integrity, and JPEG controls passed.
- macOS ARM64 passed normal and symlink launches.
- Windows Win32/I386 passed with exit code 0. The deployed `tcvm.dll` SHA-256
  matched the canonical Windows build artifact; the file marker confirmed the
  field-array checks and startup completion.
- Linux x86_64, macOS ARM64, Windows Win32, and SDK builds passed. Android,
  iOS, Linux ARM, and Windows legacy jobs were skipped by the focused mode.

No field lookup failure, wrong value, zero/negative array length, or process
failure occurred. The runtime path was not instrumented for resolved indices,
offsets, or array headers because there was no divergence to capture. The
source trace alone cannot establish the original runtime cause.

## Hypotheses and causal conclusion

- A simple converter omission, category error, or incorrect TCZ layout is not
  supported for the tested structures.
- Runtime binding/cache corruption, a wrong receiver/reference, and array-header
  corruption are unconfirmed; no live failing object was observed.
- The post-exception null failures were not tested because the basic field
  access failure did not reproduce.
- GC and thread-lifecycle causes were not investigated for #465 because no
  allocation, lifetime, or shutdown evidence connected them to this symptom.

### Relationship to #464, #432, and I05

The independent #464 investigation confirmed a separate converter defect:
long constants from 32768 through 65536 can be assigned an untyped immediate
kind and take the double path in `LASTORE`. This explains the reported
`32768L` bit pattern in a `long[]`. It does not explain a missing `int count`
field or an impossible array length. The minimal fixture avoids that range, and
the benchmark-shaped metric values are passed at runtime. No #464 patch was
imported.

Issue #432 tracks broader thread, context, allocation, and GC memory-access
risks. I05 independently reproduced one destroyed-mutex FORTIFY abort in ten
controlled API 30 ARM64 file-I/O shutdown cycles; its mutex owner and root cause
remain unknown. That Android shutdown result is related in topic, but no
evidence connects it to #465's field lookup or array state. No Android or iOS
runtime test was run for this investigation.

## Candidate correction and regression tests

No product correction is recommended. The investigation added an issue-shaped
field-array probe to the existing native startup validation and extended the
workflow to run on Linux x86_64, macOS ARM64, and Windows Win32/I386. It verifies
array identity, length and contents, repeated writes, scalar sentinels, two
instances, and static state.

The candidate test/CI commits are `f03082977054d8b69200c910f242480f96eedbca`
and `1074553e020bc9c49ba3f39bbffe3dc7c252bfdc`. Investigation-only commits
`202dfa7c9742df5ebe212b009e670ab7ee292b83` and
`2ae8609f1793e4a7fbb6836827823da51a75a8e2` preserve the plan and evidence.
There is no PR or merge.

## Validation results

- JavaSE minimal and benchmark-shaped references: PASS.
- Current, v7.2.2, and issue-era SDK distribution builds: PASS. The two older
  source trees used JDK 11 and JDK 17 respectively.
- Java compilation, `tc.Deploy` conversion, `javap -c -v`, and TCZ field
  inspection across the three source revisions: PASS.
- Focused native startup field-array probe: PASS on Linux x86_64, macOS ARM64,
  and Windows Win32/I386 in Actions run `46844026769`.
- Explicit opt-in dispatch route through `merge.yml`: PASS in run
  `46845369669`; all three deployed probes passed again at commit
  `1074553e020bc9c49ba3f39bbffe3dc7c252bfdc`.
- Python syntax/CLI checks, Ruby YAML parsing, focused copyright-header
  validation, and `git diff --check`: PASS.
- Full Gradle unit-test/check suite, historical native runtime execution,
  direct runtime offset instrumentation, Android/iOS, and performance tests:
  NOT_RUN. They were not needed to validate the current deployed probe. The
  historical native/error path was not executed, so its behavior remains open.

See `evidence/INDEX.md` for exact hashes, logs, and downloaded runtime-summary
paths.

## 7.3.0 recommendation and limitations

Classify this result as `NOT_REPRODUCED`, not fixed. Keep the focused regression
coverage for future validation and leave #465 open to a reproduction or better
runtime evidence. Do not claim a product root cause or release fix from these
passes alone. A future investigation should first run the exact historical
application or isolate the original failure on a current build, then record the
requested owner/name, resolved/cached field index, receiver identity, and array
header before exploring exception or GC paths.
