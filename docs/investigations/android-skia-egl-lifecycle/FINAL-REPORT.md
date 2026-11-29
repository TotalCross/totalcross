<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Final report — Android Skia and EGL surface lifecycle

## Disposition

The reproduced API 30 failure is caused by releasing an old GPU-backed Skia
surface after its EGL context has been destroyed and a replacement context has
become current. The M3 ordering candidate changed only that cleanup ordering
and removed the crash in the exercised grant-in-place cases. The permanent
integration branch implements the validated ownership contract and includes
focused cleanup/recovery coverage.

Milestone 6 Boundary C is **INCOMPLETE**. macOS ARM64 compile/link and
architecture verification passed; Windows Win32 compilation/linking passed
but binary architecture verification is blocked; Linux x86_64 compile/link is
blocked; desktop GLES is not applicable to the selected software-surface
configurations. The bytecode-cache explanation for the final temporary
workflow failure is a hypothesis only. The evidence does not establish
complete desktop compatibility.

## Historical reproduction and cause

The earlier 7.3.0 investigation reported native crashes on Android API 30,
35, and 36. On the current-source baseline `52a947b5295321d7350350bd618c55fb26304c00`
(SDK 7.2.2), M1 reproduced the API 30 grant-in-place SIGSEGV with the exact
customer application and marker-only variant. The marker trace created and
deleted its test directory before the crash. Denied and pregranted controls
did not show the same crash. M1 reproduced the defect; it did not establish
the resource-lifetime cause. See [M1 reproduction](evidence/M1-api30-reproduction.md).

M2 instrumentation showed the old EGL context being unbound and destroyed,
then the replacement context becoming current while the old Skia context and
GPU surface remained tracked. Releasing the old surface entered Skia flush and
`GL2Encoder`, then crashed before cleanup completed. This strongly supported
the lifetime hypothesis but was not the controlled comparison. See [M2
lifecycle evidence](evidence/M2-api30-lifecycle-diagnostics.md).

M3 isolated the cause on API 30 ARM64: it moved the existing screen-resource
cleanup earlier on the same graphics/event thread, while the associated old
EGL context remained current. The candidate preserved window ownership,
surface generations, and replacement context setup. Grant-in-place passed six
times total, and denied-return, pregranted, and one rotation/background/
foreground control passed. Ordered logs placed old Skia cleanup completion
before EGL teardown and replacement Skia initialization afterward. This
confirms causality for the exercised API 30 paths, not for every Android
device or driver. See [M3 controlled candidate](evidence/M3-api30-causal-candidate.md)
and commit `88073e5ddfa3e5b4518cefb4598ed835cb7903a0`.

## Permanent production correction

The integration branch is
`fix/android-skia-egl-surface-lifecycle-pr` at
`3a200e50cb9a2a49e7f95a68377a45cf938433f8`, tree
`8408893fb78fc5f64afef04211aeda61d19228cf`. Its four logical commits are:

| Commit | Change |
| --- | --- |
| `76468b6ac8ac2afd81785c8bc36a37e4970c9c7f` | Release Skia resources before EGL teardown |
| `6c2eac2460dbd2db0ee23f9af7d39242436a6b27` | Propagate Skia initialization failures |
| `af8d86ecbedadd57bcb96afd58bbf58b7a146991` | Add cleanup-policy regression coverage |
| `3a200e50cb9a2a49e7f95a68377a45cf938433f8` | Add recovery and graphics-probe coverage |

The final review compared the branch with refreshed `origin/master`
`6beef491f28c63aa364d3661dd5c37ccff01fb0d`. It contains exactly ten changed
VM files limited to the production correction and justified permanent tests.
No diagnostic workflow or investigation-only artifacts were transferred. Its
production behavior matches the validated investigation implementation; no
material defect was found, and the integration branch was left unchanged.

The ten changed files are `TotalCrossVM/CMakeLists.txt`,
`TotalCrossVM/android/tcvm/build.gradle`,
`TotalCrossVM/src/nm/ui/GraphicsPrimitivesScreen_c.h`,
`TotalCrossVM/src/nm/ui/android_skia_egl_lifecycle.h`,
`TotalCrossVM/src/nm/ui/backend/graphics/gles/gfx_Graphics_c.h`,
`TotalCrossVM/src/nm/ui/backend/graphics/software/gfx_Graphics_c.h`,
`TotalCrossVM/src/nm/ui/skia/skia.cpp`, `TotalCrossVM/src/nm/ui/skia/skia.h`,
`TotalCrossVM/src/tests/android-skia-egl-lifecycle/Main.java`, and
`TotalCrossVM/src/tests/android_skia_egl_lifecycle_test.c`.

The implementation cleans old screen-bound resources on the existing
graphics/event thread before associated EGL teardown. With a valid underlying
EGL context, it verifies the context and surface and checks the current
binding; a valid but non-current context is not treated as lost and is rebound
before normal Skia cleanup. If the EGL context is already lost or unavailable,
the associated `GrDirectContext::abandonContext()` runs before GPU-backed
surface wrappers are released. Replacement Skia initialization follows
successful EGL initialization. Initialization failures propagate to callers,
old screen resources do not survive into replacement setup, and the screen
ready guard avoids drawing with an unavailable canvas. Existing surface
generation handling, native-window references, renderer selection, geometry,
CPU image ownership, persistent Java image owners, and application-facing APIs
remain in place.

