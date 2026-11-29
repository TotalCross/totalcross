<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Evidence index

## Historical sources

- I03 report and historical source/artifact identity: links in FINDINGS.md.
- Customer source and automation: performance-lab PR 7.
- Historical native crash run: performance-lab run 43113450337.
- Historical tested TotalCross revision: 5464c21e3107e3f1ce9c287b724829e2bb870c1d.

## Current campaign

Baseline source revision: 52a947b5295321d7350350bd618c55fb26304c00.

M1 initial startup-blocked attempt: M1-api30-run.md,
M1-api30-log-excerpt.log, and M1-api30-startup-error.png.

M1 current-baseline API 30 reproduction: M1-api30-reproduction.md,
M1-api30-crash-excerpt.log, and M1-api30-reproduced-home.png. The exact
customer APK and marker-only variant both recorded the historical native
SIGSEGV after return from the grant-in-place permission screen. The trace
variant recorded successful directory create/delete before the surface
callback crash. The test-only TCUI asset overlay and artifact hashes are
documented in the reproduction report.

M2 API 30 EGL/Skia lifecycle diagnostic build and focused runs:
M2-api30-lifecycle-diagnostics.md and M2-api30-lifecycle-sequence.log. The
trace grant-in-place phase created/deleted `/sdcard/asd`, then crashed while
destroying its Skia GPU surface after EGL context replacement. The paired
pregranted trace control completed the operation and remained alive. Full
diagnostic logcats and build artifacts remain outside Git in the results
directory referenced by the M2 report.

M3 controlled API 30 causal candidate: M3-api30-causal-candidate.md,
M3-api30-candidate-sequence.log, and M3-api30-candidate-rendered.png. The
ordered log shows old-context Skia cleanup completing before EGL teardown and
replacement Skia initialization succeeding. Grant-in-place passed six times;
denied-return, pregranted, and one rotation/background/foreground control also
passed. The isolated diagnostic source patch is
`../diagnostic-patches/M3-pre-egl-skia-cleanup-candidate.patch.gz`; candidate
source edits were reverted and no production correction was started. The
candidate AAB and disposable SDK ZIP hashes, and external build/log location,
are recorded in the M3 report. Missing TCUI assets and the M2 ADB Back timeout
remain independent findings.

Generated APKs, native binaries, emulator images, full SDK archives, caches,
full logcats, and tombstones remain outside Git. The committed stack excerpt
is sanitized and compact.

M4 first-interval results: M4-api30-initial-validation.md. Resumed M4 source,
binary identities, lifecycle events, exception injection/retry, and five
rendered EGL replacements:
M4-api30-resumed-validation.md, M4-api30-five-replacements.json,
M4-api30-context-loss-and-init-attempts.json,
M4-api30-guarded-retry.json, M4-api30-skia-init-retry.json, and
M4-api30-render-before.png, M4-api30-render-after-recreation.png, and
M4-api30-render-new-image.png. Final default-off customer permission
scenarios, equivalent-state pixel assertions, screenshot hashes, and the
default-off EGL replacement evidence limit are recorded in
`M4-api30-default-off-closeout.md` and
`M4-api30-default-off-pixel-assertions.json`, with four corresponding PNGs.
The TCUI resource gap and ADB Back timeout remain independent findings.

M5 API 36 functional validation reuses the default-off ARM64 Release runtime
and APKs. Permission assertions and source log hashes are in
`M5-api36-scenario-results.json`; exact portrait/landscape pixel counts,
representative samples, bounds, and screenshot hashes are in
`M5-api36-pixel-assertions.json`. The six graphics captures are
`M5-api36-*.png`. A separate natural diagnostic Settings return recorded
valid-current Skia cleanup, EGL destruction/recreation, and replacement Skia
initialization in `M5-api36-diagnostic-lifecycle-excerpt.log`. Full logcats
remain outside Git under `/tmp/codex-android-skia-egl-m5-api36/`; the compact
validation report is `M5-api36-validation.md`. API 35 and API 29 have not
started at that API 36 checkpoint.

M5 API 35 functional validation used the same default-off ARM64 Release
runtime and compatible APKs. Permission and filesystem outcomes, source log
hashes, and API 35 device identity are in `M5-api35-scenario-results.json`;
exact pixel counts, samples, image bounds, and screenshot hashes are in
`M5-api35-pixel-assertions.json`. The six graphics captures are
`M5-api35-*.png`; marker log excerpts are in
`M5-api35-permission-excerpts.log`. Full logcats remain outside Git under
`/tmp/codex-android-skia-egl-m5-api35/`. Default-off API 35 EGL replacement
was not established; no diagnostic replacement control was repeated.

