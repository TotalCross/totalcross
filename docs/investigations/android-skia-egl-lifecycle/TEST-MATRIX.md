<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Test matrix

Statuses distinguish historical evidence from this campaign. Current-baseline
cases without recorded assertions remain not run.

## Milestone 1 — API 30 baseline

| App / case | Permission and lifecycle | Expected assertions | Status |
| --- | --- | --- | --- |
| Original customer app | Denied, then return from Settings | Startup, actual denied state, expected error, app completion or native crash | Permission screen opened; trace variant recorded expected `Operation not permitted`; no graphics crash in denied phase |
| Original customer app | Grant while Settings is open | Permission granted, create/delete markers or equivalent, app completion, no native crash | Reproduced SIGSEGV after return; exact APK logcat contains fatal signal in `initSkia` during `nativeSurfaceChanged` |
| Original customer app | Permission pregranted | Create/delete succeeds and app remains functional | Trace control created/deleted `/sdcard/asd`; same process remained alive; no native crash |
| Diagnostic variant | Denied and grant-in-place | Markers, permission state, completion, native stack | Denied operation reported expected error; grant-in-place created/deleted directory, then reproduced matching native stack |
| Diagnostic variant | Background/foreground and surface recreation | Surface recreation, visible rendering, process completion | Settings return exercised surface callback and reproduced crash; manual rotation and standalone background/foreground not run |

All six exact/trace phases ran on API 30 after a disposable test-package overlay
added the two same-name Material assets missing from the Android resource path.
The native crash is a reproduced failure, not a passing validation. In the
exact phase the harness summary reported the same PID while logcat captured a
fatal SIGSEGV for that PID; use the native log as the process outcome. Full
assertions and artifact provenance are in evidence/M1-api30-reproduction.md.

## Milestone 2 — ordered lifecycle diagnostics

| App / case | Permission and lifecycle | Expected assertions | Status |
| --- | --- | --- | --- |
| Exact app | Grant in Settings, return to app | Callback thread, EGL/Skia identities, crash stack | Reproduced SIGSEGV during `destroySkiaScreen`; EGL context replaced while old Skia resources remained |
| Trace app | Grant in Settings, return to app | Create/delete markers, identities, native completion | `/sdcard/asd` create/delete succeeded before SIGSEGV; reset-end event absent |
| Trace app control | Permission pregranted | Create/delete markers, matching EGL/Skia context, process alive | Created/deleted `/sdcard/asd`; same process remained alive and reset completed with its EGL context current |
| Full harness | All six exact/trace phases | Complete phase matrix | Incomplete: ADB timed out sending Back after exact phases; focused trace phases above were run directly |

Compact sequence, crash stack, build identity, and full-log location are in
evidence/M2-api30-lifecycle-diagnostics.md and
evidence/M2-api30-lifecycle-sequence.log.

## Milestone 3 — controlled API 30 candidate

| App / case | Permission and lifecycle | Expected assertions | Status |
| --- | --- | --- | --- |
| Trace candidate | Grant in Settings, return in place | Cleanup under old current EGL context before teardown; replacement init; file operation; no crash | PASS, initial run and five additional repetitions; create/delete succeeded |
| Trace candidate | Return without granting | Denial state/error; ordered cleanup; replacement init; no crash | PASS; expected `Operation not permitted` |
| Trace candidate | Permission pregranted | File operation; no prompt; app remains functional | PASS; create/delete succeeded |
| Customer candidate | Rotation, background, foreground | Surface recreation, replacement init, app responsiveness, no crash | PASS; one control, ROTATION_90 and Home/resume observed |
| Visual check | After grant-in-place surface recreation | Visible customer content | PASS; screenshot preserved in `evidence/M3-api30-candidate-rendered.png` |

All candidate cases used the existing API 30 ARM64 emulator, diagnostic
instrumentation, customer reproducer, and disposable TCUI overlay. The M2
instrumented baseline evidence was reused without rebuilding. Ordered events
and repeat results are in `evidence/M3-api30-candidate-sequence.log`; the
candidate patch and provenance are indexed in `evidence/index.md`. Results
confirm causality for these paths, not the full Android API matrix.

## Historical I03 results

