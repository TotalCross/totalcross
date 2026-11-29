<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Findings

## Historical evidence

The completed I03 investigation tested the official TotalCross 7.3.0 Android
ARM64 runtime on local ARM64 emulators. It reported native SIGSEGV crashes on
API 30, 35, and 36 across denied and grant-in-place permission flows. API 29
did not show that native crash, but its legacy write-permission behavior
prevented the customer file operation from succeeding after an interactive
grant. Pregranted controls completed the file operation.

The shared native stack included GL2Encoder::s_glDrawRangeElements,
FillRectOp::onExecute, GrDirectContext::~GrDirectContext,
SkGpuDevice::~SkGpuDevice, initSkia, initGLES, and
Java_totalcross_Launcher4A_nativeSurfaceChanged. The exact cause was left
open because EGL and Skia identities and destruction-time context state were
not recorded.

References:

- Issue 563: https://github.com/TotalCross/totalcross/issues/563
- I03 report:
  https://github.com/TotalCross/totalcross-performance-lab/blob/investigation/totalcross-7.3.0-functional-validation/investigations/7.3.0-functional/reports/I03-android-egl-lifecycle.md
- Customer reproducer PR 7:
  https://github.com/TotalCross/totalcross-performance-lab/pull/7
- Historical reproduction run:
  https://github.com/TotalCross/totalcross-performance-lab/actions/runs/43113450337
- Historical TotalCross source revision: 5464c21e3107e3f1ce9c287b724829e2bb870c1d.

These are historical results from 7.3.0 and do not establish current-master
behavior.

## Current source inspection

The inspected baseline is 52a947b5295321d7350350bd618c55fb26304c00. The
current SDK build declares version 7.2.2.

Compared with the historical 5464c21e revision, skia.cpp is unchanged. The
Android EGL code in gfx_Graphics_c.h is also unchanged; the only file diff is
an iOS-only surface-change query helper.

The current source sequence on native surface replacement is:

1. androidApplySurfaceChange obtains the replacement ANativeWindow.
2. If graphics were initialized, androidDestroyEGL unbinds and destroys the
   old EGL context, surface, and display.
3. The old ANativeWindow is released and the replacement is stored.
4. initGLES creates and makes the replacement EGL context current.
5. initGLES calls initSkia.
6. initSkia first calls destroySkiaScreen, which resets the global Skia
   surface and canvas references.

This sequence matches the historical hypothesis but does not show whether the
old context was valid or current at Skia resource destruction.

## Current-baseline runtime result

The current-source SDK and Android ARM64 runtime were built from baseline
52a947b5295321d7350350bd618c55fb26304c00. The PR 7 exact customer source and
marker-only variant were deployed to the installed API 30 ARM64 emulator.

The first attempt stopped before permission handling because the Android UI
resource path lacks floatingFrg.png and outlined_edit.png. Both files exist in
the same source tree's Material resource folder. For the reproduction only,
those two assets were added under the expected Android names while generating
a disposable TCUI.tcz; the temporary source aliases were removed immediately.
The customer Java source and production graphics code were unchanged. This
overlay is test provenance, not a production resource correction.

All six bounded phases then reached permission handling. In the trace
grant-in-place phase, MANAGE_EXTERNAL_STORAGE changed from ignore to allow,
the customer operation recorded successful create and delete markers, and the
process then received SIGSEGV while returning through
Java_totalcross_Launcher4A_nativeSurfaceChanged. The unmodified exact APK's
grant-in-place logcat also contains Fatal signal 11 immediately after
`initSkia`. The marker-only tombstone contains
GL2Encoder::s_glDrawRangeElements and the Skia cleanup frames seen historically.
The pregranted trace control created/deleted the directory and stayed alive;
the denied trace reported the expected Operation not permitted error.

The automation returned failure because the grant-in-place trace process did
not remain alive. That is the reproduced defect. The exact variant's summary
sampled the original PID as still present, but its logcat contains a fatal
signal for that PID; process liveness alone is not a valid pass criterion.
This confirms that the defect remains on the recorded current-source baseline
and that the Settings return reaches the failing surface callback. It does not
prove why Skia cleanup issues graphics work in the observed state.

The full assertions, provenance, native stack excerpt, screenshot, and command
details are in evidence/M1-api30-reproduction.md. The initial startup-blocked
attempt remains recorded in evidence/M1-api30-run.md and
evidence/M1-api30-startup-error.png.

## Milestone 2 lifecycle diagnostics

