<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# M6 Boundary B — clean integration API 36 slice

## Scope and provenance

Boundary A integration branch `fix/android-skia-egl-surface-lifecycle-pr` was
verified at `3a200e50cb9a2a49e7f95a68377a45cf938433f8`; the investigation branch
remains at `6180507ad4f2f4a49a350b8e43383060c1a01c56`. The clean branch contains
the intended production correction and permanent regression coverage. Its
production cleanup ordering and context-validity decision match the validated
investigation implementation; investigation-only lifecycle diagnostics are
absent. No production source was changed in Boundary B.

The clean integration ARM64 standard Release build passed. It used the pinned
native dependency checkout and compatible SDK artifacts. Runtime, APK, SDK,
probe, and customer APK hashes; build configuration; emulator identity; and
zeroed diagnostic properties are recorded in
`M6-boundary-b-api36-results.json`. `TC_ANDROID_EGL_LIFECYCLE_TESTS` was OFF;
the clean runtime lacked investigation diagnostic strings.

## Focused outcomes

The exact customer and marker applications launched on the hardware-accelerated
API 36 ARM64 emulator. Both opened All Files Access Settings, received a grant
in place, and returned to their existing process. Actual UID app-op state was
`allow`. The marker application logged successful creation and deletion of
`/sdcard/asd`. The exact customer application had no explicit filesystem
operation assertion captured; the absence of a leftover path does not prove
create/delete, so that assertion is BLOCKED. A focused 6,404-line logcat scan found no `Fatal signal`, `FATAL EXCEPTION`,
`SIGSEGV`, tombstone, or libtcvm crash signature (full log SHA-256
`a44f970a63320c56fb47981955db58faa0b4aee823a550c83f42609c90fb73c9`; retained outside Git at
`/tmp/codex-m6b-api36-logcat.txt`).

The application-level graphics probe built and ran on the clean default-off
runtime. The natural portrait-landscape-portrait transition kept the same app
process alive. Equivalent portrait screenshots retained exact RGB24 color
counts and representative samples for existing shared, retained, and newly
retained screen images. Captures and the assertion data are
`M6-api36-default-off-*.png` and `M6-api36-pixel-assertions.json`. A bounded
button tap produced no application marker; its follow-up capture has zero cyan
pixels and a white new-image sample. Because input delivery is unconfirmed,
new-image rendering and interaction are BLOCKED, not failed. The capture is
`M6-api36-default-off-after-button-tap.png`.

No EGL destroy/create instrumentation is present in the clean runtime. The
natural orientation transition and rendered pixels do not establish that EGL
was replaced. Confirmed EGL replacement is therefore NOT_RUN. Normal app
termination was also not asserted. Denied-return and pregranted API 36 cases
were outside this Boundary B slice and remain NOT_RUN. Individual statuses are
listed in the JSON record.

## Permanent regression coverage

The retained cleanup-policy test compiled with warnings as errors and passed all
five cases. The application graphics probe source compiled against the SDK jar.
The full exceptional injection matrix was not repeated.

## Boundary decision

Boundary B's core clean-branch provenance, Release build, grant-in-place flows,
marker filesystem operation, retained/shared rendering, and regression checks
passed. Exact-customer filesystem operation evidence, post-transition newly
created-image rendering, confirmed default-off EGL replacement, interaction,
and graceful termination remain blocked or unrun. Preserve these distinctions
for review; do not infer them from a live process or surface transition. No
Boundary C, PR, issue change, merge, four-API matrix, or non-Android build was
started. Missing TCUI resources and the unrelated ADB Back timeout were not
revisited.
