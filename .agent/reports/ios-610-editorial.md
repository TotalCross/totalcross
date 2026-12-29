<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Issue 610 iOS release handoff

## Editorial Summary

The SDK 27 scene adoption check stopped TotalCross before the first frame.
A verified copy of the official 7.3.0 ZIP had no application scene manifest.
The plist identified Xcode 27.1 and the arm64 Mach-O reported iOS SDK 27.1
and minimum 13.0. The pre-fix source rebuilt with Xcode 27.3 reproduced
the exact UIKit failure on iOS Simulator 27.3. See Apple's
[transition guide](https://developer.apple.com/documentation/uikit/transitioning-to-the-uikit-scene-based-life-cycle)
and [WWDC26 session 278](https://developer.apple.com/videos/play/wwdc2026/278/).

## What Changed

AppDelegate handles process launch and notifications. SceneDelegate binds
one retained window to the supplied application scene. The first foreground
entry starts the VM on the main thread. The program thread binds GLES
when the scene is active and delivers Java callbacks after UI startup.
A detached window keeps its controller and loses its scene association.
The next foreground entry refreshes the backing even at unchanged size.
Application packages need rebuilding and signing with the corrected template.

## Validation and Measurable Results

Use the device sequence in .github/workflows/build.yml, with signing disabled
for local archives. For CoreSimulator, use a separate checkout with the same
CMake iOS options, substituting iphonesimulator for iphoneos. Run pod install
and the generated-project Ruby patch. From TotalCrossVM/xcode run

    xcodebuild -workspace TotalCross.xcworkspace -scheme TotalCross \
      BUILD_DIR="$PWD" -configuration Release -sdk iphonesimulator \
      -destination 'generic/platform=iOS Simulator' ARCHS=arm64 \
      __DIAGNOSE_INVALID_DEPLOYMENT_TARGET_AS_ERROR=NO CODE_SIGNING_ALLOWED=NO build

From the repository root use JDK 17 and a dedicated booted simulator.

    python3 scripts/test-ios-scene-lifecycle.py \
      TotalCrossVM/xcode/Release-iphonesimulator/TotalCross.app "$TOTALCROSS3_HOME" "$UDID"

The probe installs a unique bundle and samples the expected screen color
after startup and every restore. The first minimize deliberately spans a
return from Settings. Pass --evidence with a fresh directory to keep the
callback trace, native stderr and screenshots. The instrumented simulator
variant adds this xcodebuild argument and runs the same script with --faults.

    'OTHER_CFLAGS=$(inherited) -DTC_IOS_SCENE_TESTS=1'

Run the deterministic deadline and invalidation test from the repository root.

    cc -std=c11 -Wall -Wextra -Werror -fsanitize=undefined \
      TotalCrossVM/src/tests/ios_drawable_test.c -o /tmp/ios_drawable_test
    /tmp/ios_drawable_test

## Independent review follow-up

The reviewer's isolated probe at 61743dc9e reproduced a consumed layout
with zero attempts, two failures with no further attempt, and admission
after UIKit backgrounding. Its counters model presentation. On an actual
27.3 iPhone simulator the old binary delivered both callbacks but still
showed green instead of blue after 12 seconds. The updated binary changed
color without input. The original probe extracts a pinned commit by line
number and cannot validate the replacement implementation.

UIKit publishes dimensions and scale in one replaceable slot for the
process-owned layer. Resignation invalidates the slot, including its retry
deadline. Activation requests layout even for an unchanged size. The
event thread checks actual storage dimensions against the requested ones
and commits only after context, buffers, viewport and Skia succeed.
Failures retry after 16, 32, 64, 128, 256 and 512 ms, then once per second
while active. Successful presentation resets the delay. A replacement
request starts with a fresh deadline.

Following Apple's [background guidance](https://developer.apple.com/library/archive/documentation/3DDrawing/Conceptual/OpenGLES_ProgrammingGuide/ImplementingaMultitasking-awareOpenGLESApplication/ImplementingaMultitasking-awareOpenGLESApplication.html)
and [context synchronization guidance](https://developer.apple.com/library/archive/documentation/3DDrawing/Conceptual/OpenGLES_ProgrammingGuide/ConcurrencyandOpenGLES/ConcurrencyandOpenGLES.html),
the main thread excludes new operations and drains submitted work with
glFinish on the same EAGL context, then restores its previous binding.
The GPU mutex serializes the drain with bind, screen drawing, readback,
projection, flush and present. Inside the critical section the VM never
waits for UIKit, enters Java or acquires a VM lock. The main thread can
wait for one native operation and the driver. Device latency and a refusal
by EAGL to bind for the drain remain hardware risks. Callback delivery
runs outside both graphics and queue locks. The initial MainWindow timer
waits for the first usable surface. Earlier callbacks remain ordered until
initUI returns, including during nested event pumps.

- On iPhone 27.3, iPad 27.3, iPhone 26.5 and iPhone 17.0 the Java probe
  showed one startup, ten ordered pairs, an unchanged PID and eleven
  expected frames each. A separate local XCUITest with GraphicsSmokeProbe
  exercised taps before and after fast Home cycles, rotation on resume,
  the software keyboard and cold relaunch. Fixed positions clip controls
  in landscape. These runs used deployed TCZs with simulator executables.
- The instrumented 27.3 iPhone simulator rejected ten background draws
  and recovered from 28 injected failures, including eleven consecutive
  storage failures and two failed presents. Other simulated failures
  covered context binding, buffers, dimensions, framebuffer and Skia.
  The test checks minimum retry intervals and real screenshots.
- A disposable simulator harness directly disconnected the delegate during
  startup recovery, waited 700 ms and reconnected it. The same window,
  controller and PID survived. The queued pair followed initUI and a
  temporary interruption added no callbacks. OS reclamation remains untested.
- The C test passed under UBSan and the native macOS skia_surface_test
  passed. The unsigned Release archive, laboratory template and deployed
  graphics IPA passed validate-ios-scenes.py with minimum 13.0 and SDK 27.3.

## Third round after review of 1ec6a49d1

The native Skia test found a red interior (FFFF0000) on blue before the
first screen. Rounded rectangles and ellipses also filled their interiors.
The paint style, antialiasing and 16-unit font default now belong to the
existing static objects. No context, screen, clear or flush moved earlier.
The macOS software test now reads FF0000FF inside and FF80007F on the edge
before screen creation, after creation and after replacement. It also
checks solid drawing after dash and gradient operations.

Only iOS restore switches to mainContext. The program thread drains the
scene queue outside the lock. Its nested executeMethod uses the same Java
thread and preserves the caller's stack. A blocking Window.popup can now
run pumpEvents on that context. The delivery guard still defers further
lifecycle callbacks until the outer call returns. Minimize, other platforms
and the rejection of non-main event pumps are unchanged.

Run the existing simulator test with --dialogs and a fresh evidence folder.
It needs Xcode, Ruby with xcodeproj and a dedicated booted simulator.

    python3 scripts/test-ios-scene-lifecycle.py APP SDK UDID --dialogs --evidence DIR

On the old iPhone 27.3 build the constructor image was red. The initUI
dialog worked, but restore reported the wrong thread and stopped after
opening the popup. A touch produced no return or visible dialog. With the
fix, the four simulators above passed the constructor, initUI and restore
checks. The blocking popup survived another Home cycle and rotation. A
nested timer ran, a tap closed the popup, the Java caller caught a test
exception and returned before the queued pair. A yellow frame, the cached
blue image and a magenta interaction frame confirmed progress. The
nonblocking and plain controls also passed in the original process.
Screenshots are in dialogs.xcresult and the exact trace is in scene.log.

The four normal ten-cycle runs and graphics interaction runs passed again.
The 27.3 iPhone also passed the 28 injected failures and simulated scene
disconnect. An isolated harness using a simulated graphics driver exercised
100 contended suspensions and recovery after 10,000 failed attempts. The
unsigned arm64 archive again passed the scene check for SDK 27.3 and
minimum 13.0.

## Integration note

A read-only merge check passed against master and the maintenance branch.
The local 7.3.1 integration candidates at 9d2c72651b7c and 738d9e717ef9
both overlap in skia_surface.cpp. When composing skia_setPixel, retain the
SkiaCanvasAccess lifetime across the draw and the candidate's local SkPaint
with kSrc. An isolated macOS composition with 9d2c72651b7c passed
the raster suite, including a pixel-aligned red border. With one guard
through restore, alpha replacement yielded 80FF0000, transparent replacement
00000000 and the next ordinary blend FF80007F. Repeat the alpha, readback
and simulator checks on the actual integrated candidate.

## Limitations, Remaining Work, and Open Questions

The SDK dummy signing material is unsuitable for distribution. Local
codesign verification failed for dummy deployments with either template.
Ad hoc re-signing of a separate probe copy passed strict verification and
retained the manifest. Verify a provisioned export on physical iPhone and
iPad before shipping, including keyboard, camera/scanner, speech, push, lock
and real scene reclamation. No paid farm was used.

The iOS 17.4 simulator failed after Java paint in cvmsServerElementBuild
with both base and patched code. Investigate separately on older hardware.
The existing test-native-dependencies-workflow.py expects seven dependency
artifact references and finds eight on both revisions. Neither finding
establishes a regression in this change.
