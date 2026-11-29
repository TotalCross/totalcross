<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Draft issue — missing Android TCUI image resources

## Problem

The Android-specific UI resource directory does not contain these images:

- `floatingFrg.png`
- `outlined_edit.png`

The files exist with the same names in the Material resource directory, but
they are absent from `TotalCrossSDK/src/main/resources/totalcross/res/android/`.
During Android application startup, UI-style initialization requests the
Android resource path under the deployed package:
`totalcross/res/android/{floatingFrg.png,outlined_edit.png}`.

## Reproduction and observed behavior

Build and launch the customer application on the API 30 ARM64 emulator using
the unmodified TCUI archive. Before reaching the storage permission flow,
`Resources.uiStyleChanged` (called from `MainWindow.setUIStyle`) throws
`totalcross.io.FileNotFoundException` for
`/data/user/0/totalcross.appzmtw/totalcross/res/android/floatingFrg.png`, then
aborts the application. The missing `outlined_edit.png` was independently
confirmed in the same Android source directory. Because loading the first
missing file aborts initialization, a separate runtime exception for
`outlined_edit.png` was not observed in that reproduction.

## Packaging context

The expected source location is
`TotalCrossSDK/src/main/resources/totalcross/res/android/`. The `deployTcui`
task builds `TCUI.tcz` under the SDK build output, and the distribution carries
it as `TotalCrossSDK/dist/vm/TCUI.tcz`. The missing files should be checked at
the Android resource inclusion and TCUI generation stages so the deployed
archive contains both expected paths.

For the lifecycle investigation only, the same-name Material assets were
copied temporarily into the Android resource path, `deployTcui` generated a
disposable TCUI archive, and only that archive was substituted into a
disposable SDK package. The overlay archive SHA-256 was
`e08519d84906a80e93e1b9e549c992c47fb20ae7ca8e74f78d4f66a18c0dc7fb`. The
temporary source aliases were removed immediately. No resource fix was
implemented in either lifecycle branch.

## Separate harness limitation

The lifecycle investigation also encountered an ADB timeout while its full
harness was sending Back after customer-app phases. Focused scenarios were run
directly afterward. This timeout is a separate test-harness limitation and is
not evidence of the missing-resource defect.

## Evidence

- [M1 startup-blocked report](../evidence/M1-api30-run.md)
- [M1 reproduction and overlay provenance](../evidence/M1-api30-reproduction.md)
- [Issue 563 investigation findings](../FINDINGS.md)

This is a proposal only. No issue has been created or modified remotely.
