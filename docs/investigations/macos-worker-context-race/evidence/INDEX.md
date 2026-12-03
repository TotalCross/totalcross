<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Evidence Index

Full logs and downloaded archives remain outside Git under
`/tmp/macos-worker-context-race/`. Add one compact row per material run; retain
crash reports, relevant stdout/stderr, hashes, and identity metadata.

## Source Identities

| Config | Revision | Tree | Role |
|---|---|---|---|
| A | `6beef491f28c63aa364d3661dd5c37ccff01fb0d` | `9ddcd0275dad076260e3a60169ab1da870351252` | Original master |
| B | `e152abe8bd8c0f76d013b7372e1551a8456421ac` | `5770da7ebffb29c4bbbf24eb2555869f65e00cbd` | A plus POSIX product correction only |
| C | `b492090f23d7755f9a92b9268207ed6c591dd284` | `2090674b5b500ae3118d61b0ef15872e6521ca0b` | Clean integrated PR #587 |

## Historical Hosted Runs

| Run / job | Revision/config | Result | Artifact identity |
|---|---|---|---|
| [46960540614](https://github.com/TotalCross/totalcross/actions/runs/46960540614), job `143749283374` | PR #583 probe `50e8df2629272e7a899b27447a692aeb550a91ee` | Admission race missing expected markers; cause unknown | Artifact `15647378611`, ZIP SHA-256 `3dd6482517719964aa9a3881610a9b36b0f262739442fc7b68b8e1908e42e260` |
| [46938777509](https://github.com/TotalCross/totalcross/actions/runs/46938777509), job `143669062865` | Earlier PR #583 concurrent exit | Exit `-10` before worker ready | Artifact `15639371245`, ZIP SHA-256 `6bd8a6f9ae88fbd96bc778264d10de94c44841b896f0c60284c51c1dd2d8b075` |
| [47024539632](https://github.com/TotalCross/totalcross/actions/runs/47024539632), job `143975307879` | C, uninstrumented | Attempt 19 SIGSEGV `-11` at 1.023 s before worker ready | POSIX macOS artifact `15679699218`, ZIP digest `8ac90d427a45979758d626ca39f91379e1e0ea5c69f367ac47d29fc548477f89` |
| [47024554679](https://github.com/TotalCross/totalcross/actions/runs/47024554679), job `143975392320` | POSIX PR #583 head `16e093957631a9b5791cf42e59ba8e390d40f970`, instrumented | Concurrent exit 30/30 and admission race 30/30 pass | POSIX macOS artifact `15681685952`, ZIP digest `d2ccb4c5de99001d38bf98e76c584ea8da96f698c987afb2c3de24fe85c12b0e` |

The C native workflow also built Linux x86_64 and Windows Win32 and passed their
deployed controls. The uninstrumented/instrumented runs are not a matched
comparison because their product revisions differ.

## Current Investigation

No matched A/B/C run has been recorded yet. The downloaded C failure process
record is at
`/tmp/macos-worker-context-race/run-c-macos/concurrent-exit/19/process.json`:
exit code `-11`, 1.023 seconds, and only `TC_STARTUP_MARKER`. The artifact
contains no `.ips`, `.crash`, or dSYM.

The canonical C Release build artifact under
`/tmp/macos-worker-context-race/c-artifacts/macos/` has:

| Image | SHA-256 / UUID | Symbol state |
|---|---|---|
| `libtcvm.dylib` | `da20f2c557419f42d1ecf0e4885d3f22cad787511c80805ec9a9ac4377e20e96`; UUID `7B6D70BD-5507-3877-BE33-64AAE92CDE27` | No DWARF entries |
| `Launcher` | SHA-256 `190ab3a7fab43eb3ac80e814002d02b967a2c4fe8d23f630bffa5c4e480c9a97`; UUID `F8828975-9080-3CA1-93E9-FD5BB9547386` | No matching dSYM retained |

Build provenance identifies source tree C (`2090674b5b500ae3118d61b0ef15872e6521ca0b`);
the CI merge commit is `5c2c1feeb1f19e9433d031e19d68b949ceb1d408`. This evidence
confirms the prior release artifact cannot symbolize the failure. See
`TEST-MATRIX.md` for pending matched scenarios and `CHECKPOINT.md` for the next
action.
