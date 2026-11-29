<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Investigation checkpoint

## Current milestone

Milestone 6 Boundary C is closed as INCOMPLETE. macOS ARM64 compilation,
linking, and architecture verification passed; Windows Win32 compilation and
linking passed, while its binary architecture verification is BLOCKED; Linux
x86_64 compilation and linking are BLOCKED. Desktop GLES is NOT_APPLICABLE to
the selected software configurations. Run 46226270443 stopped before either
target build at a temporary workflow source-packaging assertion. A Python
bytecode-cache side effect is only a hypothesis: CI did not identify an
offending path. Do not repair or dispatch that workflow again. Boundary D is
authorized and complete; the integration branch remains unchanged. See
`evidence/M6-boundary-c-nonandroid-compatibility.md` and
`evidence/M6-boundary-c-workflow-results.json`.

## Completed sub-milestones

- Read repository instructions, ExecPlan conventions, and the logical-commits
  and validate-headers skills.
- Inspected branches, worktrees, and local changes. The main checkout has
  unrelated untracked work; the isolated target worktree is clean.
- Refreshed origin/master and confirmed the requested local and remote branch
  already points at that exact revision.
- Reviewed issue 563, the existing I03 report, reproducer PR 7, and historical
  workflow run 43113450337.
- Inspected current Android EGL and Skia source against the historical 7.3.0
  revision.
- Booted the installed API 30 ARM64 AVD with host GPU acceleration and
  confirmed API 30, ARM64, and the Apple M1 Pro OpenGL ES renderer.
- Built the current-source SDK and Android ARM64 release bundle. The first
  harness attempt stopped at missing Android UI resources before any
  permission or filesystem scenario.
- Confirmed the Android resource directory is missing floatingFrg.png and
  outlined_edit.png, both available by the same names in the Material folder.
  Added these only to a disposable TCUI archive for testing; the repository
  source assets were removed immediately after generation.
- Rebuilt the exact customer and marker-only APKs from baseline SDK/runtime
  artifacts and ran all six permission phases on the API 30 ARM64 AVD.
- Reproduced SIGSEGV on return from the in-place permission screen in both
  customer and marker-only APK logcats. The trace variant confirmed successful
  directory create/delete before the surface callback crash.
- Preserved compact crash evidence, scenario assertions, artifact hashes, and
  the post-crash emulator screenshot in evidence/M1-api30-reproduction.md.
- Added default-off Java/native EGL and Skia lifecycle diagnostics and built a
  diagnostic Android bundle. See evidence/M2-api30-lifecycle-diagnostics.md.
- Reproduced the API 30 trace grant-in-place crash with ordered identity logs:
  old EGL context teardown precedes old Skia surface reset, which flushes via
  GrDirectContext destruction and crashes in GL2Encoder. The pregranted trace
  control created/deleted the directory and remained alive.
- The full harness invocation timed out in ADB cleanup after its exact-app
  phases; focused trace grant-in-place and pregranted phases were run directly.
- Reused retained M2 diagnostic APKs/logs and tested one isolated candidate
  that released the screen Skia surface on the event thread before old EGL
  teardown. See evidence/M3-api30-causal-candidate.md.
- Candidate grant-in-place, denied-return, and pregranted scenarios passed.
  Five additional grant-in-place repetitions also passed with cleanup-end
  before EGL teardown and replacement Skia initialization recorded each time.
- One rotation/background/foreground control observed rotation, pause/resume,
  surface callbacks, continued process responsiveness, and no native crash.
- Confirmed the pinned Skia API provides `abandonContext()` for an already
  lost context and `releaseResourcesAndAbandonContext()` while the native
  context is still valid. No production code change was retained.

## Baseline revision

52a947b5295321d7350350bd618c55fb26304c00

