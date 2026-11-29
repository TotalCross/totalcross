<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Investigate Android Skia and EGL surface lifecycle

This ExecPlan follows AGENTS.md and .agent/PLANS.md.

## Purpose / Big Picture

Establish whether current master still reproduces the Android native graphics
crash tracked by TotalCross issue 563, prove the resource-lifetime cause with
local ARM64 emulator evidence, and make a narrow Android-only correction if
the evidence supports it.

## Working Set and Resume Protocol

Read CHECKPOINT.md first when resuming. FINDINGS.md contains historical and
current observations; DECISIONS.md contains decisions that constrain future
work; TEST-MATRIX.md tracks cases; evidence/index.md points to compact logs,
provenance, and results. Diagnostic-only patches belong in diagnostic-patches.
FINAL-REPORT.md is completed only at final consolidation.

## Progress

- [x] (2026-11-27) Establish the current master baseline and inspect existing
  investigation evidence. See CHECKPOINT.md and FINDINGS.md.
- [x] (2026-11-27) Reproduce the current-baseline API 30 native crash using
  the customer app and marker-only variant. A disposable UI-resource overlay
  was needed to pass two missing SDK image assets. See
  evidence/M1-api30-reproduction.md.
- [x] (2026-11-27) Instrument Java callbacks and native EGL/Skia identities,
  then reproduce the API 30 trace crash and pregranted control. See
  evidence/M2-api30-lifecycle-diagnostics.md and
  evidence/M2-api30-lifecycle-sequence.log. Stop at Milestone 2 pending
  authorization.
- [x] (2026-11-27) Causally validate the API 30 ordering with an isolated
  candidate that releases screen Skia resources before EGL teardown. Grant,
  deny, pregrant, five additional grant repetitions, and one rotation/
  background/foreground control passed. See
  evidence/M3-api30-causal-candidate.md and
  evidence/M3-api30-candidate-sequence.log. Stop for review before M4.
- [x] Milestone 4: production correction, cleanup-policy tests, exceptional
  recovery, and diagnostic rendering passed. The final resumed API 30 run
  passed exact and marker-only customer grant, denied, and pregranted cases on
  the retained default-off runtime. Default-off pixel counts matched across a
  portrait orientation round-trip, and a new image rendered. That run logged
  surface generations but did not establish EGL destroy/create. Java
  lifecycle INFO logging was still enabled, though all test hooks were off;
  it was suppressed after capture and no repeat was started. All direct
  `initSkia()` callers were reviewed; non-Android software failure propagation
  needs final PR compile coverage. See
  evidence/M4-api30-default-off-closeout.md. Stop for review before M5.
- [x] (2026-11-28) Resume M4 within the authorized interval. A failed EGL
  replacement exposed an event-thread draw with no canvas; the surface-ready
  guard fixed it and the next callback recovered in the same process. Five
  post-replacement images had expected pixel assertions. Preserve the missing
  customer permission cases as pending at that checkpoint; do not start M5.
- [x] (2026-11-28) Complete the final default-off API 30 customer and rendering
  checks from checkpoint `9542e4d8`. Both application variants pass all three
  permission states without the native crash; the probe passes exact portrait
  pixels before/after rotation and after new-image creation. Default-off EGL
  replacement itself remains unestablished. See
  evidence/M4-api30-default-off-closeout.md. Stop before M5.
- [x] (2026-11-28) Complete the authorized Milestone 5 API 36 functional
  slice on the existing hardware-accelerated ARM64 AVD. Customer and marker
  permission flows passed; exact retained/shared/new-image pixels remained
  present through rotation, background/foreground, and Settings return. See
  evidence/M5-api36-validation.md. API 35 awaited authorization at that
  checkpoint; it is now recorded in the following progress item.
- [x] (2026-11-28) Complete the authorized API 35 functional slice using the
  reused default-off ARM64 Release artifacts. Exact customer and marker
  permission flows passed; the graphics probe preserved exact pixels through
  rotation, Home/foreground, Settings return, and new-image creation. API 35
  default-off EGL replacement was not established; no diagnostic replacement
  control was repeated. See evidence/M5-api35-validation.md. Stop before API 29.
- [x] (2026-11-28) Complete the authorized API 29 compatibility slice using
  the reused default-off artifacts. Exact customer and marker legacy-storage
  cases passed; retained/shared/new-image rendering passed exact pixels through
  rotation and Home/foreground. Default-off EGL replacement was not inferred
  from rendered pixels. See evidence/M5-api29-validation.md.
