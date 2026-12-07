<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# MDB Luna pilot: TotalCross integration

This document is the TotalCross-specific M0 companion to
didactic-doodle/plans/mdb-luna-integration.md. The MDB plan owns the canonical
cross-repository API contract and shared fixture. This file records the SDK
matrix, converter evidence, and TotalCross-side gates.

## Purpose / Big Picture

The pilot will run one Java fixture through the TotalCross desktop simulator
and through statically linked TCVM builds. The desktop simulator calls the same
C libraries through JNI. TCVM calls the generated native bridge with NMParams;
it does not use JNI or FFI at the TCVM boundary.

M0 is planning-only. It changes no SDK code, workflow, dependency pin, or release
artifact.

## Working Set and Resume Protocol

The canonical contract and profile matrix live in
didactic-doodle/plans/mdb-luna-integration.md. Read that plan first when
continuing cross-repository work. This companion is the first TotalCross-side
read when changing Gradle inputs, converter allowlists, bridge generation,
simulator startup, or SDK fixture packaging.

The canonical integration source remains TotalCross commit
bdd93f07fa1d59ede729d3d4db674215a045ea21, whose depot ref is
0fd3c98727c87a441bc9c8d2c8dd2b731ef0861a. This plan-only worktree is
codex/mdb-luna-m2, based on M0 commit
204ee9b23bfbd4b042aaf1cf700dea309dd6afe7. The pre-existing dirty TotalCross
checkout remains untouched. M2 does not change TotalCross source; MDB and depot
consumer evidence is recorded in their companion plans.

## Progress

- [x] 2026-12-07: M0 verified the SDK build/package lanes, Android minimum,
  Windows generator and CRT, iOS device settings, and Java 17 converter path.
- [x] 2026-12-07: M2 froze the exact integration source SHA, passed the local
  Android API 24 APK/consumer/emulator checks and separate iOS device/simulator
  consumer links, and qualified the local Linux and Win32 x86 consumer lanes.
  SDK source stays at bdd93f07fa1d59ede729d3d4db674215a045ea21; its depot ref
  stays 0fd3c98727c87a441bc9c8d2c8dd2b731ef0861a. Physical Android, iOS 13
  runtime, and canonical Visual Studio execution remain environment-dependent
  follow-ups; see the resolved matrix below.
- [ ] M5: add an explicit MDB portable-class projection input to Gradle,
  J2TC validation, and NativeBridgeGenerator. Register TCVM NMParams wrappers
  and compare the JVM and TCVM fixture.
- [ ] M6: run the real SDK app through the existing desktop simulator and
  PreviewFrameSink without changing the 7.x default.
- [ ] M7: run the same fixture through desktop TCVM and the native Android host,
  then complete all required static build/link lanes.

## Current Architecture and Scope

The current SDK compiles TotalCrossSDK with Java 17. Device Java declarations
drive generated native bridge wrappers. The M5 bridge must preserve one Java
descriptor source and one C helper for each semantic operation. JVM-only
bootstrap classes and native resources are excluded from the portable
projection.

The Android host remains arm64-v8a with minSdk 24. The selected SDK release
does not ship Windows x64 or Windows ARM64 TCVM binaries. Its Windows static
lane is Win32 x86 and uses the Visual Studio 2022 generator with the static
MSVC runtime.

At the exact integration revision, Android Gradle uses compileSdk/targetSdk
36, minSdk 24, and NDK 28.2.13676358. iOS targets deployment 13.0 on xcode-27.
The SDK workflow's iOS job archives the device destination; its Pods arm64
simulator setting is not an iOS simulator app build. MDB therefore owns a
separate simulator consumer and must report its build/link/runtime result
independently. The local toolchain is Xcode 27.2 with SDK 27.2 and Android SDK
36/NDK 28.2.13676358; local availability does not alter the canonical runner
labels ubuntu-24.04 and xcode-27.

## Verified SDK Matrix and Evidence

Sources are the files at the pinned TotalCross revision listed above.