This is the initial source baseline and was equal to origin/master and
origin/fix/android-skia-egl-surface-lifecycle after fetch on 2026-11-27. On
resume, origin/master advanced to 6beef491f28c63aa364d3661dd5c37ccff01fb0d;
the intervening commits did not modify the Android EGL/Skia code or SDK
resource/build paths relevant to this result. The investigation branch remains
on its recorded baseline.

## Last completed commit

M1 baseline reproduction commit: c59a6ac2fee0018d2a75402e43aa46397a0d9d38.
M2 diagnostics commit: 7b86b52b00a1933453581db575af76f774a42c05.
M3 candidate and evidence are included in this milestone's checkpoint.

## Current hypothesis

During the reproduced replacement, the old EGL context is destroyed before
the old Skia surface is reset. The new EGL context is current while the Skia
surface still tracks the old context; surface destruction flushes queued
GrDirectContext work and SIGSEGVs in the GL encoder. This strongly supports
the lifetime hypothesis. Releasing the screen surface on the same thread while
the old context remains current, before EGL teardown, prevented the reproduced
API 30 crashes in the grant-in-place and denied-return candidate flows.

## Confirmed findings

- Historical official 7.3.0 evidence reported four native crashes on each of
  APIs 30, 35, and 36, and no corresponding native crash on API 29.
- Current master preserves the historical Android teardown ordering in the
  inspected GLES and Skia files.
- An API 30 ARM64 emulator is installed and can run with host GPU acceleration.
- The current-source APK opens unhandled FileNotFoundExceptions for two
  missing Android UI resources before entering the customer test. A disposable
  overlay with the existing Material floatingFrg.png and outlined_edit.png
  allowed startup without changing customer Java or production source.
- The exact customer APK and marker-only APK show SIGSEGV after the in-place
  permission grant and return to the app. The trace variant recorded successful
  directory creation and deletion before the crash.
- The native backtrace includes GL2Encoder::s_glDrawRangeElements,
  FillRectOp::onExecute, GrDirectContext::~GrDirectContext,
  SkGpuDevice::~SkGpuDevice, initSkia, initGLES, and
  Java_totalcross_Launcher4A_nativeSurfaceChanged.
- M2 logs correlate the old and replacement EGL contexts with the Skia surface
  and context identities. At `skia.surface.reset.begin`, the replacement EGL
  context was current but the tracked Skia context was the old one. The
  tombstone runs through `GrDrawingManager::flush`,
  `GrDirectContext::~GrDirectContext`, `SkSurface_Gpu::~SkSurface_Gpu`, and
  `destroySkiaScreen`.
- A focused trace pregranted control completed the same file operation and
  retained its process; its Skia surface reset began and ended with the
  associated EGL context current.
- M3 candidate logs show old-context Skia surface reset completion before
  `egl.destroy.begin`, followed by replacement `egl.create.madeCurrent`,
  `skia.init.end`, and Java surface acceptance. Six grant-in-place runs
  created/deleted `/sdcard/asd`, retained their processes, and had no SIGSEGV.
- Denied-return reported the expected permission failure, completed old-context
  cleanup before EGL teardown, and returned to the live application. The
  pregranted control passed. Rotation plus Home/foreground also completed with
  callbacks, rendering, and no native fatal signal.
- The dependency pin is Skia `158dc9d7` (`skia-158dc9d7-r8`). Its documented
  lost-context path is `GrDirectContext::abandonContext()` before releasing
  surface wrappers; the valid-context destroy path supports releasing Skia
  resources before invalidating EGL.

## Rejected hypotheses

None.

## M5 progress

Milestone 5 is complete. API 29 legacy-storage scenarios and exact rendering
assertions passed on the reused default-off runtime; API 30, 35, and 36 results
are recorded in their previously completed reports. Rendering and EGL
replacement evidence remain separate: default-off lifecycle events do not
establish replacement on API 29/30/35/36; accepted diagnostic ordering is
retained for API 30 and API 36. The API 29 report, scenario/pixel assertions,
and consolidated cross-API summary are in evidence/M5-api29-validation.md,
evidence/M5-api29-scenario-results.json, evidence/M5-api29-pixel-assertions.json,
and evidence/M5-summary.md. Do not begin M6 without explicit authorization.