- [x] (2026-11-28) Consolidate API 29/30/35/36 functional outcomes and
  diagnostic replacement evidence in evidence/M5-summary.md. Pause before M6.
- [x] (2026-11-29) Execute the authorized M6 Boundary B clean integration
  API 36 slice. The integration Release runtime and retained cleanup-policy
  test passed; exact and marker grant-in-place returned to live processes,
  marker create/delete passed, and retained/shared image pixels matched across
  natural orientation recreation. Exact customer filesystem proof, new-image
  interaction, graceful termination, and direct default-off EGL replacement
  were blocked or not run. See evidence/M6-boundary-b-api36-validation.md.
  Pause for review before Boundary C.
- [x] (2026-11-29) Close Boundary C as INCOMPLETE after hosted runs 46221527311
  and 46226270443. Preserve macOS ARM64 compilation/linking and architecture
  as PASS, Windows Win32 compilation/linking as PASS, Windows architecture as
  BLOCKED, Linux x86_64 compilation/linking as BLOCKED, and desktop GLES as
  NOT_APPLICABLE. A Python bytecode-cache side effect is a plausible
  explanation for the final clean-source assertion, but CI did not identify an
  offending file. Do not repair or dispatch the temporary workflow again.
- [x] (2026-11-29) Complete Boundary D documentation-only closeout: review the
  clean integration branch against current master, prepare issue and PR drafts,
  record canonical PR workflow scope, and preserve remaining pre-merge gates.
  Boundary C remains INCOMPLETE with independent per-platform outcomes; the
  Python bytecode-cache cause is unconfirmed. No PR or remote issue update was
  submitted. Pause for final approval.

## Current Architecture and Scope

Android nativeSurfaceChanged reaches androidApplySurfaceChange in
TotalCrossVM/src/nm/ui/backend/graphics/gles/gfx_Graphics_c.h. Before the
correction, replacement destroyed EGL before old screen Skia cleanup. M2
recorded the old Skia surface being released while the replacement context
was current; M3's isolated ordering candidate completed cleanup on the old
current context before EGL teardown. The permanent implementation preserves
the graphics thread, surface generation, and native-window ownership. It
validates the associated EGL context and binding, uses normal Skia cleanup
while valid/current (rebinding a valid non-current context when appropriate),
and abandons the associated GrDirectContext before releasing GPU wrappers if
the underlying context is lost or unavailable. It initializes replacement
Skia resources only after EGL initialization succeeds.

Scope is Android Skia/EGL surface recreation only. Permission recovery,
SQLite, other platforms, graphics optimization, physical devices, and remote
runtime tests are excluded by the user request.

## Plan of Work

1. Preparation and baseline reproduction: use current origin/master, the
   existing customer and diagnostic applications, and installed ARM64 API 30.
   Record actual permission state, application completion, rendering, and
   native crash evidence.
2. Lifecycle instrumentation: correlate surface callbacks, EGL identities,
   Skia resources, and owning threads with ordered event identifiers.
3. Causal validation: compare equivalent baseline and diagnostic teardown
   ordering runs. Do not change production behavior before the evidence gate.
4. Production correction: preserve the graphics thread and window ownership
   contracts; release valid-context resources before EGL teardown and handle
   lost contexts using supported Skia APIs.
5. Functional validation: run the specified local ARM64 emulator matrix and
   focused graphics regression application.
6. Final review: audit scope, commits, evidence, tests, and remote HEAD.

Every milestone ends with a commit and remote synchronization, followed by a
pause for explicit user authorization to continue.

## Surprises & Discoveries

- The requested local and remote branch already exists at the same SHA as
  origin/master. The isolated worktree is clean, so it is being reused without
  moving or rewriting the branch.
- Current master declares SDK version 7.2.2. The historical crash evidence
  used the official 7.3.0 runtime; this campaign must build from the current
  source baseline.
- The current Android EGL and Skia lifecycle source is unchanged from the
  inspected 7.3.0 revision. The only difference in the GLES backend header is
  an iOS-only helper.
- The installed API 30 ARM64 system image boots with host GPU acceleration
  when requested on the emulator command line, although its AVD config has
  GPU acceleration disabled.
- The current-source customer APK aborts during UI-style resource loading
  because floatingFrg.png and outlined_edit.png are absent from its Android
  resource path. Both have same-name Material assets. A temporary test-only
  overlay allowed the reproducer to reach its Activity transition.
