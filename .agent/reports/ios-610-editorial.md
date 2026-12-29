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
entry starts the VM on the main thread. The program thread takes over GLES,
delivers Java callbacks and resizes the drawable from the layout event.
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

The script installs a uniquely identified copy with deployed TCZs, opens
Settings and returns three times, then uninstalls the probe. Each of iPhone
27.3, iPad 27.3 and iPhone 26.5 produced one Java startup, three ordered
minimize/restore pairs and a stable PID. The iPhone 17.0 simulator also
passed the Java probe and showed a visible first frame. A separate local
XCUITest run on 27.3 and 26.5 with
the labs GraphicsSmokeProbe showed visible colors, a button-driven palette
change, retained state, rotation and cold relaunch. The probe uses fixed
positions and can clip controls in landscape. Calling disconnect and
reconnect directly in an instrumented simulator copy preserved the window,
controller and visible frame. System-initiated reclamation remains untested.

The arm64 Release archive, local template and two IPAs produced by the
official 7.3.0 deployer passed scripts/validate-ios-scenes.py --minimum-sdk 27
with SDK 27.3 and minimum 13.0. The official 7.3.0 template failed the
manifest and class checks. Simulator tests used simulator executables.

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