The diagnostic bundle was built from the same baseline with the default-off
`TC_ANDROID_EGL_LIFECYCLE_DIAGNOSTICS` option enabled through Gradle. Java and
native logs correlated on API 30 by surface generation, timestamp, and event
thread. The Java `Surface` identity remained constant across the permission
return while `ANativeWindow_fromSurface` returned a different native window.

In the focused trace grant-in-place phase, `/sdcard/asd` was created and
deleted successfully. On return from Settings, generation 5 replaced the
native window. Native sequence 52 unbound/destroyed the previous EGL context
`0xb4000071a832ce50`; sequence 63 made replacement context
`0xb4000071a834bf90` current. At sequence 68, `skia.surface.reset.begin`
reported that replacement context as current while the old Skia context
`0xb4000071b8313ef0` and old surface `0xb40000717830f190` were still tracked.
There was no reset-end event. The process received SIGSEGV 82 ms after reset
began.

The tombstone stack reaches `GL2Encoder::s_glDrawRangeElements`,
`GrDrawingManager::flush`, `GrDirectContext::~GrDirectContext`,
`SkSurface_Gpu::~SkSurface_Gpu`, `destroySkiaScreen`, `initSkia`, and
`initGLES`. It shows the old Skia surface's pending draw work being flushed as
that surface and its context are destroyed. This strongly implicates the
context mismatch; it does not replace the controlled M3 ordering comparison.

The paired trace pregranted control created/deleted `/sdcard/asd`, had no
permission prompt, completed its Skia reset with its EGL context current, and
kept the same process alive. The initial all-phases harness invocation timed
out sending Back through ADB after the exact-app phases. Focused trace phases
were run directly afterward; manual rotation and standalone background/
foreground remain untested.

Build/runtime artifact hashes, commands, environment, and compact identity and
stack records are in evidence/M2-api30-lifecycle-diagnostics.md and
evidence/M2-api30-lifecycle-sequence.log. Full logs and generated APKs remain
outside Git in the M2 results directory.

## Milestone 3 causal comparison

The isolated API 30 candidate called `destroySkiaScreen()` on the existing
graphics/event thread before destroying the still-current old EGL context.
It preserved surface generations, native window ownership, and replacement
context initialization. Candidate-only build switches and source edits were
removed after the experiment; the replayable patch is
`diagnostic-patches/M3-pre-egl-skia-cleanup-candidate.patch.gz`.

The M2 grant-in-place trace baseline crashed when old Skia cleanup started
after EGL replacement. With only the cleanup order changed, the candidate
passed the initial grant-in-place run plus five repetitions, denied-return,
pregranted, and one rotation/background/foreground control. Old-context Skia
reset ended before EGL teardown; replacement Skia initialization completed.
Grant and pregranted filesystem create/delete operations succeeded, denial
returned the expected `Operation not permitted`, the app stayed responsive,
and no original native crash appeared. The rendered customer surface is
preserved as `evidence/M3-api30-candidate-rendered.png`; the ordered events
and repetition summaries are in `evidence/M3-api30-candidate-sequence.log`.

This controlled API 30 ARM64 comparison confirms the EGL/Skia lifetime cause
for the exercised surface-recreation paths. It does not constitute production
implementation or cross-API validation. The missing `floatingFrg.png` and
`outlined_edit.png` resources remain an independent test-input issue handled
only by the disposable TCUI overlay. The M2 harness ADB Back timeout remains
an independent automation issue; M3 used focused runs and did not correct it.

The pinned Skia revision is `158dc9d7` (`skia-158dc9d7-r8`). Its valid-context
API `releaseResourcesAndAbandonContext()` releases resources before native
context destruction; its lost-context API `abandonContext()` prevents backend
3D calls from resource destructors. The production contract is to clean up the
old screen surface on its owning graphics thread while its EGL context is
current, before EGL/window teardown. If that context is already unavailable,
abandon its direct context before dropping GPU wrappers; do not issue cleanup
GL calls through the replacement context. No broader context-loss redesign
was tested or implemented.

## Milestone 4 resumed validation

The M4 production path is described in the decisions and checkpoint. Review
identified a concrete initialization defect: `initSkia()` dereferenced a null
`SkSurface` and returned no success status. It now checks direct-context,
surface, and canvas creation and propagates failure through Android GLES and
software screen creation. Failed EGL/Skia setup clears EGL state before
returning. A second runtime finding came from the failed replacement test:
`androidApplySurfaceChange()` marks the screen not ready, but `updateScreen()`
could still call `skia_shiftScreen()` with no canvas. The Android update path
now returns while paused or while `screen.surfaceReady` is false. A later
surface callback retries initialization.

