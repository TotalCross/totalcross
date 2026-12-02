<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# Findings

## Baseline and issue context

- Issue #465 reports `NoSuchFieldError` for the mutable instance field `MemorySampler.count`, arrays with zero or impossible negative lengths, and later null-related failures after a caught exception.
- The issue explicitly warns that the field, array, and exception symptoms may be independent or causally downstream. No causal conclusion is made here.
- The isolated minimal reproducer uses a nested class, `String[]`, `long[]`, `int count`, and `lastValue`; it uses `12345L` so it does not exercise #464's affected small-long range.
- Source baseline is `6beef491f28c63aa364d3661dd5c37ccff01fb0d`; historical source control is `abd74a8be83cbbdbd8a00e7356c8df267f7f7cc5`.

## M1 — Reproduction and controlled reduction

- JavaSE minimal: PASS. Four repeated writes preserve both array identities, lengths, values, and count.
- Current, v7.2.2, and issue-era converters: PASS for a TCZ whose nested `State` has `instance=(1 int, 2 object refs, 1 v64)` and owner/name references for `count`, `names`, `values`, and `lastValue`.
- The issue-era source is a converter/metadata control only. Its native runtime was not run, so it is not a historical runtime positive control.
- A JavaSE `MemorySampler` reference shaped after the historical benchmark passes repeated sampling. The same shape converts with six instance arrays, `count`, and three long scalars categorized correctly.

## M2 — Structural isolation

- JavaSE and TCZ matrix: PASS for scalar categories, object/primitive arrays, static and instance fields, final/mutable state, nested/top-level classes, inheritance, hidden names, repeated access, multiple instances, and method boundaries.
- No smallest failing structure was found in the local JavaSE/converter matrix or current desktop runtime probe. The historical native case and invalid-array mechanism remain unconfirmed.

## M3 — Class and TCZ representation

- `javap -c -v` shows the expected owner, field names, descriptors, and `getfield`/`putfield` references for the minimal nested class.
- `J2TC.convertFields()` groups fields by descriptor category and records owner/name symbols; `TCClass.write()` serializes static fields followed by instance fields by category.
- The TCZ inspector confirms category counts and field symbols for the minimal case, benchmark-shaped `MemorySampler`, and structural matrix on current, v7.2.2, and issue-era source.
- Static VM inspection locates the relevant path in `tcclass.c::readClass`, `tcfield.c::getIField_Index` / `getInstanceFieldIndex`, and `tcvm.c::GET_INSTANCE_FIELD`. The resolver retrieves owner/name from the constant pool, looks up against the runtime class hierarchy, caches `boundIField`, then uses the typed field access. This source trace does not prove the live binding or array header is correct.

## M4 — Runtime field resolution and object integrity

- The issue-shaped `MemorySampler` probe passed on the current product code in GitHub Actions run `46844026769` (`f03082977054d8b69200c910f242480f96eedbca`). The run contains test/workflow changes only; the product source baseline remains `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- Linux x86_64: PASS, five launch-path variants (normal, short, bounded-long, symlink, relative), each with field-array/startup markers and file, SQLite, and JPEG controls.
- macOS ARM64: PASS, normal and symlink launches; both emitted the field-array and startup-complete markers.
- Windows Win32/I386: PASS, deployed process exited 0, wrote the field-array completion marker, and loaded a `tcvm.dll` whose SHA-256 matched the canonical Windows build artifact.
- A second manual dispatch, run `46845369669` at commit `1074553e020bc9c49ba3f39bbffe3dc7c252bfdc`, confirmed the explicit `field-array-validation=true` route; all three runtime jobs passed again.
- No missing field, bad array length, wrong field value, or process failure occurred in those probes. Consequently there is no failing live symbol/index/offset or object header to instrument; the runtime binding cache and invalid-length cause remain undetermined.

## M5 — Candidate correction and regression coverage

- No converter, VM, GC, or product-runtime correction was made.
- The existing hosted native-startup probe now exercises the nested benchmark-shaped fields, six arrays, two instances, repeated writes, neighboring long scalars, and static state. It checks exact lengths, identities, and values and writes a completion marker for Win32 GUI-subsystem execution.
- The existing Linux, macOS, and Windows CI validators consume the probe. All passed in run `46844026769`. The original full benchmark and historical native artifact were not run.

## M6 — Dependency and overlap assessment

- Independent #464 investigation confirms a converter bug in typed-immediate selection: long constants from 32768 through 65536 can take the double path in `LASTORE`. This explains corrupted long values for those constants, including the reported `32768L` bits. It does not explain a missing `int count` field or an impossible array length. The minimal reproducer uses `12345L`; the benchmark-shaped metric values are passed at runtime. No #464 patch was imported.
- Issue #432 covers broader thread, context, allocation, and GC memory-access risks. Its Android thread-shutdown requirement overlaps the separate I05 investigation, but no evidence links either to the tested field metadata or #465's `NoSuchFieldError`.
- I05 observed one destroyed-mutex FORTIFY abort in a controlled API 30 ARM64 file-I/O shutdown probe (1 of 10 cycles); root cause and mutex owner remain unknown. The result concerns Android VM shutdown with a worker and does not establish a connection to #465. No Android runtime was run for this issue.
- No GC, exception-frame, or thread-lifecycle investigation was started for #465 because no current field/array divergence has been observed. Reopen those paths only if the hosted field probe or a better reproducer supplies causal evidence.

## Hypotheses

| Hypothesis | Status | Evidence needed |
|---|---|---|
| Converter omitted/misclassified a field or serialized an inconsistent layout | Not supported for tested shapes | Broader source shapes or runtime divergence may reopen it. |
| VM resolves a valid field against the wrong class/category/offset | Open | Hosted runtime result; if failing, capture symbol, runtime class, resolved/cached index, and offset. |
| Wrong reference was fetched, exposing invalid apparent array length | Open | Runtime object identity, expected type, and actual array header/length. |
| Array header itself was corrupted | Open | Establish that the expected array object is fetched before reading the bad header. |
| Exception/call-frame state is independently corrupted | NOT_RUN | First reproduce basic field access, then test a caught-exception boundary. |
| #464 long-constant corruption explains any #465 symptom | Unlikely for lookup/length; possible for affected literal values | The minimal uses `12345L`; `MemorySampler` values are computed runtime inputs above the affected range. #464 does not explain a missing field or invalid array length by itself. |

## Confirmed / discarded

- Confirmed: tested JavaSE and converter/TCZ paths preserve field categories and symbols across all three source revisions.
- Not confirmed: runtime field resolution, invalid array state, and post-exception failures.
- No product fix or root cause is claimed.