| Lane | Current canonical evidence | Pilot acceptance |
|---|---|---|
| Linux x86_64 | build.yml uses ubuntu-22.04 and totalcross/linux-amd64:v1.0.7; package.yml assembles linux-amd64 | Build and link the static MDB package; run the Java 17 JVM fixture with matching x86_64 JNI |
| Linux armv7l | full build matrix uses linux/arm/v7 with QEMU; package.yml consumes linux-arm32v7. The separate linux-arm32v7-cross job is explicitly disabled | Build and link armv7l static MDB into TCVM; the active QEMU lane remains the SDK reference |
| Linux aarch64 | full build matrix uses ubuntu-22.04-arm and linux/arm64; package.yml consumes linux-arm64 | Build and link the aarch64 static MDB package |
| Windows Win32 x86 | windows-2022; Visual Studio 17 2022; -A Win32; workflow checks MultiThreaded and MultiThreadedDebug in tcvm.vcxproj | Link and run 32-bit TCVM; separately run the Java 17 x86 JVM with the matching JNI DLL |
| macOS arm64 | xcode-27; CMake Ninja; CMAKE_OSX_ARCHITECTURES=arm64; package.yml consumes macos-arm64 | Build/link the static package and run the Java 17 arm64 JVM fixture |
| Android arm64-v8a | build.gradle sets NDK 28.2.13676358, compileSdk 36, targetSdk 36, minSdk 24 and ABI filter arm64-v8a | Build/link with API 24 as the app minimum, then run on physical Android for M7 |
| iOS arm64 device | xcode-27; CMake iOS/iphoneos arm64; checked-in app target has iOS deployment target 13.0; package.yml produces the iOS app/archive | Build/link the device package and verify a physical device in M7 |
| iOS arm64 simulator | the SDK workflow changes the Pods simulator ARCHS setting to arm64 but only archives generic iOS device; no simulator app job is present in build.yml/package.yml | Build a separate iphonesimulator arm64 static consumer and record simulator execution independently |

The full package workflow also tests the assembled SDK on Windows x64, macOS arm64,
and Linux x86_64 with JDK 17. The Windows x64 job deploys a Win32 application;
it does not load a Windows x64 TCVM or JNI library. Treat it as an additional
JVM/package host smoke only. It cannot satisfy the required Windows Win32 x86
lane. WinCE is excluded.

The current Linux SDK workflow uses v1.0.7 container images. The depot native
build policy at its pinned ref uses v2.0.4. M2 qualified the MDB static package
against the exact v1.0.7 glibc 2.27 profiles and ARMv7 hard-float ABI; this is
the compatibility evidence for the selected SDK targets, without changing the
upstream workflows or depot base pin.

M2 mobile acceptance is closed: the API 24 Android APK and clean static
consumer link passed, as did separate iOS arm64 device and simulator builds and
clean consumer links. The Android manifest's effective minSdk and iOS
platform/minimum-version metadata were checked in the linked outputs.
The local host has Android Emulator 36.3.10 and an Android 7/API 24 arm64 AVD,
but no physical Android device. It also has an iOS 27.2 simulator, but no iOS
13 runtime. An iOS 27.2 simulator smoke proves modern-runtime execution only;
it does not prove iOS 13 runtime behavior. Device runtime on Android and iOS
remains separate from compile/link evidence.

MDB recorded these local results on 2026-12-07: the APK manifest reports API
24, target SDK 36, and arm64-v8a; the clean Android API 24 static consumer
links; rebuilt Skia device archive and consumer report iOS minimum 13.0; the
simulator archive and consumer report iOS Simulator minimum 14.0. The available
iPhone 18 Pro / iOS 27.2 simulator also launched the CPU/Skia demo and rendered
its scene and native controls. See the canonical MDB plan for archive hashes,
logs, and screenshot. The modern simulator result does not prove iOS 13 runtime
behavior. Android runtime passed on the API 24 emulator. Linux and Win32 x86
evidence is summarized in the resolved matrix below; the canonical Windows
Visual Studio runner remains unavailable locally.

### M2 resolved local build matrix

