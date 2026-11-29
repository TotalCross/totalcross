<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Draft pull request

**Title:** `fix(vm,android): release Skia resources before EGL teardown`

**Base:** `master`

**Head:** `fix/android-skia-egl-surface-lifecycle-pr` at
`3a200e50cb9a2a49e7f95a68377a45cf938433f8`

## Description

Fixes #563.

Android surface recreation previously destroyed an EGL context before releasing
screen-bound Skia resources associated with that context. Skia cleanup could
flush pending GPU work through a replacement context and crash. The lifecycle
ordering was isolated in the API 30 diagnostic investigation; see the
[preserved investigation branch](https://github.com/TotalCross/totalcross/tree/fix/android-skia-egl-surface-lifecycle)
and [M3 controlled candidate](https://github.com/TotalCross/totalcross/blob/fix/android-skia-egl-surface-lifecycle/docs/investigations/android-skia-egl-lifecycle/evidence/M3-api30-causal-candidate.md).

This change releases old screen-bound Skia resources on the existing graphics
thread before EGL teardown. It verifies EGL validity and binding before normal
cleanup, rebinds a valid but non-current context when needed, and calls
`GrDirectContext::abandonContext()` before dropping GPU wrappers when the
underlying context is lost or unavailable. Replacement Skia resources are
initialized only after EGL initialization succeeds. Initialization failures
are propagated so drawing can wait for a later successful surface callback.

The change preserves surface generations, native-window ownership, renderer
selection, screen geometry, CPU image ownership, persistent Java image owners,
and public graphics APIs. Default-off test-only hooks support the permanent
cleanup and recovery coverage.

## Validation

- Default-off ARM64 Release runtime: focused customer permission and graphics
  rendering validation passed on APIs 29, 30, 35, and 36. Retained/shared and
  new images matched representative pixel assertions; no original native crash
  was observed.
- Instrumented lifecycle validation: five ordered API 30 replacements and one
  natural API 36 Settings-return replacement passed. Default-off rendering
  does not itself establish EGL destroy/create.
- Clean integration API 36 runtime: customer and marker grant-in-place return
  passed; marker filesystem create/delete passed; retained/shared image pixels
  passed. Exact-customer filesystem proof, newly created-image interaction,
  graceful termination, and direct default-off EGL replacement remain
  blocked or not run. See [Boundary B evidence](https://github.com/TotalCross/totalcross/blob/fix/android-skia-egl-surface-lifecycle/docs/investigations/android-skia-egl-lifecycle/evidence/M6-boundary-b-api36-validation.md).
- Cleanup-policy regression test passed all five cases. The retained graphics
  probe compiled and ran.
- Non-Android compatibility is incomplete: macOS ARM64 compilation, linking,
  and architecture verification passed; Windows Win32 compilation/linking
  passed but I386 PE and pointer-size verification is blocked; Linux x86_64
  compilation/linking is blocked. Desktop GLES is not applicable to the
  selected software-surface configurations. See [Boundary C report](https://github.com/TotalCross/totalcross/blob/fix/android-skia-egl-surface-lifecycle/docs/investigations/android-skia-egl-lifecycle/evidence/M6-boundary-c-nonandroid-compatibility.md).

## Required before merge

- Complete Linux x86_64 compile and link validation.
- Verify Windows output as Win32/I386 PE machine `0x014c` with 32-bit
  pointers.
- Review all canonical PR CI results; the incomplete Boundary C run is not a
  substitute for these jobs.

## Canonical CI expected for this PR

The [merge workflow](https://github.com/TotalCross/totalcross/blob/master/.github/workflows/merge.yml)
runs on every pull request and calls the reusable `build.yml` workflow with
selective mode. The changed `TotalCrossVM` CMake and native VM files select the
full scope. This schedules source checkout, native dependency preparation, and
native bridge generation, followed by Linux AMD64, Linux ARM32v7 (QEMU), Linux
ARM64, Windows, Windows native legacy, macOS ARM64, SDK, Android, and iOS
builds. The separate Linux ARM32v7 cross-build job is explicitly disabled.
This is broader than the three desktop configurations attempted in Boundary C.

The same CMake change also matches
[`native-startup-regression.yml`](https://github.com/TotalCross/totalcross/blob/master/.github/workflows/native-startup-regression.yml).
That workflow runs its canonical native-startup build (Linux AMD64, macOS
ARM64, and SDK configuration) plus Linux helper, Linux native-runtime, and
macOS native-runtime regression jobs. The Android SQLite permission workflow
does not match these changed paths. `package.yml` is manual/scheduled and is
not a pull-request trigger.

## Scope notes

The missing Android TCUI files `floatingFrg.png` and `outlined_edit.png` remain
an independent packaging issue. They were supplied only by a disposable
validation overlay. The unrelated ADB Back timeout remains a test-harness
limitation. Neither is addressed here. No physical-device run is included.

Investigation milestones and the hosted workflow evidence are preserved on
`fix/android-skia-egl-surface-lifecycle`. The possible Python bytecode-cache
cause of the last temporary workflow failure is unconfirmed. This draft has
not been submitted as a pull request.
