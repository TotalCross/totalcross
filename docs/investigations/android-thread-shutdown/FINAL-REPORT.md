<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Final Report

**Primary outcome:** `FIX_VALIDATED`.

## Starting and Final Revisions

- Starting common source: `6beef491f28c63aa364d3661dd5c37ccff01fb0d`;
  tree `9ddcd0275dad076260e3a60169ab1da870351252`.
- Candidate source commit: `189bb9bcfccdca87f140781129d47fc6a7b7c15a`
  (`fix(vm,android): preserve live worker contexts at exit`).
- This is the final tested source revision. The documentation-only closeout
  follows it without changing the tested code.
- Investigation branch: `investigation/android-thread-shutdown`, in the
  dedicated worktree `/Users/flsobral/.codex/worktrees/android-thread-shutdown`.

## Baseline and Historical Results

- Historical product source `5464c21e3107e3f1ce9c287b724829e2bb870c1d`
  failed in 1/10 clean API 30 ARM64 file-I/O shutdown cycles. Common master
  reproduced the same FORTIFY/SIGABRT on the first 1/1 file-I/O run. The
  uninstrumented common-master process did not retain a native stack.
- PR #571 (Skia/EGL lifecycle) and PR #573 (image compatibility) were absent
  from the common baseline. No integration overlay was used.
- Device: Apple Silicon host, API 30 / Android 11 ARM64 emulator 36.3.10,
  serial `emulator-5554`, fingerprint
  `google/sdk_gphone_arm64/emulator_arm64:11/RSR1.240422.006/12134477:userdebug/dev-keys`.
- Baseline and candidate SDK, AAB, APK, runtime, and Build ID identities are
  in `evidence/INDEX.md` and
  `evidence/candidate-validation-results.json`.

## Cause and Shutdown Ordering

The destroyed mutex is the worker context's `usageLockMutex`. Android
`MainWindow.exit()` clears `keepRunning`; after the event loop returns,
`exitProgram()` calls `destroyAll()`. `threadDestroyAll()` invokes Android's
no-op `privateThreadDestroy()` and does not cancel or join workers. The main
thread runs finalizers and `destroyContexts()`, where `deleteContext()` destroys
the worker's usage mutex and frees its heap. When the worker returns from its
Java `run()` method, `executeMethod()` locks the same mutex to release its
context. The deterministic host-controlled barrier held the worker at this
return path, recorded destruction of its exact mutex, then released it to
reproduce FORTIFY at that address.

The matching tombstone stack is `pthread_mutex_lock` from
`executeMethod()+14704`, `executeThreadRun()+128`, and
`privateThreadFunc()+116`. Matching Build ID and disassembly map the call to
`executeMethod()+0x3970` and `context + 0x610`. The initial uninstrumented
failure had no stack of its own; the later deterministic run establishes the
same lifecycle mechanism without claiming otherwise. The trace separately
observed a finalizer closing the file during worker writes; that is another
unsafe ordering, not the owner of the reported mutex.

## Candidate Correction and Risk Analysis

The Android-only candidate counts managed Java workers atomically from before
thread creation until the native wrapper finishes using thread arguments and
VM state. If the count is nonzero, `destroyAll()` returns before thread
destruction, finalizers, context destruction, and global teardown. Android's
existing `privateExit()` then calls `System.exit(3)`. When no worker is live,
the existing cleanup path runs. No cancellation, join, global lock, sleep, or
unbounded wait was introduced. Non-Android preprocessor branches retain their
prior behavior.

This avoids deadlock and self-join risks and prevents context/resources from
being destroyed while an Android worker still uses them. The tradeoff is
explicit: when a worker remains live, native cleanup and application finalizers
are left to process reclamation. An in-flight file write or other
finalizer-dependent work may not complete. This is limited to Android process
exit with a live VM-managed thread; maintainers should retain this tradeoff in
the release decision.

## Validation Results

- Android production-config build passed:
  `ANDROID_HOME=/Users/flsobral/Library/Android/sdk ANDROID_SDK_ROOT=/Users/flsobral/Library/Android/sdk ./gradlew assembleAssets bundleRelease --warning-mode=none --console=plain`.
  Log: `/tmp/android-thread-shutdown/candidate-final/build.log`.
- Final production artifacts: AAB SHA-256
  `5d4e15f53778a43bc44f5791c1d6bdea60197cfa0c93645b7a3f2cc0e7c404fd`;
  `libtcvm.so` SHA-256
  `54f93c042e1d87d534de2d076a8822495e98157040b3031bd44404d518eb431e`,
  Build ID `ef669cdac292cb7d9aec24e818c03acd6cee8b77`.
- Candidate production passed file-I/O shutdown 10/10; normal exit/restart
  3/3; active Java worker; SQLite activity; external-storage permission grant
  and denial; worker-requested exit; and two simultaneous worker exit requests.
  No candidate production run recorded the destroyed-mutex FORTIFY signature.
- The candidate diagnostic hold run logged the cleanup skip with a live worker
  and later worker-owned context destruction. It used diagnostic hooks and a
  20-second hold; it is causal ordering evidence, not production validation.
- Background/foreground followed by exit is `BLOCKED`: PID 8711 hit an
  independent `TC Event Thread` SIGSEGV in Skia/EGL surface teardown before
  reaching I05 exit. Active flush/close shutdown was not run.
- Hosted Linux/macOS/Windows desktop builds were not run. All product edits are
  under Android preprocessor conditions; the available workflow dispatch
  starts a broader matrix that includes excluded platform jobs. No desktop
  behavior is claimed.
- Copyright header validation and `git diff --check` pass for changed source
  and documentation. Full scenario statuses and APK hashes are in
  `TEST-MATRIX.md` and `evidence/candidate-validation-results.json`.

## Limitations and Issue #432

The exact I05 cause and Android production candidate are validated on one API
30 ARM64 emulator. Ten production cycles are regression evidence, not causal
proof by themselves; the deterministic baseline barrier and candidate
diagnostic ordering provide that proof. The independent graphics failure,
active flush/close timing, and desktop compile/link coverage remain unvalidated.
The candidate addresses only this destroyed-context-mutex exit ordering. It
does not resolve issue #432's broader thread/context/GC concerns.

## Release Recommendation

Recommend this targeted candidate for 7.3.0 after maintainers review and accept
the documented finalizer tradeoff when Android exits with live workers. Keep
the remaining issue #432 work separate; do not describe this as a general
thread-safety fix.

## Recommended Commits

- Candidate source commit for a future clean PR: `189bb9bcfccdca87f140781129d47fc6a7b7c15a`.
- Causal evidence milestone: `f1480d3270878b80201382a3dac40375d796b809`.
- No PR was created and no remote issue was modified.

## Emulator Closeout

The `MANAGE_EXTERNAL_STORAGE` app-op was reset to `default`, READ/WRITE storage
permissions are denied, and the two named probe files were removed. The API 30
emulator was stopped and is no longer listed by `adb devices`. No I08 APK was
present in the other worktree; it contained AAB outputs only, so no unverified
bundle was installed. Android 11 does not expose `pm clear-permission-flags`;
the READ permission retains a `USER_FIXED` denial flag after the denial test.
The permission remains denied, matching the observed starting permission
state; global `reset-permissions` was avoided to preserve unrelated apps.