| Lane | Resolved toolchain and result | Limits |
|---|---|---|
| macOS arm64 SDL2 desktop | Xcode 27.2, CMake 4.3.0, Ninja 1.11.1; `scripts/test-sdl2-cpu-skia.sh` passed CTest 12/12, linked a clean installed-package consumer, and rendered three frames | Local macOS host; canonical xcode-27 CI was not dispatched |
| Android arm64-v8a | SDK/target 36, minSdk 24, NDK 28.2.13676358; APK, clean consumer, and Android 7/API 24 `MDB_M2_API24_ARM64` emulator smoke passed | No physical Android device |
| iOS arm64 device | Xcode 27.2; rebuilt pinned Skia r8 objects and clean consumer report device minimum 13.0 | No iOS 13 runtime/device smoke |
| iOS arm64 simulator | Xcode 27.2; rebuilt pinned Skia r8 objects and clean consumer report simulator minimum 14.0; iOS 27.2 runtime smoke passed | Modern runtime does not establish iOS 13 behavior |
| Linux x86_64 | `totalcross/linux-amd64:v1.0.7`, GCC 7.5.0, GLIBC 2.27; clean consumer built, linked, and ran under QEMU x86_64 | Consumer is a static MDB integration fixture, not a full upstream VM release run |
| Linux aarch64 | `totalcross/linux-arm64:v1.0.7`, GCC 7.5.0, GLIBC 2.27; clean consumer built, linked, and ran | Consumer is a static MDB integration fixture, not a full upstream VM release run |
| Linux armv7l | Exact v1.0.7 armhf sysroot (GLIBC 2.27), GCC 11.4 hard-float cross tools, GCC 7.5 C++17 renderer compile, QEMU Cortex-A7; clean consumer and headless Skia/resource smokes passed | Merged ELF CPU attribute is v8 because zlib-ng carries two runtime-dispatched ARMv8 objects; tested Cortex-A7 paths pass |
| Windows Win32 x86 | clang-cl/LLD 23.1.7, xwin 0.10.0, Windows SDK 10.0.26100, static `/MT` Release; PE32/I386 clean consumer link passed | No Windows execution or canonical Visual Studio 17 2022 runner; Debug `/MTd` is not qualified |

Full logs, binary hashes, and archive hashes are recorded in the canonical MDB
plan `plans/mdb-luna-integration.md` in the companion worktree.

## Java 17 and Converter Evidence

The SDK workflow sets up JDK 17. TotalCrossSDK/build.gradle sets Java source and
target compatibility to 17. Azul Zulu currently offers a Windows x86 32-bit
JDK 17, so an x86 JVM is available for the required JNI execution profile.
The local workstation only has macOS arm64 Zulu JDK 17.0.12 installed; it did
not execute the Windows profile. M3 must use an actual Windows x86 JVM and
check sun.arch.data.model is 32 before marking that profile validated.
Availability was checked at
https://www.azul.com/downloads/?os=windows&package=jdk&version=java-17-lts
on 2026-12-07; the page listed Zulu 17.0.21+9 for Windows x86 32-bit JDK.

Converter compatibility was tested independently on the clean bdd93f07f
worktree using the installed Zulu JDK 17.0.12:

    cd TotalCrossSDK
    ./gradlew-agent test --tests tc.tools.converter.modernjava.Java17ClassFileTest

Result: passed in 17 seconds. Java17ClassFileTest compiles an ordinary Java 17
fixture and feeds the class to J2TC. The full wrapper log is
TotalCrossSDK/agent-logs/20261207-132523-test-full.log in the local M0 worktree.
This validates class-file parsing and J2TC construction for the tested subset;
it does not validate the future MDB API or a complete TCZ conversion.

## Fixture and Native Bridge

The shared fixture is fixed by the canonical MDB plan. Its asset source bytes
at this SDK revision are:

- Roboto Regular.ttf: TotalCrossSDK/src/main/resources/Roboto Regular.ttf,
  SHA-256 79e851404657dac2106b3d22ad256d47824a9a5765458edb72c9102a45816d95.
- alpha-gradient.png: TotalCrossSDK/src/smokeTest/resources/image-compact/alpha-gradient.png,
  8 by 6 RGBA, SHA-256 22aba9434bd6a2c101c69efa34da456599db9764b95e88777855d44b7dbd7afd.

M5 will bundle those exact bytes in the SDK fixture and record the manifest
digests. Carry the existing font license notice when copying the font.

TCVM integration must consume the compiled portable projection from the same
Java compilation used by the desktop JAR. Native method descriptors remain in
the MDB internal Native class. The SDK-side work extends converter validation
and NativeBridgeGenerator, then registers generated wrappers in the TCVM core.
NMParams validates Java long handles and array slices; a native generational
handle table owns sessions and images. JNI is used only by the desktop JVM and
Android ART host. A Java long is never a native pointer.

## Entry and Exit Criteria

- SDK build entry: start from bdd93f07f and its pinned depot ref; run the
  existing build/package wrappers without modifying their default profile.
  Exit: all required static targets build and link the MDB consumer with the
  recorded compiler, CRT, ABI, API, and dependency identities.
- Converter entry: JDK 17 and the existing Java17ClassFileTest. Exit: portable
  MDB classes compile at the Java 17 baseline, pass deployed API validation,
  convert through J2TC, and preserve the class digests in the generated TCZ.
- Windows x86 JNI entry: use a supported Azul Zulu 17 x86 JDK on Windows and
  an I386 MDB DLL. Exit: the 32-bit JVM loads that DLL and completes the fixture;
  x64 Java is a separate optional profile.