| API | Historical result on official 7.3.0 | Current-master result |
| --- | --- | --- |
| 29 | No native graphics crash; legacy permission flow did not grant required write access | Not run |
| 30 | Native graphics crash in denied and grant-in-place flows | Reproduced on baseline in grant-in-place return; see M1 evidence |
| 35 | Native graphics crash in denied and grant-in-place flows | Not run |
| 36 | Native graphics crash in denied and grant-in-place flows | Not run |

## Final local emulator matrix

The user-requested final campaign covers ARM64 APIs 29, 30, 35, and 36. It
starts only after production implementation and explicit authorization to
continue. Record AVD image, ABI, renderer, SDK/runtime/APK identity, scenario,
permission state, visual assertion, completion, and crash result for each
completed case. Do not interpret API 29 legacy permission behavior as a
graphics failure.

## Milestone 4 — first API 30 checkpoint (superseded)

| Case | Result |
| --- | --- |
| ARM64 release build with diagnostics/test hooks | PASS, build3; 86 tasks, 13 executed |
| EGL cleanup policy | PASS, 5 direct C test cases |
| Exact app denied phase | PARTIAL; Settings opened with process alive, then existing ADB Back stall |
| Marker app surface replacement | PASS ordering once; old-context cleanup ended before EGL teardown and replacement Skia init |
| Permission filesystem assertions | INCOMPLETE; create/delete/error markers not established for all three states |
| Rotation/background/foreground | PARTIAL PASS; callbacks and responsiveness observed, no fatal signal |
| Lost-context / replacement-init-failure injection | NOT RUN; test hooks were not reached |
| Distinctive rendering/pixel assertion | NOT PASS; screenshot was blank white |

This table records the first M4 interval; the continuation below supersedes
these statuses where it contains newer evidence.

## Milestone 4 — resumed API 30 validation, earlier checkpoint (superseded)

| Case | Result |
| --- | --- |
| Diagnostics/test-enabled ARM64 Release build | PASS; 86 tasks, 13 executed; build log in `/tmp/codex-android-skia-egl-m4-recovery-build.log` |
| Default-off ARM64 Release build | PASS; 86 tasks, 13 executed; no diagnostic/test options enabled |
| Cleanup policy C test | PASS; valid/current, non-current rebind, lost, unavailable/bind failure, binding verification failure |
| Actual old EGL context destruction | PASS; both unbind and destroy succeeded, abandon cleanup completed, replacement EGL and Skia initialized |
| Failed replacement EGL initialization | PASS after readiness guard; failed attempt kept process alive and later callback restored EGL/Skia |
| Partial Skia surface initialization failure | PASS with test-only null-surface injection; cleanup completed and later surface callback restored graphics |
| Repeated empty cleanup | PASS; second cleanup begin/end completed without crash |
| Five consecutive EGL replacements | PASS; force hook plus five natural rotation changes; ordered cleanup/destroy/create/init evidence each iteration |
| Existing/shared and post-recreation images | PASS in diagnostics build; exact PNG pixel counts after every replacement |
| Default-off startup/background/foreground/termination | PARTIAL; process started, returned from Home, and terminated; captured resumed screen did not retain the full expected content layout |
| Original customer grant-in-place filesystem operation | NOT_RUN in resumed interval; M3 candidate passed but is not permanent-build evidence |
| Original customer denied-return filesystem operation | NOT_RUN in resumed interval; M3 candidate passed but is not permanent-build evidence |
| Original customer pregranted filesystem operation | NOT_RUN in resumed interval; M3 candidate passed but is not permanent-build evidence |
| Original customer and marker-only app on resumed production library | NOT_RUN; the application-level graphics probe used the resumed library |
| Corrected customer app native-crash check | NOT_RUN for permission scenarios; graphics-probe recreation and exceptional-path checks had no fatal signal after the guard |
| TCUI missing resources and ADB Back timeout | OPEN independent findings; neither was corrected |

This earlier M4 checkpoint is superseded by the final resumed cases below.
Milestone 5 and the API 29/30/35/36 matrix have not started.

## Milestone 4 — final resumed API 30 validation

