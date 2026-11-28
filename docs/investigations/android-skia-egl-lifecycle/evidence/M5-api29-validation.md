<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Milestone 5 — API 29 validation

This slice completed on 2026-11-28 using the existing default-off ARM64
Release runtime, SDK jar, exact customer APK, marker APK, graphics probe,
and disposable TCUI resource overlay. No SDK or native runtime was rebuilt.
M1–M4 and API 30/35/36 tests were not repeated. No production source changed,
and no diagnostic or failure-injection property was enabled.

## Emulator and artifact provenance

Tests ran on the local, read-only AVD Codex_TC730_API29_ARM64
(emulator-5564), Android 10 / API 29, arm64-v8a, fingerprint
google/sdk_gphone64_arm64/emulator64_arm64:10/QSR1.211112.011/13135432:userdebug/dev-keys.
The host-GPU launch used -gpu host -accel on; SurfaceFlinger reported the
Apple M1 Pro Android Emulator OpenGL ES Translator, GLES 3.0. The physical
display is 1080×1920 at 420 dpi.

| Artifact | SHA-256 |
| --- | --- |
| Default-off ARM64 Release libtcvm.so | c86831b58e4beb0415468d354473cd0f7fc98c09ceb3549abd6d9b89b4316610 |
| Compatible SDK jar | 79c0f047497e1da65f5b49466f58eb9a04dc876b1bfd571e07cdc5438659a7d7 |
| Exact customer APK | 842af2c7d984074d09806139252629b626c888e4ccefe570d01f7b704d958af5 |
| Marker-only APK | 9252d1738d7e036884f6216138f029f266f9fc4b0495b221e5c568fd01609779 |
| Default-off graphics probe APK | abb88ebc7790789d0d38cf63ac07834ba947ca660fd9d8b912c9e2b1979c1232 |
| Disposable TCUI.tcz overlay | e08519d84906a80e93e1b9e549c992c47fb20ae7ca8e74f78d4f66a18c0dc7fb |

Each tested APK contains the recorded default-off ARM64 runtime. All six
debug.tcvm.* properties were zero and log.tag.TC_EGL_LIFECYCLE was SUPPRESS.
Full logcats remain outside Git under /tmp/codex-android-skia-egl-m5-api29;
their hashes are in M5-api29-scenario-results.json.

## Legacy storage permission cases

API 29 used the legacy Storage runtime-permission screen. The APK manifests
list WRITE_EXTERNAL_STORAGE and MANAGE_EXTERNAL_STORAGE; neither explicitly
lists READ_EXTERNAL_STORAGE. Package Manager exposed a READ runtime permission
for these installed packages, and individual pm grant/revoke checks produced
READ-only and WRITE-only states. Android's Storage Settings page changes READ
and WRITE together. The API 29 MANAGE_EXTERNAL_STORAGE flow was not used.

| App / case | Permission result | Filesystem and process result | Status |
| --- | --- | --- | --- |
| Exact customer, initial denial | Runtime prompt shown; READ=false, WRITE=false | Same PID remained foreground; exact APK emits no filesystem markers | PASS |
| Exact customer, denied Settings return | Settings opened and returned to PID 3784; both remained denied | App responsive; no native crash | PASS |
| Exact customer, granted Settings return | Settings Storage permission allowed; same PID 3784 returned; both granted | App responsive; no native crash | PASS |
| Exact customer, pregranted startup | READ and WRITE granted before launch; no prompt | PID 5199 foreground and responsive; no native crash | PASS |
| Marker, grant in place | Runtime prompt allowed in PID 4680; both permissions granted | Created and deleted /sdcard/asd; path absent afterward | PASS |
| Marker, denied return | Prompt denied; App info opened and returned to PID 4945; both denied | Error 13 Permission denied; no create/delete; path absent | PASS |
| Marker, pregranted WRITE only | WRITE granted and READ denied before launch; no prompt | PID 5335 created and deleted /sdcard/asd; path absent afterward | PASS |
| Independent READ/WRITE state checks | READ=true/WRITE=false, then READ=false/WRITE=true, then both true | Package Manager dumpsys confirmed each state | PASS |
| MANAGE_EXTERNAL_STORAGE flow | Not applicable to API 29 compatibility case | Not opened or exercised | NOT_RUN |

The exact APK does not provide filesystem markers; the companion marker APK
asserts create/delete and expected denial directly. The successful grant
cases match actual Package Manager permission state. The API 29 Settings UI
groups storage access, so the independent states were checked with package
permission commands and recorded separately.

## Default-off graphics rendering

The probe reported READY shared=2 retained=1. PID 5495 stayed foreground
through portrait → landscape → portrait, Home → foreground, and the button
interaction that logged NEW_IMAGE_CREATED. It remained responsive and accepted
the image-creation tap.

PNG captures were decoded as RGB24 and checked with exact RGB equality and
zero tolerance. Portrait captures are 1080×1920; landscape is 1920×1080.

| Capture | Red | Yellow | Blue | Green | Magenta | Cyan |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Portrait before rotation | 95256 | 31752 | 47628 | 47628 | 15876 | 0 |
| Landscape | 95256 | 31752 | 47628 | 47628 | 15876 | 0 |
| Portrait after rotation | 95256 | 31752 | 47628 | 47628 | 15876 | 0 |
| Portrait after Home/foreground | 95256 | 31752 | 47628 | 47628 | 15876 | 0 |
| Portrait after new image | 95256 | 31752 | 47628 | 47628 | 15876 | 47628 |

Representative initial and post-transition samples were exact red, yellow,
blue, white, green, and magenta values. The new cyan image bounds were
x=399..650, y=609..860, with cyan RGB (0,255,255) at (520,800) and black
RGB (0,0,0) at (520,740). The retained/shared image bounds and exact counts
were unchanged. The portrait screenshots differ in status-bar clock pixels;
assertions target the rendered image colors and representative image pixels,
not whole-screen byte equality. No unexplained rendering discrepancy remains.

![API 29 probe before transitions](M5-api29-graphics-portrait-before.png)

![API 29 probe after portrait-landscape-portrait](M5-api29-graphics-portrait-after-rotation.png)

![API 29 probe after creating the new image](M5-api29-graphics-new-image.png)

The captures, hashes, exact counts, bounds, and samples are in
M5-api29-pixel-assertions.json and the corresponding M5-api29-graphics-*.png
files. The permission prompt and denied Storage Settings screen are retained
as M5-api29-storage-prompt.png and M5-api29-storage-permission-denied.png.

## EGL boundary and crash scan

The probe used the default-off production runtime and lifecycle logging was
suppressed. The graphics log contains startup context creation but no
TotalCross EGL destroy/create pair associated with the orientation round-trip.
Therefore rendering after the natural transitions is PASS while EGL
replacement itself is NOT_RUN; callbacks and visible pixels are not treated as
replacement proof. No diagnostic replacement control was repeated.

All captured exact-customer, marker, and probe logs were scanned for Fatal
signal, SIGSEGV, SIGABRT, FATAL EXCEPTION, and Abort message. No matches were
found. No app or graphics failure occurred on this API 29 compatibility slice.
The existing TCUI resource gap and full-harness ADB Back timeout remain
independent prior findings and were not investigated here.