## Test environment

- Host: Apple Silicon Mac, arm64.
- AVD: Codex_TC730_API30_ARM64.
- System image: android-30/google_apis/arm64-v8a.
- Device fingerprint: google/sdk_gphone_arm64/emulator_arm64:11/RSR1.240422.006/12134477:userdebug/dev-keys.
- Renderer: Google (Apple), Android Emulator OpenGL ES Translator (Apple M1 Pro),
  OpenGL ES 3.0 (4.1 Metal - 91.7).
- Emulator is launched read-only with -gpu host and -accel on.
- Runtime result: current-baseline API 30 reproduction; see
  evidence/M1-api30-reproduction.md.
- M2 diagnostic bundle, lifecycle sequence, and focused controls:
  evidence/M2-api30-lifecycle-diagnostics.md and
  evidence/M2-api30-lifecycle-sequence.log.
- M3 causal candidate results, Skia context-loss API contract, screenshot, and
  ordered sequences: evidence/M3-api30-causal-candidate.md,
  evidence/M3-api30-candidate-rendered.png, and
  evidence/M3-api30-candidate-sequence.log.

## Available build artifacts

The current SDK jar, AAB, arm64-v8a libtcvm.so, exact APK, and trace APK were
built from the recorded baseline. The test-only package overlays two UI image
assets; hashes, six phase assertions, sanitized native stack, and screenshot are
in evidence/M1-api30-reproduction.md. The M2 baseline and M3 candidate bundles,
APKs, and full logs remain outside Git; the candidate patch and compact
ordered evidence are committed separately.

## Remaining technical question

No unresolved M4 cleanup policy question remains for the exercised Android
paths. The authorized API 29/30/35/36 functional matrix is complete; the
default-off orientation transitions rendered the expected pixels, but those
runs did not establish EGL destroy/create. The separate diagnostic API 30 and
API 36 sequences remain the direct replacement evidence. M1's missing TCUI
resources and M2's all-phase ADB Back timeout remain independent findings and
were not fixed. M6 and non-Android compile review remain pending authorization
and final PR review, respectively.

## Boundary D final checkpoint

The final review compared integration branch
`fix/android-skia-egl-surface-lifecycle-pr` at
`3a200e50cb9a2a49e7f95a68377a45cf938433f8` (tree
`8408893fb78fc5f64afef04211aeda61d19228cf`) with refreshed `origin/master`
`6beef491f28c63aa364d3661dd5c37ccff01fb0d`. It contains exactly four logical
commits and ten VM files limited to the production correction and permanent
regression coverage. No workflow, diagnostic artifact, or investigation-only
file is present, and no material defect was found. Its valid-context and
lost/unavailable-context cleanup paths match the validated investigation
implementation. No builds or tests were run for Boundary D.

Boundary C's final outcomes remain independent: macOS ARM64 compile/link and
architecture PASS; Windows Win32 compile/link PASS; Windows architecture
BLOCKED; Linux x86_64 compile/link BLOCKED; desktop GLES NOT_APPLICABLE. The
bytecode-cache explanation remains unconfirmed. The final report, evidence
index, issue drafts, and PR draft are in this directory and `drafts/`.

At the pre-closeout checkpoint, all three remote branch identities were verified. Investigation branch
`fix/android-skia-egl-surface-lifecycle` had pre-closeout checkpoint
`58216c72cd84e1dec3a414a0d9e79b5d60a34ea2`; integration remains at
`3a200e50cb9a2a49e7f95a68377a45cf938433f8`; temporary workflow remains at
`a1846636937d7ad13e2952f6831ab256d10377fb`. The user is reviewing the
documentation closeout; do not open the PR, modify issue 563 remotely, or
start more validation until explicitly approved.