- Simulator entry: use the current simulator launcher and thread model.
  Exit: open/draw/input/resize/close/reopen and PreviewFrameSink pass without
  changing the default 7.x backend.
- TCVM entry: consume the same portable classes and native helper sources.
  Exit: the fixture trace and status values match JVM, generated native
  registration passes collision validation, and the standard TCVM without MDB
  remains buildable.

## Surprises & Discoveries

- The disabled linux-arm32v7-cross job is not the only armv7 path: the full
  release matrix has an active QEMU/container build and package artifact.
- iOS simulator architecture is set for Pods, but the SDK release workflow only
  builds an iOS device archive.
- Windows x64 package smoke is a 64-bit host running the SDK deployer; it is not
  a Windows x64 VM/JNI artifact.
- The SDK's Windows JNI profile can use a supported Java 17 x86 distribution,
  but that runtime is not installed on the local macOS arm64 workstation.

## Decision Log

- Decision: use Java 17 for the initial JVM and portable-class compilation.
  Rationale: it matches the SDK Gradle and CI baseline; the focused J2TC test
  passed with javac 17. Keep source features and API references within the
  converter and deployed SDK compatibility model.
- Decision: keep Android minSdk 24 at the SDK/VM consumer boundary.
  Rationale: both app and TCVM Gradle modules set 24. The depot's general NDK
  API setting is a build-input default, not the app's Android minimum.
- Decision: keep Windows x64 outside the required TCVM device matrix.
  Rationale: the current SDK builds Win32 x86 and does not ship a Windows x64
  native VM lane.
- Decision: keep the selected TotalCross revision at
  bdd93f07fa1d59ede729d3d4db674215a045ea21 during M2 and add the simulator
  consumer in MDB rather than changing the SDK's release workflow.
  Rationale: the SDK source revision is the approved integration contract and
  its existing workflow does not build a simulator archive; a separate MDB
  consumer gives direct link evidence without changing SDK release behavior.
- Decision: retain the SDK's depot base ref at
  0fd3c98727c87a441bc9c8d2c8dd2b731ef0861a while MDB uses tested policy
  descendant 9281e6b1c252959b708707296b8ce3babf8a3f5c for its dependency
  bootstrap. The SDK source/release contract stays frozen; the descendant
  carries MDB's API 24 and iOS deployment-target build policies without changing
  TotalCross source or release workflows.

## Validation and Acceptance

M0 ran the focused Java 17 converter test above. Workflow and Gradle source
inspection confirmed the listed profiles. No native cross-build, package, JNI
run, TCZ conversion, Android runtime, or iOS device/simulator build was run in
M0 because this milestone is planning-only.

At the exact pinned revision, source inspection confirmed Android SDK/target
36, minSdk 24, NDK 28.2.13676358, and iOS deployment 13.0 on xcode-27. The
local API 24 emulator smoke and iOS 27.2 simulator smoke are now recorded above;
neither implies physical-device coverage or iOS 13 runtime coverage.

## Risks and Open Questions

- M2's local Linux consumer evidence qualifies v1.0.7 glibc 2.27 and ARMv7
  hard-float compatibility for MDB. It does not replace an upstream full VM
  release run in every canonical CI lane.
- M4 must stage the qualified Skia outputs with provenance and checksums. The
  published r8 iOS archives remain above the required deployment floors; the
  locally rebuilt archives are recorded in the MDB plan.
- M6 needs an actual Windows 2022 x86 JVM runner for the required JNI smoke.
- The repository SDK contains the selected Roboto font bytes; the fixture must
  preserve its license notice when packaging the test resource.

## Idempotence and Recovery

Work only in a clean feature worktree based on bdd93f07f. Do not alter the
pre-existing dirty TotalCross checkout, default branches, release metadata,
tags, or SDK artifacts. Re-running the Java17ClassFileTest is safe; its agent
wrapper writes local logs under TotalCrossSDK/agent-logs.

## Outcomes & Retrospective

M0 froze the SDK-side release matrix and verified Java 17 converter handling.
M2 qualified the local MDB consumer matrix against the pinned SDK contract,
including API 24 runtime and Linux v1.0.7 compatibility. No SDK source,
workflow, runtime, or release behavior changed.

M2 planning retains the canonical TotalCross source and package workflows
unchanged. It assigns Android API 24 dependency policy to the depot worktree
and the missing iOS simulator consumer to MDB. No TotalCross source or workflow
has been modified in this milestone.