| Case | Result |
| --- | --- |
| Reused default-off ARM64 Release runtime and compatible artifacts | PASS; embedded runtime SHA matches `c86831b5…`, test TCUI matches the recorded overlay, customer APK signatures verify |
| Exact customer / grant in place | PASS; Settings returned to same PID, app-op `allow`, no native crash |
| Exact customer / denied return | PASS; returned to same PID, app-op `ignore`, no native crash |
| Exact customer / pregranted | PASS; app-op `allow` before launch, no Settings screen, same live process, no native crash |
| Marker app / grant in place | PASS; same process, `/sdcard/asd` created and deleted, app-op `allow`, no native crash |
| Marker app / denied return | PASS; same process, expected `Operation not permitted`, app-op `ignore`, no native crash |
| Marker app / pregranted | PASS; `/sdcard/asd` created and deleted, app-op `allow`, no Settings screen, no native crash |
| Default-off initial probe rendering | PASS; exact expected red/yellow, blue/white, green/magenta RGB counts; all `debug.tcvm.*` hooks off |
| Default-off portrait after orientation round-trip | PASS; exact portrait counts match the initial capture; read-only Java lifecycle INFO logging was enabled |
| Default-off newly created image and continued interaction | PASS; cyan/black image pixels present; retained/shared image counts unchanged; same process responsive |
| Logging-suppressed pixel repetition | NOT_RUN; logger property set to `SUPPRESS` after capture, no rerun after 28-minute experiment cutoff |
| EGL replacement in default-off run | NOT_RUN as an EGL replacement assertion; surface generations 1–4 and callbacks are logged, but no EGL destroy/create events |
| Shared `initSkia()` return-contract review | PASS; all three direct callers check the result. Non-Android software initialization failure now propagates; compile affected non-Android backends in final PR review |
| API 29/30/35/36 matrix and Milestone 5 | NOT_RUN; require explicit approval |
| Missing TCUI resources and full-harness ADB Back timeout | OPEN independent findings; not investigated or corrected |

See `evidence/M4-api30-default-off-closeout.md` for artifact identities and
scenario evidence, `evidence/M4-api30-default-off-pixel-assertions.json` for
exact screenshot assertions, and the four `evidence/M4-api30-defaultoff-*.png`
captures. The accepted diagnostic-enabled five-replacement sequence remains
in `evidence/M4-api30-five-replacements.json`.

## Milestone 5 — API 36 authorized slice

| Case | Expected assertions | Status |
| --- | --- | --- |
| ARM64 API 36 environment and artifact provenance | Hardware-accelerated emulator; default-off APKs embed the reused release runtime | PASS |
| Exact customer, grant in place | Settings return, app-op `allow`, same live PID, no native crash | PASS |
| Exact customer, denied return | Settings return, app-op `ignore`, same live PID, no native crash | PASS |
| Marker, grant in place | App-op `allow`; create/delete `/sdcard/asd`; same process | PASS |
| Marker, denied return | App-op `ignore`; expected error 13; no directory; same process | PASS |
| Marker, pregranted | App-op `allow` before launch; create/delete `/sdcard/asd` | PASS |
| Retained/shared image rendering | Exact red/yellow, blue, green, and magenta pixels after transitions | PASS |
| Rotation and Home/foreground | Same process returns responsive; exact image counts retained | PASS |
| Settings return and new image | Retained/shared counts remain; new cyan image and black interior asserted | PASS |
| Default-off EGL replacement event assertion | Logging suppressed in default-off run; replacement itself not recorded | NOT_RUN |
| Equivalent diagnostic Settings-return replacement | Cleanup end precedes EGL destroy; new EGL current precedes Skia init end | PASS |
| Native crash scan | No `Fatal signal`, `SIGSEGV`, `SIGABRT`, `FATAL EXCEPTION`, or `Abort message` matches | PASS |
| API 35 and API 29 at this checkpoint | No tests had started at the API 36 checkpoint | NOT_RUN |

The portrait orientation round-trip consistently shifts all image bounds down
65 pixels while preserving their exact counts; post-transition captures use
matching shifted sample coordinates. Artifact identities, permission states,
filesystem assertions, hashes, pixel results, screenshots, and the diagnostic
event excerpt are in `evidence/M5-api36-validation.md`,
`evidence/M5-api36-scenario-results.json`, and
`evidence/M5-api36-pixel-assertions.json`.

