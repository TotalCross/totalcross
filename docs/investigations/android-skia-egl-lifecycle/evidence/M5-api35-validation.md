<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Milestone 5 — API 35 validation

The authorized API 35 slice reused the default-off ARM64 Release runtime and
compatible customer, marker, and graphics-probe APKs. No SDK or native runtime
rebuild was needed. M1–M4 and API 36 validation were not repeated. No
exceptional-path injections or non-Android builds were run.

## Emulator and artifact provenance

Tests ran locally on AVD `Codex_TC730_API35_ARM64` (`emulator-5562`),
Android API 35, `arm64-v8a`, fingerprint
`google/sdk_gphone64_arm64/emu64a:15/AE3A.240806.043/12960925:userdebug/dev-keys`.
The emulator was started with `-gpu host -accel on`; SurfaceFlinger reported
`Google (Apple), Android Emulator OpenGL ES Translator (Apple M1 Pro)`, GLES
3.0. The AVD's stored `hw.gpu.enabled` setting is `no`; the launch override
and active GLES renderer establish hardware acceleration for this run.

| Artifact | SHA-256 |
| --- | --- |
| Default-off ARM64 Release `libtcvm.so` | `c86831b58e4beb0415468d354473cd0f7fc98c09ceb3549abd6d9b89b4316610` |
| Compatible SDK jar, reused from M1 provenance | `79c0f047497e1da65f5b49466f58eb9a04dc876b1bfd571e07cdc5438659a7d7` |
| Exact customer APK | `842af2c7d984074d09806139252629b626c888e4ccefe570d01f7b704d958af5` |
| Marker-only customer APK | `9252d1738d7e036884f6216138f029f266f9fc4b0495b221e5c568fd01609779` |
| Default-off graphics probe APK | `abb88ebc7790789d0d38cf63ac07834ba947ca660fd9d8b912c9e2b1979c1232` |
| Disposable `TCUI.tcz` overlay | `e08519d84906a80e93e1b9e549c992c47fb20ae7ca8e74f78d4f66a18c0dc7fb` |

Each tested APK embeds the recorded default-off runtime hash. All six
`debug.tcvm.*` properties remained `0`, and
`log.tag.TC_EGL_LIFECYCLE` was `SUPPRESS`. The AVD contained an older package
signed with a different key; that test package was uninstalled before
installing the verified APKs.

## Customer and marker permission cases

| Case | Permission state and result | Process / filesystem | Status |
| --- | --- | --- | --- |
| Exact customer, grant in place | `ignore` before; `allow` after | Settings returned to PID 3646; app regained focus | PASS |
| Exact customer, denied return | `ignore` before and after | Settings returned to PID 3763; app regained focus | PASS |
| Marker, grant in place | `ignore` before; `allow` after | PID 3936 created and deleted `/sdcard/asd`; path absent afterward | PASS |
| Marker, denied return | `ignore` before and after; error 13 `Permission denied` | PID 4101 created/deleted nothing; path absent | PASS |
| Marker, pregranted | `allow` before launch; no Settings screen | PID 4190 created and deleted `/sdcard/asd`; path absent afterward | PASS |

Each Settings transition returned to the same application process. The marker
denial assertion accepts both `Permission denied` and
`Operation not permitted`; the raw API 35 log recorded the former. The exact
customer APK does not emit filesystem markers, so its rows assert permission
state, successful return, process responsiveness, and absence of a native
crash. The marker APK supplies direct filesystem assertions.

## Graphics probe

The application reported `READY shared=2 retained=1`. PID `4353` remained the
same and regained focus after portrait → landscape → portrait rotation, Home
→ foreground, and Settings return. Settings left the probe's all-files app-op
at its default state. The final button interaction reported
`TC_SKIA_PROBE NEW_IMAGE_CREATED`.

PNG images were decoded to RGB24 and checked with exact color counts and
representative interior samples, with zero tolerance. Portrait captures are
1080×1920 and landscape is 1920×1080.

| Capture | Red | Yellow | Blue | Green | Magenta | Cyan |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Portrait before transitions | 95256 | 31752 | 47628 | 47628 | 15876 | 0 |
| Landscape | 95256 | 31752 | 47628 | 47628 | 15876 | 0 |
| Portrait after rotation | 95256 | 31752 | 47628 | 47628 | 15876 | 0 |
| Portrait after Home/foreground | 95256 | 31752 | 47628 | 47628 | 15876 | 0 |
| Portrait after Settings return | 95256 | 31752 | 47628 | 47628 | 15876 | 0 |
| Portrait after new image | 95256 | 31752 | 47628 | 47628 | 15876 | 47628 |

The original color bounds and sample pixels remained exact across all
transitions. The cyan image appeared at `x=399..650, y=609..860`, with a
representative black interior pixel equal to RGB `(0,0,0)`. Screenshots,
hashes, samples, and bounds are in `M5-api35-pixel-assertions.json` and the six
committed PNG captures.

![API 35 probe before rotation](M5-api35-portrait-before.png)

![API 35 probe after rotation](M5-api35-portrait-after-rotation.png)

![API 35 probe after creating a new image](M5-api35-portrait-new-image.png)

## Crash and EGL evidence

The exact customer, marker, and graphics logcats were searched for `Fatal
signal`, `SIGSEGV`, `SIGABRT`, `FATAL EXCEPTION`, and `Abort message`; no
matches were found. The app returned to the foreground and remained responsive
through each exercised transition.

The default-off API 35 run does not expose EGL destroy/create events, so EGL
replacement for this API is **NOT_RUN**. Surface callbacks or rendered pixels
are not counted as proof of EGL replacement. The diagnostic replacement
control was not repeated: the accepted API 30 ordered replacement evidence and
the API 36 natural Settings-return replacement evidence are retained in their
existing reports. API 29 remains unstarted pending explicit authorization.

Machine-readable permission outcomes and raw log hashes are in
`M5-api35-scenario-results.json`. Full logcats remain outside Git under
`/tmp/codex-android-skia-egl-m5-api35/`; compact marker lines are preserved in
`M5-api35-permission-excerpts.log`.
