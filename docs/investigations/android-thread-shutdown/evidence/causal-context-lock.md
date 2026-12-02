<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Deterministic Context Mutex Reproduction

## Configuration

- Source baseline: `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- Device: API 30 ARM64, emulator `emulator-5554`, fingerprint
  `google/sdk_gphone_arm64/emulator_arm64:11/RSR1.240422.006/12134477:userdebug/dev-keys`.
- Diagnostic file-I/O APK SHA-256:
  `5a85892306eabd8544214511bc07dc746150b1039d6a3cbf3e67d8e1e1dce7d7`.
- Diagnostic `libtcvm.so` SHA-256:
  `e82933c1c08fcbfe4f5cebe3c413313f12f8a13a6f6c4047c39031e10e3e4983`.
- Tombstone Build ID: `07379ca004714c6d86570ef4f05ced6452ffa68b`.
  The extracted APK library has the same Build ID.
- The temporary instrumentation patch is preserved as
  `diagnostic-trace.patch`. Raw trace and tombstone are outside the repository
  under `/tmp/android-thread-shutdown/barrier4/`.

## Causal Sequence

1. The file-I/O probe worker was `Thread-2`, PID 6944, TID 6977. It completed
   the write loop and reached a host-controlled barrier immediately before
   `executeMethod()` released its context.
2. The trace recorded worker context `0xb400007a1cc66df8` and its
   `usageLockMutex` at `0xb400007a1cc67408`.
3. While the worker waited, the main thread finished finalization and
   `destroyContexts()` destroyed that same mutex at
   `0xb400007a1cc67408`.
4. The host released the worker. It immediately attempted the return-path
   `pthread_mutex_lock()` and Android FORTIFY aborted with the same address.

The tombstone reports SIGABRT on `Thread-2`. Its native stack is:

```text
abort
__fortify_fatal
HandleUsingDestroyedMutex
pthread_mutex_lock
executeMethod+14704
executeThreadRun+128
privateThreadFunc+116
```

For the exact Build ID above, `llvm-objdump` places the failing call at
`executeMethod+0x3970`; the call passes `context + 0x610`, matching the traced
`usageLockMutex` address. `llvm-addr2line` did not return a source line for the
optimized build, but the disassembly and trace identify the mutex field and
the `executeMethod()` return-lock path. The full tombstone is not committed.

This establishes a concrete, deterministic I05 failure mechanism: Android
shutdown destroys a worker context's `usageLock` before the worker can return
from `executeMethod()`. The earlier uninstrumented common-master failure has
the same FORTIFY signature and worker name but lacks its own tombstone; the
deterministic file-I/O reproduction establishes the exact matching lifecycle
failure without claiming that the original run retained a stack.

## Candidate Diagnostic Check

With the candidate Android active-thread guard enabled, a second diagnostic
file-I/O run logged the cleanup skip while its worker was live. The worker then
destroyed its own context; the main thread did not run finalizers or
`destroyContexts()`, and no FORTIFY abort occurred. This build also had the
diagnostic 20-second exit hold, so it is causal diagnostic evidence, not
production validation. Its APK SHA-256 is
`ed85c9825169a3ad5e489b7f208246d8c067a1125811931b5ff26c5d63af36c0`.

## Scope Note

The trace also observed a finalizer closing the file while the worker was
writing. The deterministic abort itself occurred later at the worker context
mutex, after the write loop completed. The proposed correction avoids
destructive VM cleanup while a VM-managed Java worker remains live; it does not
change ordinary `File` close semantics.