## Milestone 5 — API 35 authorized slice

| Case | Expected assertions | Status |
| --- | --- | --- |
| ARM64 API 35 environment and artifact provenance | Hardware-accelerated emulator; reused APKs embed the default-off runtime | PASS |
| Exact customer, grant in place | Settings return, app-op `allow`, same live PID, no native crash | PASS |
| Exact customer, denied return | Settings return, app-op `ignore`, same live PID, no native crash | PASS |
| Marker, grant in place | App-op `allow`; create/delete `/sdcard/asd`; same process | PASS |
| Marker, denied return | App-op `ignore`; error 13 `Permission denied`; no directory | PASS |
| Marker, pregranted | App-op `allow` before launch; create/delete `/sdcard/asd` | PASS |
| Retained/shared image rendering | Exact red/yellow, blue, green, and magenta pixels after transitions | PASS |
| Rotation and Home/foreground | Same PID returns responsive; exact image counts retained | PASS |
| Settings return and new image | Retained/shared counts remain; cyan image and black sample asserted | PASS |
| Native crash scan | No fatal native or Java crash signatures in retained logs | PASS |
| EGL replacement in API 35 default-off run | Logging suppressed; surface callbacks not treated as EGL replacement evidence | NOT_RUN |
| API 35 diagnostic replacement control | Not repeated; accepted ordered API 30 and API 36 evidence reused | NOT_RUN |
| API 29 | Await explicit authorization; no tests started | NOT_RUN |

Exact screenshot counts and bounds, permission state, filesystem results,
source-log hashes, and screenshots are in `evidence/M5-api35-validation.md`,
`evidence/M5-api35-scenario-results.json`, and
`evidence/M5-api35-pixel-assertions.json`.

## Milestone 5 — API 29 authorized compatibility slice

| Case | Expected assertions | Status |
| --- | --- | --- |
| Reused API 29 ARM64 artifacts and emulator | Corrected default-off runtime hash, compatible APKs, hardware GLES renderer, hooks off | PASS |
| Exact customer, initial storage denial | Prompt shown; actual READ/WRITE denied; responsive same process; no native crash | PASS |
| Exact customer, denied Settings return | Returns to same PID; READ/WRITE remain denied | PASS |
| Exact customer, grant through Settings and return | Returns to same PID; READ/WRITE granted | PASS |
| Exact customer, pregranted startup | READ/WRITE already granted; no prompt; app focused | PASS |
| Marker, grant in place | Permission prompt allowed; create/delete /sdcard/asd; path absent | PASS |
| Marker, denied return | Settings returns to same PID; error 13; no create/delete; path absent | PASS |
| Marker, pregranted WRITE-only | WRITE allowed, READ denied before launch; create/delete succeeds | PASS |
| Independent READ and WRITE grants | READ-only and WRITE-only Package Manager states observed | PASS |
| Retained/shared graphics through portrait-landscape-portrait and Home/foreground | Exact image color counts and samples remain | PASS |
| New image after recreation | Cyan count and black interior exact; earlier image colors retained | PASS |
| Native crash scan | No fatal native or Java crash markers in focused logs | PASS |
| Default-off EGL replacement event assertion | No TotalCross EGL destroy/create pair recorded; rendering is not replacement proof | NOT_RUN |
| MANAGE_EXTERNAL_STORAGE flow | Not part of the API 29 legacy storage case | NOT_RUN |

API 29 artifact identities, actual permission states, source log hashes, and
scenario outcomes are in evidence/M5-api29-scenario-results.json. Exact
RGB24 counts, bounds, samples, and screenshot hashes are in
evidence/M5-api29-pixel-assertions.json. The report is
evidence/M5-api29-validation.md. All screenshot assertions used exact RGB
equality with zero tolerance.


## Milestone 6 — Boundary B clean integration API 36