- On API 30, returning from the in-place storage permission screen reproduces
  the native SIGSEGV in both the exact customer app and marker-only variant.
  The captured stack reaches initSkia, initGLES, and nativeSurfaceChanged.
  This establishes current-baseline reproduction, not resource-lifetime cause.
- M2 log order shows the old EGL context is unbound and destroyed before the
  old Skia screen surface is reset. The replacement EGL context is current at
  reset; the tombstone shows a queued Skia flush entering GL2Encoder before
  SIGSEGV. The pregranted trace control completes without a crash, but this
  comparison does not isolate teardown order.
- M3 changes only the order of the existing screen cleanup call in the
  candidate. Grant-in-place, denied-return, pregranted, five repeated
  grant-in-place runs, and one rotation/background/foreground control all
  completed without the original crash. Every candidate transition logged
  `skia.surface.reset.end` before `egl.destroy.begin` on the old current
  context, followed by replacement `skia.init.end`.
- The pinned Skia release is `158dc9d7-r8`. Its `GrDirectContext` API
  distinguishes valid-context `releaseResourcesAndAbandonContext()` from
  lost-context `abandonContext()`. The production contract is documented in
  evidence/M3-api30-causal-candidate.md; no production fix is present yet.

## Decision Log

- Reuse the existing clean branch fix/android-skia-egl-surface-lifecycle at
  origin/master SHA 52a947b5295321d7350350bd618c55fb26304c00. Recreating or
  moving an already published branch would risk overwriting existing work.
- Build runtime artifacts from this source baseline. Historical 7.3.0 APKs
  are evidence only and cannot establish current master behavior.
- Runtime tests remain local, hardware-accelerated ARM64 emulators only.
- Keep the missing Android UI assets as a test-input issue for this campaign:
  add only their same-name Material counterparts to a disposable TCUI archive.
  Do not change production resources or customer Java as part of the graphics
  correction.

## Validation and Acceptance

Milestone 1 requires a current-source SDK and ARM64 runtime, API 30 customer
and diagnostic application runs, permission and completion assertions, and
captured native logs. Later validation stays local and follows the user's
specified emulator matrix. Do not run CI, physical-device, non-Android, or
performance tests.

## Risks and Open Questions

- The old harness builds against the pinned 7.3.0 distribution. Determine the
  smallest adaptation needed to use the current-source SDK without changing
  the customer Java operations.
- The M3 candidate establishes teardown ordering as causal for the reproduced
  API 30 cases; implementation and broader API validation remain future gated
  milestones.
- Existing API 30 AVD metadata reports a missing image despite the installed
  image being present; emulator boot and renderer were verified directly.

## Idempotence and Recovery

All source changes and commits stay in the isolated worktree. The main checkout
contains unrelated untracked files and must remain untouched. Keep APKs,
emulator state, dependency caches, and build output out of Git. If an emulator
or build fails, preserve logs and classify the result before retrying.

## Outcomes & Retrospective

Milestone 1 reproduced the current-baseline failure. Milestone 2 captured the
old-Skia/new-EGL mismatch, and M3 established the cleanup order as causal.
M4 implemented the valid/current release path, non-current rebind check, and
lost/unavailable abandon path, with cleanup before EGL teardown. The policy
test and diagnostics/default-off Release builds pass. The resumed API 30
campaign passed context-loss handling, EGL and Skia initialization failure
recovery, repeated empty cleanup, five diagnostic EGL replacements, corrected
customer permission scenarios, and exact default-off pixel assertions across
orientation and new-image creation. Surface generations advanced in the
default-off run, but it did not log EGL destroy/create. The Java lifecycle
logger was still at INFO for the API 30 screenshot run and was suppressed
afterward; no repeat occurred before that interval's cutoff. The missing
TCUI assets and ADB Back timeout remain independent. M4 is complete. The
authorized M5 API 36 slice also passes: exact and marker grant/denied flows
returned to live processes, marker filesystem outcomes matched permission
state, and retained/shared image pixel counts remained exact across rotation
and background/foreground transitions. A new image rendered. A separate
diagnostic Settings-return run on API 36 recorded ordered valid Skia cleanup,
EGL destruction/recreation, and replacement Skia initialization. The
default-off API 36 and API 35 graphics runs did not log EGL replacement. API
35 functional cases now pass without an API-specific diagnostic control; the
existing API 30/API 36 ordered evidence was reused. API 29 remains unstarted;
stop pending authorization.

## Revision Note

Updated after the M5 API 35 slice: API 35 customer and marker cases and
default-off screenshot assertions are indexed. API 29 remains pending. The
final PR still needs affected non-Android compilation.