M5 API 29 completion and the cross-API closeout are recorded in
M5-api29-validation.md and M5-summary.md. API 29 permission cases, device and
artifact provenance, hook states, and source-log hashes are in
M5-api29-scenario-results.json; exact RGB counts, samples, bounds, and screenshot
hashes are in M5-api29-pixel-assertions.json. The seven committed screenshots
are M5-api29-storage-prompt.png,
M5-api29-storage-permission-denied.png, and M5-api29-graphics-*.png.
Compact permission result lines are in M5-api29-permission-excerpts.log. Full
logcats remain outside Git in /tmp/codex-android-skia-egl-m5-api29/.

M5-summary.md consolidates corrected default-off functional results and the
separate EGL replacement evidence for APIs 29, 30, 35, and 36. It distinguishes
the historical 7.3.0 crashes, current corrected-runtime outcomes, rendering
assertions, direct diagnostic replacement evidence, and default-off replacement
events that were not recorded.


M6 Boundary B used the clean integration branch ARM64 Release runtime on the
API 36 hardware-accelerated emulator. Provenance, per-case outcomes, disabled
test hooks, customer/marker grant-in-place results, retained/shared rendering,
and regression checks are in `M6-boundary-b-api36-validation.md` and
`M6-boundary-b-api36-results.json`. Exact RGB24 counts, samples, and screenshot
identities are in `M6-api36-pixel-assertions.json`; three orientation captures and the bounded-tap follow-up are
`M6-api36-default-off-*.png`. Newly created-image interaction and direct
EGL replacement proof were not established.


M6 Boundary C used hosted workflow run 46210167576 for integration revision
`3a200e50cb9a2a49e7f95a68377a45cf938433f8`. Canonical dependency and bridge
preparation passed; the Linux, macOS, and Win32 jobs were blocked before
compilation by empty release-tag variables in the temporary workflow. See
`M6-boundary-c-nonandroid-compatibility.md` and
`M6-boundary-c-workflow-results.json`. Full CMake/toolchain logs and source
identity are `M6-boundary-c-*.log` and `M6-boundary-c-source-identity.txt`.
No compile/link result or Windows PE artifact was produced.


M6 Boundary C corrected workflow run 46221527311 used integration revision
`3a200e50cb9a2a49e7f95a68377a45cf938433f8` and tree
`8408893fb78fc5f64afef04211aeda61d19228cf`. macOS ARM64 passed compilation,
linking, and Mach-O identity checks; Linux stopped before compilation at the
container build-identity step; Windows compiled/linked but failed its final
architecture validation. See `M6-boundary-c-nonandroid-compatibility.md`,
`M6-boundary-c-workflow-results.json`, and the committed
`M6-boundary-c-run-46221527311-*` evidence; full build logs are stored as
`.log.gz` and their original-byte hashes are recorded in the JSON index. Raw
macOS binaries were not included in the uploaded artifact. Boundary C remains
incomplete.


M6 Boundary C focused follow-up run 46226270443 used the same integration
revision/tree and a temporary workflow limited to Linux x86_64 and Windows
Win32. The clean checkout and compatibility checks passed, then source
provenance stopped at the clean-source assertion after an inline Python import.
A generated bytecode cache is a plausible but unconfirmed hypothesis; CI did
not identify an offending file. Both builds were skipped; no source
archive or build artifacts were uploaded. Run/job identity, exact failure,
preflight outcomes, and package-log SHA-256 are in
`M6-boundary-c-run-46226270443.json`; the retained package job log is
`M6-boundary-c-run-46226270443-package-source.log.gz`. The dependency and native
bridge artifacts from run 46210167576 remain available and unexpired. Boundary
C is closed as INCOMPLETE. No further temporary workflow repair or dispatch
will be performed.


## Milestone 6 final closeout and drafts

`../FINAL-REPORT.md` consolidates the historical crash reproduction, confirmed
API 30 cause, isolated M3 candidate, permanent integration implementation,
cross-API functional rendering, diagnostic replacement evidence, clean
integration API 36 slice, and incomplete desktop compatibility results. It
keeps default-off rendering separate from direct EGL replacement evidence.

Boundary C's final independent statuses and workflow blockers remain in
`M6-boundary-c-nonandroid-compatibility.md`,
`M6-boundary-c-workflow-results.json`, and
`M6-boundary-c-run-46226270443.json`. The possible Python bytecode-cache cause
is unconfirmed. The final integration review and canonical PR workflow scope
are recorded in `../drafts/pull-request-draft.md`.

The self-contained, unsubmitted issue 563 update is
`../drafts/issue-563-update.md`; the independent missing-TCUI-resource issue
proposal is `../drafts/tcui-resource-issue-proposal.md`. The ADB Back timeout is
documented separately as a harness limitation. Boundary D made no production
changes, did not run builds or tests, and did not modify remote issues or open
a PR.