## Milestone 4 checkpoint update

Production correction commits: 4c128ad88 and d71b21bc7. Policy/test-probe
commit: b9415e205; original cleanup-policy test commit: c5e7b7103. Diagnostic
and default-off ARM64 Release builds passed. The accepted diagnostic evidence
covers context loss, failed replacement recovery, repeated cleanup, and five
ordered EGL replacements with exact image pixels. In the final resumed API 30
run, exact and marker-only customer APKs passed grant-in-place, denied-return,
and pregranted permission cases on the retained default-off runtime. The
default-off graphics probe passed exact portrait pixel checks before and after
an orientation round-trip, then rendered a newly created image. Surface
generation callbacks advanced, but EGL destroy/create was not established in
that default-off run. All direct `initSkia()` callers check its return value;
the shared software path now propagates initialization failure on non-Android
builds, which requires compilation validation in the final PR review. Detailed
identities and compact assertions are in
`evidence/M4-api30-default-off-closeout.md` and
`evidence/M4-api30-default-off-pixel-assertions.json`. Missing TCUI assets and
the unrelated ADB Back timeout remain open. Java lifecycle logging was
suppressed after the rendering run; no repeat was started after the experiment
cutoff. Milestone 5 had not begun when this M4 closeout was recorded.

## Resume protocol

Resume in the isolated worktree
/Users/flsobral/.codex/worktrees/fix-android-skia-egl-surface-lifecycle.
Read this file first. The pre-closeout checkpoint was
`58216c72cd84e1dec3a414a0d9e79b5d60a34ea2`; Boundary D documentation and
drafts are complete. Await final review. Do not open a PR, modify issue 563
remotely, or start another validation campaign before explicit approval.

## M6 boundary A: clean integration branch prepared

Prepared `fix/android-skia-egl-surface-lifecycle-pr` from latest `origin/master`
`6beef491f28c63aa364d3661dd5c37ccff01fb0d`. The clean branch is pushed and
remote HEAD verified at `3a200e50cb9a2a49e7f95a68377a45cf938433f8`.
Its four focused commits carry production EGL cleanup, Skia initialization
failure propagation, cleanup policy tests, and recovery/image-probe coverage.

Transfer review retained the Java image-owner probe and C cleanup-policy test.
Test-only context-loss, repeated-cleanup, EGL-init-failure, and Skia-surface-
init-failure hooks remain behind the default-off `TC_ANDROID_EGL_LIFECYCLE_TESTS`
compile definition. Diagnostic logging/options, investigation documents,
artifacts, screenshots, temporary resource overlays, and the native rendering
helper were excluded. No tests or builds were started in this boundary. Header
validation and staged diff checks passed before each commit. Upstream master
changes to CMake startup validation were preserved during conflict resolution.

All four `initSkia()` call sites now handle the result. The shared software
backend propagates only initialization failure; no non-Android build was run.
Boundary B is next: verify the retained default-off runtime provenance, then
run the focused customer, permission, and graphics-probe scenarios. Do not
start hosted CI compilation or prepare a PR until their authorized boundaries.


## M6 Boundary B: clean integration validation checkpoint

The clean integration branch remains at `3a200e50cb9a2a49e7f95a68377a45cf938433f8`;
its remote identity was verified. Investigation history remains at
`6180507ad4f2f4a49a350b8e43383060c1a01c56`; its remote identity was verified.
No production changes were necessary. The clean default-off ARM64 Release runtime
was built from the integration branch. Artifact provenance and hashes, API 36
permission outcomes, pixel assertions, per-case PASS/BLOCKED/NOT_RUN statuses,
and regression results are in `evidence/M6-boundary-b-api36-results.json`,
`evidence/M6-api36-pixel-assertions.json`, and
`evidence/M6-boundary-b-api36-validation.md`. This checkpoint does not prove
EGL replacement in the default-off configuration. Await explicit authorization
before Boundary C.


