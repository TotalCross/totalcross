<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# POSIX Worker Shutdown Homologation — PR #583

**Recommendation: `APPROVE_WITH_LIMITATIONS`.** The candidate passed the
exercised Android API 30 ARM64 runtime matrix, deployed Linux/macOS checks, and
canonical cross-platform builds. Maintainers still need to accept the
two-second grace/timeout policy and the existing Android timeout exit status.

## Tested Revisions and Artifacts

- Common baseline: `6beef491f28c63aa364d3661dd5c37ccff01fb0d`, tree
  `9ddcd0275dad076260e3a60169ab1da870351252`.
- Candidate product source: `8c791d79e8400aa039cf3e1bcd7963db287a0269`.
- Final PR head: `a34e40194e42633f7e1e14241081e394b973c4e8`; it adds only
  `workflow_dispatch` to the native regression workflow.
- Android API 30 / Android 11 ARM64 AAB SHA-256:
  `cdd2ce93db4b44a5783b100ef12bccfd3c76ccd655e50ca4d93c8fc9fccf7f35`.
  Probe APK SHA-256:
  `5aadf68446e1dbaeee852abcbfbdd3efee781e15cf0068c04fae8f4f0d326084`.
- The deployed Linux/macOS checks use the repository's native startup
  regression harness, extending the existing deployed-runtime and field/array
  validation infrastructure. No unrelated production changes were imported.

## Results

On the local hardware-accelerated API 30 ARM64 emulator, the baseline plus ten
repeated normal shutdown runs each produced the exact 65,553-byte file with
SHA-256
`1f0d3fdddd45f0983fb7c054c661f5f5b17efcd619ef782ae511cfad6bf17a2e` and a
committed SQLite value with `integrity_check=ok`. Shutdown began while a worker
held an open file and SQLite transaction. `onExit` released it to perform the
remaining write, flush and close, commit SQLite, and return. Finalizer markers
were observed in the baseline, worker-requested, concurrent-exit, and
admission-race runs; saved settings also survived restart.

No candidate production run emitted the original destroyed-mutex FORTIFY or a
fatal signal.

Worker-requested exit, two concurrent exit requests, eight short-lived churn
workers, eight nested workers, and GC pressure passed. A race attempting up to
4,096 starts was rejected at attempt 117 after admission closed, then drained
and persisted data successfully. The blocked-worker case exited after 2.181
seconds without releasing the worker or claiming successful cleanup; restart
recovered the 17-byte file prefix, prior committed SQLite row, and prior
settings. Android followed the existing `System.exit(3)` path; the emulator did
not expose a separate native exit status for assertion.

Storage permission grant succeeded. The denied control used the Android
permission UI and denied app-op; the application received TotalCross error
code 1 (`Operation not permitted`, EPERM), handled it, shut down, and left no
external file. The clean graphics baseline had previously failed in Skia/EGL
before reaching this scenario. A disposable integration with PR #571 head
`3a200e50cb9a2a49e7f95a68377a45cf938433f8` and PR #573 head
`75ddcf43065bed7fa052bcbc913371c362b3f63c` passed background/foreground
callbacks, worker drain, and persistence without a graphics crash. Those
changes were not included in PR #583.

The canonical Merge flow [46937956085](https://github.com/TotalCross/totalcross/actions/runs/46937956085)
passed SDK/native bridge generation and applicable builds for Android, Linux
x86_64/ARM64/ARM32, macOS ARM64, Windows Win32/I386, and iOS. The intentionally
disabled `linux-arm32v7-cross` job remained skipped. Native startup regression
[46938095297](https://github.com/TotalCross/totalcross/actions/runs/46938095297)
passed its Linux helper contract, canonical Linux/macOS builds, and deployed
Linux x86_64/macOS ARM64 worker-shutdown validators. The Linux launcher calls
`dlclose` after the VM entry point returns; normal validator completion
therefore exercised the successful drain/reaper join before launcher unload.
The blocked timeout path instead exits the process without returning to
`dlclose`.

## Lifecycle Review

The POSIX admission reservation covers the interval from managed start request
through publication, and the lifecycle mutex is released before Java work or
joins. The reaper owns each native record until `pthread_join` succeeds. A
worker completes its context cleanup and its last VM/object access before it
publishes completion. Shutdown closes admission, waits for in-flight start
publication, lets the reaper join workers, joins the reaper itself, and checks
that no managed context remains before teardown continues. Join or condition
failure does not authorize finalizers, context destruction, or returning to a
launcher that could unload the VM.

The POSIX selector is derived from target platform macros and has no independent
off switch. The Windows Win32/I386 build compiled the inactive legacy path; the
existing Windows shutdown behavior was not redesigned. No demonstrated
production defect required another implementation change.

## Limitations and Recommendation

The two-second grace is bounded and the timeout behavior is tested, but this
campaign does not establish that two seconds is sufficient for every
application's cooperative persistence work. Timeout deliberately terminates
the process and may leave in-flight application work incomplete. Maintainers
should approve that tradeoff and the Android status behavior before release.
Windows runtime, pthread create/join fault injection, and an embedded-host
unload or repeated-start scenario were not run. Issue #432's wider
thread/context/GC concerns remain out of scope.

Subject to those stated policy limits, the evidence supports merging this
targeted shutdown correction. PR #583 remains open and draft; this investigation
did not merge it, modify issue #432, or publish a release.

## Validation Commands

- `cd TotalCrossSDK && ./gradlew-agent dist -x test --warning-mode=none --console=plain` — PASS; log `/tmp/posix-worker-shutdown-homologation-sdk.log`.
- `cd TotalCrossVM/android && ./gradlew :tcvm:fetchNativeDependencies assembleAssets bundleRelease --warning-mode=none --console=plain` — PASS; log `/tmp/posix-worker-shutdown-homologation-android-clean-final.log`.
- `python3 -m py_compile scripts/validate-native-startup-linux.py scripts/validate-native-startup-macos.py` — PASS.
- `python3 -m json.tool docs/investigations/android-thread-shutdown/evidence/posix-homologation-results.json` — PASS.
- `python3 scripts/validate-copyright-headers.sh --files .github/workflows/native-startup-regression.yml TotalCrossSDK/src/test/resources/native-startup/LinuxStartupProbe.java scripts/validate-native-startup-linux.py scripts/validate-native-startup-macos.py` — PASS.
- `python3 scripts/validate-copyright-headers.sh --files docs/investigations/android-thread-shutdown/POSIX-HOMOLOGATION-PLAN.md docs/investigations/android-thread-shutdown/POSIX-FINAL-REPORT.md docs/investigations/android-thread-shutdown/TEST-MATRIX.md docs/investigations/android-thread-shutdown/FINDINGS.md docs/investigations/android-thread-shutdown/CHECKPOINT.md docs/investigations/android-thread-shutdown/evidence/INDEX.md` — PASS.
- `git diff --check -- .agent/state/posix-worker-shutdown-homologation.md docs/investigations/android-thread-shutdown` — PASS.
- Hosted runs `46937956085` and `46938095297` — PASS (linked above).

Local Linux/macOS desktop builds and runtime tests were not used; the mission
requires hosted CI for desktop validation. Windows runtime, iOS runtime,
performance tests, pthread fault injection, and embedded-host unload/restart
were not run.

## Evidence

See `evidence/posix-homologation-results.json` for structured results, exact
run identifiers, artifact hashes, and local log paths; `evidence/INDEX.md` for
the evidence map; and `TEST-MATRIX.md` for individual classifications. Full
local Android traces and build logs remain under
`/tmp/posix-worker-shutdown-homologation/`.
