<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Draft update for issue 563

## Summary

The Android native crash after returning from the storage permission Settings
screen was reproduced on the API 30 ARM64 emulator with both the customer
application and a marker-only variant. The marker run completed its expected
directory create/delete operations before the app crashed during the returning
surface callback. The same signature is present in the historical 7.3.0
reports.

Lifecycle instrumentation showed that surface recreation destroyed the old
EGL context before releasing the old screen-bound Skia surface. The replacement
EGL context then became current while Skia still owned GPU resources associated
with the old context. Destroying those resources flushed pending GPU work
through the replacement context and crashed in the GLES encoder. This was
confirmed by an isolated API 30 candidate that changed only the cleanup order:
old Skia cleanup completed on the existing graphics thread while the old EGL
context was current, before EGL teardown. The candidate passed six
grant-in-place runs plus denied-return, pregranted, and rotation/background/
foreground controls.

The production correction follows that ordering. For a valid associated EGL
context, it verifies the context/surface and current binding, then performs
normal Skia cleanup while that context is current. A merely non-current context
is not assumed lost; it is rebound when valid. If EGL is already lost or
unavailable, the associated `GrDirectContext::abandonContext()` is called
before releasing GPU-backed wrappers. Replacement Skia resources are created
only after replacement EGL initialization succeeds. Partial initialization and
repeated cleanup are covered by permanent regression tests.

## Validation

- The default-off ARM64 Release runtime passed focused permission and
  deterministic pixel-rendering checks on APIs 29, 30, 35, and 36 without the
  original native crash.
- Instrumented event evidence confirms five ordered API 30 EGL replacements
  and one natural API 36 Settings-return replacement. Default-off runs did not
  establish EGL destroy/create; rendering evidence is separate.
- The clean integration runtime was built with diagnostics and test hooks off
  and exercised on API 36. Both apps returned from grant-in-place Settings;
  the marker filesystem assertion passed. Exact-customer filesystem proof,
  new-image interaction, graceful termination, and direct default-off EGL
  replacement were blocked or not run.
- The cleanup-policy regression test passed its five cases.
- Desktop Boundary C is incomplete: macOS ARM64 compile/link and architecture
  checks passed; Windows Win32 compile/link passed but binary architecture
  verification is blocked; Linux x86_64 compile/link is blocked. Desktop GLES
  was not applicable to the selected software-surface builds.

## Relevant revisions and evidence

- Controlled candidate evidence: commit
  [`88073e5ddfa3e5b4518cefb4598ed835cb7903a0`](https://github.com/TotalCross/totalcross/commit/88073e5ddfa3e5b4518cefb4598ed835cb7903a0).
- M2 ordered diagnostic evidence: commit
  [`7b86b52b00a1933453581db575af76f774a42c05`](https://github.com/TotalCross/totalcross/commit/7b86b52b00a1933453581db575af76f774a42c05).
- M1 current-source baseline: `52a947b5295321d7350350bd618c55fb26304c00`.
- Production investigation commits: `4c128ad88dc01b3a1147c16179f9cbd9ca6333e3`,
  `d71b21bc7fa5730923bcda9df21bfbb76d0b0ea5`, `c5e7b7103917925ba5bad9612b9b5bd42481744`,
  and `b9415e2053517b43b0e2a31025498ee824d9cceb`.
- Clean integration branch: `fix/android-skia-egl-surface-lifecycle-pr`,
  HEAD `3a200e50cb9a2a49e7f95a68377a45cf938433f8`.
- Integration commits: `76468b6ac8ac2afd81785c8bc36a37e4970c9c7f`,
  `6c2eac2460dbd2db0ee23f9af7d39242436a6b27`,
  `af8d86ecbedadd57bcb96afd58bbf58b7a146991`, and
  `3a200e50cb9a2a49e7f95a68377a45cf938433f8`.
- [M1 current-source reproduction](https://github.com/TotalCross/totalcross/blob/fix/android-skia-egl-surface-lifecycle/docs/investigations/android-skia-egl-lifecycle/evidence/M1-api30-reproduction.md),
  [M2 lifecycle evidence](https://github.com/TotalCross/totalcross/blob/fix/android-skia-egl-surface-lifecycle/docs/investigations/android-skia-egl-lifecycle/evidence/M2-api30-lifecycle-diagnostics.md),
  [M3 controlled candidate](https://github.com/TotalCross/totalcross/blob/fix/android-skia-egl-surface-lifecycle/docs/investigations/android-skia-egl-lifecycle/evidence/M3-api30-causal-candidate.md),
  [M5 cross-API summary](https://github.com/TotalCross/totalcross/blob/fix/android-skia-egl-surface-lifecycle/docs/investigations/android-skia-egl-lifecycle/evidence/M5-summary.md),
  and [clean integration API 36 validation](https://github.com/TotalCross/totalcross/blob/fix/android-skia-egl-surface-lifecycle/docs/investigations/android-skia-egl-lifecycle/evidence/M6-boundary-b-api36-validation.md).
- Hosted compilation runs: [46210167576](https://github.com/TotalCross/totalcross/actions/runs/46210167576) (initial temporary override failure), [46221527311](https://github.com/TotalCross/totalcross/actions/runs/46221527311) (macOS and Windows compile/link results), and [46226270443](https://github.com/TotalCross/totalcross/actions/runs/46226270443) (source-packaging blocker).

## Remaining limitations

The desktop compatibility campaign is not complete. Linux x86_64 and Windows
I386 architecture verification remain pre-merge gates, and all canonical PR CI
jobs still need review. No physical-device validation is included. Default-off
rendering passed, but a default-off EGL replacement event was not recorded.
The missing Android UI resources `floatingFrg.png` and `outlined_edit.png` were
handled only with a disposable test overlay. The unrelated ADB Back timeout
remains a test-harness limitation. Neither issue was fixed here.