The default-off ARM64 Release build and diagnostics/test-enabled ARM64 Release
build both passed. The 5-case cleanup policy C test passed. On API 30 ARM64,
the test hook successfully unbound and destroyed the old EGL context before
Skia cleanup; the `abandonContext()` path completed before EGL teardown and a
replacement EGL/Skia surface initialized. The failed EGL initialization hook
first reproduced a SIGSEGV in `SkCanvas::restoreToCount()` via
`skia_shiftScreen()`/`updateScreen()`. After the readiness guard, the same
injection left the app process alive; clearing it and causing a later surface
callback initialized EGL and Skia successfully. A separate test-only Skia
surface failure injection exercised the failure return and successful retry.
The fail hook nulls the just-created backend surface to exercise this branch;
it does not claim a driver-generated `MakeFromBackendRenderTarget()` failure.
The EGL-init injection returns before display allocation, so it does not
validate every partial EGL allocation failure.

Five consecutive forced EGL replacements on a running application-level
TotalCross probe passed. Each per-iteration evidence record orders old Skia
cleanup completion before EGL destroy, replacement EGL current before Skia
initialization completion, and confirms the app stayed alive. Every captured
post-replacement PNG contained exact red/yellow, blue/white, and green/magenta
pixel regions from Java-owned images; the shared image appeared in two
controls. A cyan/black image created after recreation was visible as well.
Screenshots and machine-readable pixel/event summaries are preserved in
`evidence/M4-api30-render-*.png` and `evidence/M4-api30-five-replacements.json`.

The default-off runtime started, displayed probe content, returned from
background, and terminated. Its captured post-resume screen did not preserve
the complete expected layout, so this is partial rendering evidence and not a
default-off pixel pass. The corrected original customer permission app's
grant-in-place, denied-return, and pregranted cases were not rerun during this
resumed interval. M3's permission passes remain evidence for the isolated
candidate, not the permanent build. The missing `floatingFrg.png` and
`outlined_edit.png` resources and the ADB Back timeout remain independent and
unfixed. Full build logs, APKs, and logcats remain under
`/tmp/codex-android-skia-egl-m4/`; compact results and source/binary hashes are
in `evidence/M4-api30-resumed-validation.md`.

## Milestone 5 API 36 functional validation

The default-off ARM64 Release runtime ran on the API 36 ARM64 emulator using
the recorded compatible customer, marker, and graphics-probe APKs. Customer
grant-in-place and denied-return both returned from Settings to the same live
PID with app-op state `allow` and `ignore`, respectively. The marker app
created and deleted `/sdcard/asd` when access was granted, including a
pregranted control. On denied return it remained alive, kept app-op `ignore`,
and logged `Error Code: 13 - Permission denied`; no directory was created.

The graphics probe reported two shared-image controls and one retained image.
After portrait/landscape/portrait, Home/foreground, and Settings return, exact
counts for red, yellow, blue, green, and magenta content remained unchanged.
The orientation round-trip shifted the probe's image layout down 65 pixels;
all color bounds moved uniformly and later portrait captures preserved that
layout. This is a layout translation, not missing image content. A newly
created cyan image and its black interior rendered with exact pixel checks.
The default-off run did not record EGL destroy/create. A separate diagnostic
build Settings-return control recorded valid-current Skia cleanup, EGL
destruction, replacement EGL current, and replacement Skia initialization in
that order. No fatal native crash signature appeared in the retained logs.

The retained marker-denied summary has a false `denied` boolean because its
classifier matched only `Operation not permitted`. The raw API 36 log contains
`Permission denied`; the new M5 scenario evidence classifies this expected
denial correctly. API 35 and API 29 were unstarted at that API 36 checkpoint. See
`evidence/M5-api36-validation.md`, machine-readable assertions, and the source
log hashes there.

## Milestone 5 API 35 functional validation

The same default-off ARM64 Release runtime and compatible APKs passed focused
API 35 testing on the hardware-accelerated `Codex_TC730_API35_ARM64` AVD.
Exact customer grant-in-place and denied-return cases returned from Settings
to their original live PIDs with app-op `allow` and `ignore`. The marker app
created/deleted `/sdcard/asd` after grant and pregrant; denied-return kept
permission `ignore`, logged `Error Code: 13 - Permission denied`, and did not
create the directory. The raw log was classified with the corrected denial
matcher.

