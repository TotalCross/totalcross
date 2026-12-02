<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Findings

## Baseline

- Common source commit: `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- Common source tree: `9ddcd0275dad076260e3a60169ab1da870351252`.
- Starting branch: `investigation/android-thread-shutdown`.
- Historical failing product revision: `5464c21e3107e3f1ce9c287b724829e2bb870c1d`.
- Historical package and runtime hashes are recorded in `evidence/INDEX.md`.

## Historical Observation

The prior clean API 30 ARM64 file-I/O shutdown probe produced one
`FORTIFY: pthread_mutex_lock called on a destroyed mutex` SIGABRT in `Thread-2`
out of ten runs. A worker-side debug call after the exit request was absent in
that clean reproducer. The exact native stack, operation, and mutex owner were
not captured. Normal exit, SQLite, active foreground worker, and permission
controls passed under the historical conditions. See copied evidence and the
source report noted in `evidence/INDEX.md`.

## Current Architecture and Comparison

Pending M1 inspection.

## Causal Assessment

Pending native failure capture and lifecycle correlation. No mutex owner or
specific operation is currently established.

## Scope and Issue #432

Issue #432 broadly covers thread/context/GC safety and recommends cooperative
Android shutdown. The I05 signature is a narrower observed destroyed-mutex
abort. Whether they share a specific cause remains unproven.