| Case | Expected assertions | Status |
| --- | --- | --- |
| Integration branch contents and production behavior comparison | Intended correction/tests only; matches validated investigation lifecycle behavior | PASS |
| Clean Android ARM64 standard Release build | Integration source revision; default-off runtime and APK provenance recorded | PASS |
| Diagnostic and test hooks | Build option off; diagnostic properties zero; diagnostic strings absent | PASS |
| Cleanup policy regression test | Compile with warnings as errors; five cases | PASS |
| Graphics probe buildability | Compile against compatible SDK jar | PASS |
| Exact customer startup and grant-in-place | Actual UID app-op allow; Settings return to same process | PASS |
| Exact customer filesystem create/delete assertion | Direct operation evidence | BLOCKED |
| Marker startup and grant-in-place | Actual UID app-op allow; Settings return to same process | PASS |
| Marker filesystem operation | Create and delete `/sdcard/asd` | PASS |
| Natural portrait-landscape-portrait transition | Same process remains alive | PASS |
| Retained/shared image rendering | Exact representative RGB24 counts and samples in equivalent portrait screenshots | PASS |
| Newly created image after recreation | Confirmed button action and cyan/black pixels | BLOCKED |
| Post-transition interaction/repaint | Confirmed input response | BLOCKED |
| Default-off EGL replacement | Direct destroy/create evidence | NOT_RUN |
| Normal termination | Graceful exit assertion | NOT_RUN |
| Native crash scan | No original native crash in focused runs | PASS |
| Exact customer denied-return / pregranted | Not in authorized Boundary B focused cases | NOT_RUN |
| Four-API matrix / Boundary C | Explicitly out of scope | NOT_RUN |

Bounded-tap screenshot shows zero cyan pixels, but input delivery was not
confirmed; new-image result remains BLOCKED.

Detailed outcomes and artifact identities: `evidence/M6-boundary-b-api36-results.json`.
Pixel counts, samples, and capture hashes: `evidence/M6-api36-pixel-assertions.json`.


## Milestone 6 — Boundary C hosted non-Android compilation

Initial attempt `46210167576` is retained in the detailed compatibility report:
all three jobs stopped at CMake configuration because empty temporary-workflow
release overrides masked the pinned zlib-ng version. The corrected workflow
preflight passed and reused the same-revision dependency and bridge artifacts.

