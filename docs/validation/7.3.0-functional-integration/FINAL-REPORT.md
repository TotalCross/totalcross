<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# TotalCross 7.3.0 Functional Integration Homologation

**Final recommendation: `REQUIRES_CHANGES`.** Android evidence supports the
integrated candidate, including the EGL recovery correction. Keep PR #586 in
draft: the macOS admission-race divergence remains unexplained, and hosted CI
for the final integration source stopped at commit-message validation before
the required desktop builds ran.

## Revisions and Provenance

- Common baseline: `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- Initial integration revision: `928b453dd7e006ed57e492a672890ac33d82a409`.
- Tested product integration revision: `1f7d9fde95dbb1683b2626edfcc0d8a50d405b3d`,
  tree `555661668861e0fa37cfc6e67096116f364f3c46`.
- Dedicated integration branch: `validation/7.3.0-functional-integration`.
  The report commit follows the tested product revision and changes only this
  report.
- Corrected component heads verified on `origin` at closeout:
  - PR #571 EGL lifecycle: `6515cb9bf999df4a9557dd70775242af8dea752f`.
  - PR #573 image compatibility: `b00cd1d080b104e9352ec7fc368a5e4384db0ba1`.
- Other component revisions retained from the integration source:
  PR #569 `a9cc11530685de02fa246106f94098d7683214e7`, PR #585
  `4ff459d001058dfd865cc847c92480eaa13f8879`, PR #584
  `b7c3b288136577e8140bcd42af402fc2762f2314`, and PR #583
  `50e8df2629272e7a899b27447a692aeb550a91ee`.

The PR #571 correction calls `initGLES(&screen)` when a new valid Android
surface arrives after the prior graphics context was torn down. If
initialization fails, it leaves the surface unready and returns failure.
The Android API 30 reproduction showed that the old deferred path marked the
screen unready and returned without another surface callback, leaving the
process alive but the display black. Temporary diagnostics were removed from
the production build.

## Android Test Matrix

Device: `emulator-5554`, Android 11 / API 30, ARM64, hardware-accelerated
emulator on Apple Silicon. Rows marked “reused” passed on the earlier
integrated candidate before the final EGL-only source change; they were not
rerun on the final AAB. Graphics and shutdown rows 7–11 were rerun on the final
default-off AAB.

| # | Scenario | Result | Evidence |
|---|---|---|---|
| 1 | Startup with packaged TCUI resources and no overlays | PASS (reused) | `/tmp/functional-integration-730/ui/homologation-*` |
| 2 | Android, Holo, and Material styles | PASS (reused) | `/tmp/functional-integration-730/ui/homologation-*` |
| 3 | FloatingActionButton and OutlinedEdit initialization and interaction | PASS (reused) | `/tmp/functional-integration-730/ui/homologation-*` |
| 4 | Missing-image exception compatibility | PASS (reused) | SDK resource regression and deployed UI logs |
| 5 | Storage permission grant and denial | PASS (reused) | `/tmp/functional-integration-730/permission/grant.log`, `denial.log` |
| 6 | Original customer file creation, 16 MiB | PASS (reused) | `/tmp/functional-integration-730/customer-file/runtime.log` |
| 7 | EGL lifecycle through rotation and background/foreground | PASS | `/tmp/functional-integration-730/graphics-fixed-production/runtime.log` and screenshots |
| 8 | Retained and newly created image rendering | PASS | `returned.png`, `resumed.png`, `after-tap.png` in the graphics evidence directory |
| 9 | Cooperative POSIX worker shutdown | PASS | `/tmp/functional-integration-730/android-posix-fixed/smoke.log` |
| 10 | Ten file-I/O shutdown cycles and exact persisted bytes | PASS, 10/10 | `/tmp/functional-integration-730/android-posix-fixed/cycles.json` and cycle logs |
| 11 | SQLite committed row and integrity after restart | PASS | `/tmp/functional-integration-730/android-posix-fixed/restart-verify.log` |
| 12 | Worker-requested and concurrent exit | PASS (reused) | `/tmp/functional-integration-730/android-posix-results/` |
| 13 | Admission rejection during shutdown | PASS (reused) | `/tmp/functional-integration-730/android-posix-results/` |
| 14 | Blocked-worker timeout and recovery | PASS (reused) | `/tmp/functional-integration-730/android-posix-results/` |
| 15 | Long-constant runtime regression | PASS | `/tmp/functional-integration-730/long-constant-final/`; 100 values matched the exact candidate oracle |

The permission denial returned `Error Code: 1 - Operation not permitted` and
created no external file. The customer-file output was 16,777,216 bytes with
SHA-256 `080acf35a507ac9849cfcba47dc2ad83e01b75663a516279c8b9d243b719643e`.
The grant output was 25 bytes with SHA-256
`28f7d08b93b6a4f1e2fe032e869827590ab864ef056f4767d56a484e1dd13c05`.

The final shutdown AAB passed ten cycles. Each persisted file was 65,553 bytes
with SHA-256
`1f0d3fdddd45f0983fb7c054c661f5f5b17efcd619ef782ae511cfad6bf17a2e`.
After an app restart, the verifier reported that exact file hash,
`sqlite_integrity=ok`, and row `worker-shutdown-committed`. The same worker PID
survived graphics resume, and retained plus newly created image regions were
visible after resume and interaction.

## Artifact Identities

All Android artifacts below were built with EGL lifecycle test hooks disabled.

| Artifact | SHA-256 |
|---|---|
| SDK jar `TotalCrossSDK/dist/totalcross-sdk.jar` | `107724a1a443a5132852b8398a9e2fc648e74a775970bc6f17507dab1635b8b7` |
| Production AAB `TotalCrossSDK/dist/vm/android/TotalCross.aab` | `8fb04074982e53d5e795772eb82e3f126f6d88ea41973948e12edb1a592a9509` |
| ARM64 `libtcvm.so` embedded in AAB and graphics APK | `77747701105781736e03b5f709e1a0e76afb26d762c4449eb9e9619ca072795d` |
| Graphics probe APK `graphics-fixed-production/deployed/install/android/Main.apk` | `2ff75d704e10a74d444609258e3376a112cc975750fcd2b0d3a5e3a78454274c` |

The AAB is a local generated artifact and is not committed or published.
Screenshots are under
`/tmp/functional-integration-730/graphics-fixed-production/`.

## macOS Admission-Race Divergence

The original failing workflow was [run 46960540614](https://github.com/TotalCross/totalcross/actions/runs/46960540614),
job `143749283374`, artifact `15647378611`. Its log recorded admission
rejection but omitted the expected onExit release, worker completion, and
finalizer markers. Diagnostic rerun
[46973581457](https://github.com/TotalCross/totalcross/actions/runs/46973581457)
passed once with the expected markers. That rerun does not explain the original
divergence. The root cause remains `UNKNOWN`; it is not classified as a flaky
test.

## Hosted CI

- PR #571 exact corrected head `6515cb9...`: Merge flow
  [47018154228](https://github.com/TotalCross/totalcross/actions/runs/47018154228)
  passed Linux x86_64, macOS ARM64, Windows Win32, Android, and other selected
  builds. Native startup regression
  [47018154240](https://github.com/TotalCross/totalcross/actions/runs/47018154240)
  passed Linux x86_64 and macOS ARM64 deployed checks. This validates the
  component revision, not the combined integration tree.
- PR #573 pushed head `b00cd1d...`: Merge flow
  [47021280272](https://github.com/TotalCross/totalcross/actions/runs/47021280272)
  passed checkout and SDK build; native desktop jobs were skipped by its
  selected build scope.
- Integration source `1f7d9fde...`: Merge flow
  [47021306493](https://github.com/TotalCross/totalcross/actions/runs/47021306493)
  and native startup regression
  [47021306217](https://github.com/TotalCross/totalcross/actions/runs/47021306217)
  failed at commit-message validation before native builds. The rejected
  merge commits are `b486714b7efe35ec71441feb2544333b16aaca03` and
  `04ca8c62217ac111301832ef29cf0511d69ba90a`; their generated `Merge branch`
  titles violate the repository's conventional commit rules. The integration
  Linux x86_64, macOS ARM64, and Windows Win32 targets therefore remain
  `NOT_RUN` on the exact integrated revision. No remote history was rewritten
  to hide that failure.

## Release Decision and Remaining Work

PR #586 should remain draft. Reconcile the integration history through an
approved clean validation branch or another maintainer-approved path that
preserves component provenance and conventional commit validation, then run
the canonical integration workflows on the exact resulting tree. Investigate
the macOS admission-race divergence further before final release approval.

The POSIX shutdown correction is separately evidenced by PR #583; this report
does not attribute the EGL black screen or image-resource failures to I05 and
does not claim to resolve issue #432 broadly.

## Validation Commands

- `cd TotalCrossSDK && ./gradlew-agent dist -x test --warning-mode=none --console=plain` — PASS.
- Default-off Android Release AAB build — PASS; artifact identity is recorded above.
- `python3 scripts/validate-copyright-headers.sh --files docs/validation/7.3.0-functional-integration/FINAL-REPORT.md` — run for this report commit.
- `git diff --check -- docs/validation/7.3.0-functional-integration/FINAL-REPORT.md` — run for this report commit.