## M6 Boundary C: hosted compilation blocker

Hosted dependency preparation and generated bridges passed from integration
revision `3a200e50cb9a2a49e7f95a68377a45cf938433f8` (tree
`8408893fb78fc5f64afef04211aeda61d19228cf`). The final platform run was
46210167576; all three platform jobs stopped at CMake's zlib-ng release lookup
because the isolated workflow passed empty `ZLIB_NG_RELEASE_TAG` values. The
prepared dependency manifest confirms pin `zlib-ng-2.1.6-r3`. No source
translation unit compiled, no binary artifact was produced, and no production
changes were made. Earlier temporary-workflow failures and all job IDs are
indexed in `evidence/M6-boundary-c-workflow-results.json`. The temporary branch
remains separate from the clean integration branch. Resume by correcting its
conditional dependency override handling, then rerun only these three hosted
targets.


## M6 Boundary C resumed run

The corrected workflow at `codex/m6-boundary-c-ci-validation` commit
`739209aa00042c5524c761f3e454e8f4d25d849a` ran once as
46221527311 against integration commit
`3a200e50cb9a2a49e7f95a68377a45cf938433f8` / tree
`8408893fb78fc5f64afef04211aeda61d19228cf`. It reused the verified dependency
and bridge artifacts from run 46210167576. macOS passed. Linux was blocked at
build identity before compile; Windows built and linked but its post-build
architecture check did not pass. No binary output was uploaded, though macOS
artifact identity/hash evidence was. Preserve all completed evidence; any
additional run requires review. Boundary C remains incomplete and Boundary D
has not started.


## M6 Boundary C focused follow-up blocker

Temporary workflow commit `a1846636937d7ad13e2952f6831ab256d10377fb` ran once
as [46226270443](https://github.com/TotalCross/totalcross/actions/runs/46226270443)
against the unchanged integration revision
`3a200e50cb9a2a49e7f95a68377a45cf938433f8` and tree
`8408893fb78fc5f64afef04211aeda61d19228cf`. Clean-checkout verification and
the compatibility-contract check passed. The provenance step then failed its
clean-source assertion after importing `compatibility_contract`. A generated
Python bytecode cache is a plausible cause, but the CI log did not identify
the offending path; this remains a hypothesis. Linux and Windows matrix jobs were
skipped, so neither compiled or linked and no final-run artifacts were
uploaded. This is a temporary workflow setup defect, not a source regression.

Preflight passed YAML parsing, outer and nested Bash syntax, all embedded
Python syntax, unset/non-empty dependency-override behavior, PE32/I386 fixture
acceptance and AMD64/PE32+ rejection, compiler-configuration pointer-size
patterns, artifact-path checks, diff checks, and copyright-header validation.
Prepared dependency and bridge artifacts remain available. Boundary C is
closed as INCOMPLETE due to temporary workflow blockers. Do not repair or
dispatch the temporary workflow again. Boundary D is complete.

## M6 Boundary D documentation closeout

Final production review found four integration commits and ten changed VM
files against refreshed `origin/master` `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
The branch contains only the validated production correction and permanent
cleanup/recovery coverage. No diagnostic instrumentation or workflow edits
were transferred, and no material defect was found. Canonical PR CI is broader
than Boundary C: the merge workflow selects the full build scope for these VM
changes; the native-startup regression workflow also matches
`TotalCrossVM/CMakeLists.txt`. The final PR draft lists those jobs and the
remaining Linux, Windows architecture, and canonical-CI gates.

The final report separates historical reproduction, M2/M3 causality, the
production contract, four-API functional results, diagnostic replacement
evidence, default-off rendering, clean integration validation, and incomplete
desktop checks. The TCUI issue proposal and issue 563 update are prepared but
were not submitted. The ADB Back timeout remains a separate harness limitation.