Permanent tests cover valid-context cleanup ordering, lost/unavailable context
cleanup, repeated cleanup, partial initialization, replacement initialization
failure, and rendered content after recreation. Controlled failure hooks are
test-only and default off. The cleanup-policy test passed all five cases; the
application-level graphics probe compiled and was used in the recorded Android
validation. Full integration details are in [M6 Boundary B](evidence/M6-boundary-b-api36-validation.md).

## Android validation evidence

### Four-API default-off functional validation

The retained default-off ARM64 Release runtime passed focused permission and
pixel-rendering checks on APIs 29, 30, 35, and 36 without the original native
crash. APIs 30, 35, and 36 covered grant-in-place, denied-return, and
pregranted permission states; API 29 used its legacy storage-permission flow.
Filesystem results followed the actual permission state. Retained/shared image
pixels survived the recorded natural transitions, and newly created images
matched their representative pixel assertions.

These functional checks did not prove EGL replacement in the default-off
configuration. No default-off run established EGL destroy/create on APIs 29,
30, 35, or 36. Rendering and direct lifecycle evidence remain separate.

### Confirmed diagnostic replacements

The diagnostic API 30 graphics probe completed five forced replacement cycles
with old Skia cleanup before EGL destruction, replacement EGL current before
new Skia initialization, and exact expected image pixels after recreation. A
separate API 36 diagnostic Settings return recorded natural EGL destruction
and replacement in the same ordered cleanup/initialize sequence. Diagnostic
replacement controls were not run on APIs 29 or 35. These are direct lifecycle
observations from instrumented builds, not default-off event assertions.

### Clean integration runtime on API 36

Boundary B built the ARM64 Release runtime from the clean integration branch
with diagnostic instrumentation and test hooks disabled. The exact customer
and marker apps returned from grant-in-place Settings to their existing
processes, and the marker create/delete assertion passed. Exact-customer
filesystem evidence was blocked. Retained/shared images passed representative
pixel checks after a natural orientation transition. A bounded tap did not
confirm input delivery, so newly created-image rendering and interaction were
blocked; normal termination was not asserted. The captured crash scan had no
native crash signature. The run did not establish actual EGL replacement.
Boundary B's cleanup-policy test passed; its full exceptional-path matrix was
not repeated. See the [Boundary B report](evidence/M6-boundary-b-api36-validation.md)
and [machine-readable outcomes](evidence/M6-boundary-b-api36-results.json).

## Desktop compilation results — Boundary C

The selected targets were Skia with software surfaces and SDL. Desktop GLES is
therefore **NOT_APPLICABLE** to these selected configurations.

| Configuration | Result | Evidence |
| --- | --- | --- |
| macOS ARM64 Release compile/link | **PASS** | Run [46221527311](https://github.com/TotalCross/totalcross/actions/runs/46221527311); changed Skia and software initialization units compiled and linked |
| macOS ARM64 artifact architecture | **PASS** | `Launcher` and `libtcvm.dylib` verified Mach-O ARM64 |
| Windows Win32 Release compile/link | **PASS** | Run 46221527311 logs show successful `Launcher.exe` and `tcvm.dll` links |
| Windows I386 PE identity and 32-bit pointer size | **BLOCKED** | Post-build validation did not complete and PE files were not retained |
| Linux x86_64 Release compile/link | **BLOCKED** | Run 46221527311 stopped at container build identity before source compilation |
| Desktop GLES | **NOT_APPLICABLE** | Software surfaces selected |

The initial workflow run 46210167576 was blocked by empty temporary dependency
overrides. The corrected run 46221527311 produced the macOS and Windows
results above. The one authorized focused follow-up,
[46226270443](https://github.com/TotalCross/totalcross/actions/runs/46226270443),
failed in temporary source packaging before Linux or Windows compilation. A
Python bytecode-cache side effect is plausible, but neither CI output nor the
retained log identifies an offending path; do not report it as a confirmed
finding. Boundary C is closed as INCOMPLETE. No further temporary workflow
repair or dispatch was performed.

## Independent findings and remaining gates

The Android UI resource path lacks `floatingFrg.png` and `outlined_edit.png`.
Earlier customer runs used a disposable TCUI overlay made from same-name
Material assets; no resource packaging fix was implemented. The M2 ADB Back
timeout is a separate harness limitation and was not corrected.

Before merge, obtain Linux x86_64 compile/link evidence, verify the Windows
Win32/I386 output has PE machine `0x014c` and 32-bit pointers, and review the
canonical PR CI results. The canonical CI is broader than Boundary C's three
desktop targets: the VM/CMake changes select the full reusable build and also
trigger native-startup regression CI. No physical-device validation is
included. See [the PR draft](drafts/pull-request-draft.md) for the triggered
jobs and all outstanding gates.

Issue 563 and the independent TCUI resource issue remain open. Draft updates
are in `drafts/issue-563-update.md` and
`drafts/tcui-resource-issue-proposal.md`; neither was posted. No PR was opened
or merged. Boundary D used existing evidence only and ran no builds or tests.