The graphics probe retained exact red/yellow, blue, green, and magenta pixel
counts through portrait/landscape/portrait, Home/foreground, and Settings
return. Its new cyan image appeared with an exact black interior sample.
Application PIDs and focus were preserved, and the native/Java crash scan had
no matches. The API 35 default-off run suppressed lifecycle logs, so it does
not prove EGL destroy/create; callbacks are not treated as replacement proof.
The existing ordered API 30 and API 36 diagnostic replacement evidence was
reused, and no API 35 diagnostic replacement control was run. API 29 remains
unstarted pending explicit authorization. See `evidence/M5-api35-validation.md`
and its machine-readable pixel, scenario, screenshot, and log evidence.

## Milestone 5 corrected-runtime validation

The existing default-off ARM64 Release runtime and compatible artifacts were
validated on local hardware-accelerated ARM64 emulators running API 29, 30,
35, and 36. The focused customer grant, denied-return, and pregranted cases
passed on APIs 30, 35, and 36. API 29 passed its legacy storage permission
cases without using MANAGE_EXTERNAL_STORAGE. The marker app's create/delete
results matched actual WRITE permission; denial returned error 13 and left no
/sdcard/asd path. The API 29 exact customer APK does not emit filesystem
markers, so the marker app is the direct file-operation assertion.

Default-off graphics rendering passed on all four APIs with exact pixels for
retained/shared images through rotation and foreground transitions, and exact
new-image pixels. On API 29, the portrait/landscape/portrait and Home/foreground
captures preserved the exact red, yellow, blue, green, and magenta counts; the
new cyan image and black interior sample also matched. This proves rendering
after those natural transitions, not that EGL context replacement occurred.

EGL replacement under default-off logging is not established on APIs 29, 30,
35, or 36. The accepted diagnostic API 30 replacement cycles and API 36 natural
Settings-return event sequence provide separate lifecycle-order evidence.
API 29 and API 35 diagnostic replacement controls were not repeated. No
focused corrected-runtime log contained a fatal native or Java crash signature.
The API 29 details are in evidence/M5-api29-validation.md, its scenario and
pixel JSON, and the compact permission excerpts.

The official historical 7.3.0 crash remains supported on API 30/35/36, while
API 29 remains a compatibility control. No M5 result changes the independent
missing TCUI image resources or full-harness ADB Back timeout; neither was
investigated or fixed. The shared non-Android initSkia return-contract path
still needs relevant compilation coverage in final PR review.

## Milestone 6 final integration review

Boundary C is closed as **INCOMPLETE**, not as a desktop compatibility pass.
Hosted run 46221527311 built and linked the selected Skia/software/SDL
configuration on macOS ARM64 and verified Mach-O ARM64 outputs. The same run
compiled and linked the Win32 build, but did not preserve the PE binary or
complete its pointer-size and PE-machine assertions. Linux x86_64 stopped
before compiling source at the build-identity step. A focused follow-up,
46226270443, failed in temporary workflow source packaging before either
target started. The CI log did not name the path that failed the clean-source
assertion. A Python bytecode-cache side effect is only a hypothesis, not a
confirmed file-level finding. Desktop GLES was not part of the selected
software-surface configurations.

The clean integration branch was reviewed against refreshed `origin/master`
`6beef491f28c63aa364d3661dd5c37ccff01fb0d`. Its HEAD is
`3a200e50cb9a2a49e7f95a68377a45cf938433f8` and tree is
`8408893fb78fc5f64afef04211aeda61d19228cf`. The branch has four logical
commits and ten changed VM files. The production changes and permanent tests
match the validated investigation correction; the branch has no temporary
workflow changes, diagnostic artifacts, or investigation-only sources. No
material defect was found. Boundary D made no production changes and ran no
builds or tests.

The accepted Android evidence has three distinct scopes. M5's default-off
runtime passed the focused permission and pixel-rendering matrix on APIs 29,
30, 35, and 36 without the original crash. Diagnostic event logs directly
confirmed five ordered replacements on API 30 and a natural Settings-return
replacement on API 36. Default-off runs rendered correctly but did not establish
EGL destroy/create on any API. The clean integration runtime was separately
built and exercised on API 36: grant-in-place returned both apps to live
processes and the marker filesystem assertion passed, but exact-customer
filesystem proof, new-image interaction, graceful termination, and direct
default-off EGL replacement remained blocked or unrun. See the M5 summary and
M6 Boundary B records for their exact per-case outcomes.

The missing `floatingFrg.png` and `outlined_edit.png` Android UI resources
remain an independent packaging issue handled only by a disposable TCUI
overlay during earlier validation. The ADB Back timeout remains a separate
test-harness limitation. Neither was corrected. The proposed issue updates,
final PR description, and workflow scope are prepared under `drafts/`; none
was submitted remotely.