Corrected workflow run: [46221527311](https://github.com/TotalCross/totalcross/actions/runs/46221527311),
workflow head `739209aa00042c5524c761f3e454e8f4d25d849a`. Every runner verified
integration revision `3a200e50cb9a2a49e7f95a68377a45cf938433f8` and tree
`8408893fb78fc5f64afef04211aeda61d19228cf`.

| Configuration | Expected coverage | Status |
| --- | --- | --- |
| Linux x86_64 Release | Skia + software + SDL; compile/link | BLOCKED before compilation: container build identity lacked a usable Git worktree and `build-provenance.json` |
| macOS ARM64 Release | Skia + software + SDL; compile/link and Mach-O architecture/hash | PASS |
| Windows Win32/I386 Release | Skia + software + SDL; compile/link, pointer size, PE machine `0x014c` | BLOCKED after build/link: post-build check exited 1; pointer-size and PE header assertions were not retained |
| `skia.cpp` and `gfx_Graphics.c` | Compile/link of revised shared contract | PASS on macOS; compiled and linked per Windows build log; NOT_RUN on Linux |
| Desktop GLES/Skia | Applicable backend coverage | NOT_APPLICABLE; selected desktop configurations use software surfaces |
| Actual Windows PE output identity | Confirm I386 image and 32-bit pointer size | NOT_RUN; no PE files or cache were included in the failed-step artifact |
| Raw binary preservation | Retain outputs from successful platform | BLOCKED; macOS hashes/architectures are recorded, but raw binaries were not uploaded |

The macOS runner compiled `skia.cpp` and `gfx_Graphics.c`, linked `Launcher`
and `libtcvm.dylib`, and verified both outputs as Mach-O arm64. Windows logs
show the same source translation units, successful `Launcher.exe` and
`tcvm.dll` links, `Build succeeded`, and zero errors; its final architecture
validation did not complete. Run/job IDs, toolchains, dependency hashes, output
hashes, failure classifications, and evidence artifact digests are in
`evidence/M6-boundary-c-workflow-results.json` and
`evidence/M6-boundary-c-nonandroid-compatibility.md`.

At the run 46221527311 checkpoint, no further workflow had been dispatched.
Boundary C was closed as INCOMPLETE on 2026-11-29; see the final independent
outcomes below. Boundary D documentation closeout is authorized and complete.


### Focused provenance follow-up — run 46226270443

This single Linux/Windows-only workflow run used temporary workflow commit
`a1846636937d7ad13e2952f6831ab256d10377fb` and the unchanged integration
revision/tree. The clean checkout and compatibility checks passed. The inline
provenance step then failed its clean-source assertion after importing
`compatibility_contract`. A Python bytecode-cache side effect is suspected, but
the CI log did not identify an offending file; this remains a hypothesis. Both
target jobs were skipped; no build or artifact validation ran.

| Configuration/check | Status | Evidence |
| --- | --- | --- |
| Source checkout identity and clean check | PASS | Package job 141231929817 |
| Compatibility contract validation | PASS | Package job 141231929817 |
| Provenance generation and source archive | BLOCKED | Clean-source assertion failed after import; no offending path identified |
| Linux x86_64 Release compile/link | BLOCKED | Build job skipped before target execution |
| Windows Win32/I386 Release compile/link | BLOCKED | Build job skipped before target execution |
| Linux x86_64 output architecture and hashes | NOT_RUN | No binary produced |
| Windows I386 PE32 and pointer-size validation | NOT_RUN | No binary produced |
| Raw binary/evidence artifact upload | NOT_RUN | Packaging failed before source artifact upload |
| macOS ARM64 | PASS (prior run) | Accepted result from run 46221527311; not repeated |

The failure is in temporary workflow setup and is not evidence of a production
compile/link failure. The exact CI message and run log hash are recorded in
`evidence/M6-boundary-c-run-46226270443.json`. Boundary C is closed as
INCOMPLETE; do not repair or dispatch the temporary workflow again.


## Boundary C final independent outcomes

| Configuration/result | Status | Evidence |
| --- | --- | --- |
| macOS ARM64 compilation and linking | PASS | Run 46221527311 |
| macOS ARM64 binary architecture verification | PASS | Mach-O ARM64 outputs verified in run 46221527311 |
| Windows Win32 compilation and linking | PASS | Run 46221527311 build log reported successful Launcher.exe and tcvm.dll links |
| Windows I386 binary and 32-bit pointer verification | BLOCKED | Post-build architecture checks did not complete; no retained PE binaries |
| Linux x86_64 compilation and linking | BLOCKED | Run 46221527311 stopped at build identity before compilation |
| Desktop GLES/Skia | NOT_APPLICABLE | Both selected desktop configurations used Skia, software surfaces, and SDL |
| Final Linux/Win32-focused workflow run | BLOCKED before both builds | Run 46226270443 stopped in temporary source packaging; possible bytecode-cache side effect is an unconfirmed hypothesis |

Boundary C is closed as INCOMPLETE because temporary workflow setup prevented
the required Linux and Windows architecture results. The possible
bytecode-cache side effect is a hypothesis, not a confirmed file-level cause.
These statuses do not establish complete desktop compatibility. Boundary D
did not run builds or tests.

## Boundary D documentation and review

| Review item | Result | Evidence |
| --- | --- | --- |
| Integration base comparison | PASS | Refreshed `origin/master` `6beef491f28c63aa364d3661dd5c37ccff01fb0d` |
| Four logical integration commits / ten changed files | PASS | Integration HEAD `3a200e50cb9a2a49e7f95a68377a45cf938433f8`; `git diff --stat` and file list |
| Scope contains production correction and permanent regression coverage only | PASS | Reviewed all changed paths; no workflow or diagnostic artifacts |
| Integration behavior matches validated investigation correction | PASS | Valid-context cleanup, unavailable-context abandon path, and replacement initialization ordering reviewed |
| Material production defect discovered | NO | Review-only; no production edits or tests |
| Canonical PR workflow scope documented | PASS | `drafts/pull-request-draft.md` |
| Issue and PR drafts prepared; no remote updates | PASS | `drafts/issue-563-update.md`, `drafts/tcui-resource-issue-proposal.md`, `drafts/pull-request-draft.md` |
