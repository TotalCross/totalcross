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

### Workflow Dispatch Attempts

| Run | Outcome | Evidence |
|---|---|---|
| [47043391600](https://github.com/TotalCross/totalcross/actions/runs/47043391600) A, [47043510815](https://github.com/TotalCross/totalcross/actions/runs/47043510815) B, [47043533495](https://github.com/TotalCross/totalcross/actions/runs/47043533495) C | Failed before native build or execution | GitHub annotations reported `Unexpected value '30'` for the two reusable-workflow repetition inputs in `merge.yml`; fixed in `7153a03ee`. |
| [47044085809](https://github.com/TotalCross/totalcross/actions/runs/47044085809) | A; S6/S7 x1; completed | Native and SDK provenance match A. S1–S5 pass; S6 exits 0 with a 17-byte file; S7 is observational. Runtime output artifact `15688489308`. |
| [47044527727](https://github.com/TotalCross/totalcross/actions/runs/47044527727) | B; S6/S7 x30; completed | Native and SDK provenance match B. 64/65 observations pass; S7 attempt 26 returns `-11` at 0.821 s before worker-ready. Runtime output artifact `15689377910`. |
| [47044545244](https://github.com/TotalCross/totalcross/actions/runs/47044545244) | C; S6/S7 x30; completed | Native and SDK provenance match C. 64/65 observations pass; S7 attempt 19 returns `-11` at 0.873 s before worker-ready. Runtime output artifact `15688879672`. |
| [47046464198](https://github.com/TotalCross/totalcross/actions/runs/47046464198) | B; optimized symbols + one LLDB replay; completed | S1-S5 passed; S6/S7 passed 30/30. The LLDB replay completed the worker lifecycle and exited 0 without a stop reason, stack, or register capture. macOS artifact `15691325147`; runtime output artifact `15690069061`. |

### Matched Release Results

All three runs passed S1–S5. B and C passed 30/30 S6 attempts and 29/30 S7
attempts; each S7 crash log contains only the application/VM path and
`TC_STARTUP_MARKER`, with no `TC_WORKER_READY`. The captured worker file is the
17-byte prefix in each failure directory. Neither output artifact contains an
`.ips` or `.crash` report, so no native stack was retained.

| Config | Exact source commit/tree | VM SHA-256 | Launcher SHA-256 | SDK JAR SHA-256 |
|---|---|---|---|---|
| A | `6beef491f28c63aa364d3661dd5c37ccff01fb0d` / `9ddcd0275dad076260e3a60169ab1da870351252` | `51ffc04a06d7bd58db51265e701342cf9ff8aa1d6ee42969f4275b707ca4806e` | `bd409b5cf77b36d258734533e6d90c9fe6cdba2cbf40b2ff98768284d926ba04` | `970876eb5223c494b5b4a5465fb51a1be9fab4e19cab742b53d4f59301a52f5a` |
| B | `e152abe8bd8c0f76d013b7372e1551a8456421ac` / `5770da7ebffb29c4bbbf24eb2555869f65e00cbd` | `b0a6afc68ad3be5cdd6d3540a22bb81ff63f2a8134a9b400b9c9aac4c759686b` | `0d367e487e29e18140f254d23c8499b7d2fc98a9af2c20f005244b764d8cdf34` | `731f5db5ca91658a33596a865bbdbddfa56d0f9f491d2ef7e15ed497bbd07c59` |
| C | `b492090f23d7755f9a92b9268207ed6c591dd284` / `2090674b5b500ae3118d61b0ef15872e6521ca0b` | `da20f2c557419f42d1ecf0e4885d3f22cad787511c80805ec9a9ac4377e20e96` | `190ab3a7fab43eb3ac80e814002d02b967a2c4fe8d23f630bffa5c4e480c9a97` | `ab1cc333d9620af63574415090d8533c82a9f0c0dfe43d0842d694e5562f7ee8` |

Downloaded runner outputs are under `/tmp/macos-worker-context-race/run-a/`,
`run-b/`, and `run-c-m1/`. The B crash record is
`run-b/macos-worker-context-B/m1-matrix/S7/26/process.json`; C is
`run-c-m1/macos-worker-context-C/m1-matrix/S7/19/process.json`.

The optimized B diagnostic build under
`/tmp/macos-worker-context-race/b-symbol-build/` identifies exact B source
commit/tree in `build-provenance.json`. VM UUID
`443DF2D4-5105-3B85-8748-EC2BEE6F03F3` matches its dSYM; Launcher UUID
`471988F9-7126-381D-A9BA-62D81BC67E05` matches its dSYM. VM SHA-256 is
`a97ba6a78e42fae8b7d67cba1e19133c9bb3b9414f5b0247829fcb9dd3658da5`; Launcher
SHA-256 is `f13cb6607115d6f4852976e867ad81c1fdb01de9e8bf90263599ac14e3954ffc`.

The runtime output's `lldb-capture.json` initially mislabeled the replay as
`captured-fault`: the parser matched LLDB's `process handle SIGBUS/SIGSEGV`
configuration table. The raw log shows normal application completion, including
`TC_WORKER_READY`, `TC_WORKER_WRITE_COMPLETE`, and `TC_FINALIZER_RAN`, followed
by process exit 0. It contains no LLDB process stop reason, fault address,
backtrace, or register dump. A correction now classifies only actual process
stop reasons and the manual path requests five bounded replays; that revised
path has not yet been run on hosted macOS.

The canonical C Release build artifact under
`/tmp/macos-worker-context-race/c-artifacts/macos/` has:

| Image | SHA-256 / UUID | Symbol state |
|---|---|---|
| `libtcvm.dylib` | `da20f2c557419f42d1ecf0e4885d3f22cad787511c80805ec9a9ac4377e20e96`; UUID `7B6D70BD-5507-3877-BE33-64AAE92CDE27` | No DWARF entries |
| `Launcher` | SHA-256 `190ab3a7fab43eb3ac80e814002d02b967a2c4fe8d23f630bffa5c4e480c9a97`; UUID `F8828975-9080-3CA1-93E9-FD5BB9547386` | No matching dSYM retained |

Build provenance for the earlier C run identifies tree
`2090674b5b500ae3118d61b0ef15872e6521ca0b`; its CI merge commit was
`5c2c1feeb1f19e9433d031e19d68b949ceb1d408`. The prior and matched Release
artifacts cannot symbolize the failure. See `TEST-MATRIX.md` for scenario
results and `CHECKPOINT.md` for the next action.
