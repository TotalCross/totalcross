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
- The issue-era source is a converter/metadata control. Its native runtime was attempted, but startup failed before field/array assertions, so it is not a historical positive control.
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
- PR #585's final head `a86f510bb853bab6ca357cfb33ebe26552269547` passed focused run `46933025713`. Linux passed five path cases and its forced-failure control; macOS ARM64 passed normal/symlink cases and forced failure; Windows Win32/I386 passed normal and forced-failure runs, with the canonical and deployed VM/launcher/probe identified as PE32/I386 and the deployed VM hash matching its canonical artifact. Android, iOS, Linux ARM, and legacy Windows were skipped.
- No missing field, bad array length, wrong field value, or process failure occurred in those probes. Consequently there is no failing live symbol/index/offset or object header to instrument; the runtime binding cache and invalid-length cause remain undetermined.

### Historical benchmark attempt

- Hosted run `46933669138` verified the old Actions run/artifact identities and the current build provenance, then compiled and deployed the exact benchmark source revision `eedbf3338833d71b8d8210b95c6c027553b40680` using the archived SDK. This kept the same historical app package for the old and current native runtimes.
- The issue-era native app stopped in `Resources.uiStyleChanged` while creating `device/chime.mp3` (`IOException`, error code 13). The log then showed `free(): invalid pointer` and the app's self-test controller reported exit 34304. Because startup did not reach the self-test field/array assertions, this is not a #465 reproduction.
- The current native VM with the issue-era deployment exited 118 with `ClassNotFoundException: totalcross.sys.runtime.RuntimeConfigurationStartup`, an SDK/runtime compatibility mismatch. It did not reach the field/array assertions either.
- Both historical comparisons are therefore BLOCKED at application startup. The setup failures provide no evidence for field lookup, array length, object identity, exception-frame, or GC hypotheses. See `evidence/INDEX.md` for the exact logs and hashes.

## M5 — Candidate correction and regression coverage

- No converter, VM, GC, or product-runtime correction was made.
- Draft PR #585 contains the permanent native-startup probe and Linux, macOS, and Windows validators for nested benchmark-shaped fields, six arrays, two instances, repeated writes, neighboring long scalars, static state, and failure propagation. Its final head passed hosted run `46933025713` on Linux x86_64, macOS ARM64, and Windows Win32/I386.
- The investigation branch retains its evidence and manual historical reproduction workflow. It does not carry the permanent probe/validator changes from PR #585.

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

## PR #585 homologation

- PR #585 is open, draft, and mergeable at `a86f510bb853bab6ca357cfb33ebe26552269547`. Its exact-head focused workflow dispatch `46933025713` passed all SDK/native build, deployed-runtime, and forced-failure jobs for Linux x86_64, macOS ARM64, and Windows Win32/I386.
- The commit messages use `[skip ci]`; `gh pr checks 585` reports no PR checks. The manual dispatch validates the head but does not attach a normal PR check suite. Keep the draft state for maintainer review.
- `git merge-tree --write-tree origin/pr/569 HEAD` completed without conflicts at tree `1dee6cf917a173e37931442e46af20e765d25f9e`. PR #569's Linux PNG addition is compatible with the field-marker assertion placement. #584's long-constant correction and #583's POSIX-worker work remain separate; no candidate code was imported from them.
- Recommended review disposition: `APPROVE_WITH_LIMITATIONS` for the focused test/CI scope, with the missing PR check suite and intentionally skipped Android/iOS validation recorded. This is not a product fix for #465.
