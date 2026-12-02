<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Evidence Index

## Historical Campaign

- Source repository: `TotalCross/totalcross-performance-lab`.
- Source branch: `investigation/totalcross-7.3.0-functional-validation`.
- Source branch commit: `6ce6c8fa0b2bbd8fdb6ac81a423ab332f9342483`.
- Product source revision: `5464c21e3107e3f1ce9c287b724829e2bb870c1d`.
- Official workflow: [Actions run 40878222908](https://github.com/TotalCross/totalcross/actions/runs/40878222908), artifact `12899147776`.
- Official artifact SHA-256: `a966f79d9193c7ee5757cfd66d17d73fbd73a478f7debe9394d898c413f044d5`.
- Nested package SHA-256: `c9552cb95e1a09798637ad74266f91b62c6ea0ddc3d8dafa8402ac987f70288e`.
- SDK jar SHA-256: `23a0e5f16146414419c43f418d554f494d6acad362aa0e03ca11e11bfd430475`.
- Android `libtcvm.so` SHA-256: `bf630c7bf8a7a33323631c3b59699157d621a4f4587aac77779931a2de2544ad`.
- Environment: API 30 / Android 11, ARM64 AVD, emulator 36.3.10, Apple M1 Pro
  GPU renderer.
- Result: 1/10 clean file-I/O shutdown cycles aborted on `Thread-2` with the
  destroyed-mutex FORTIFY message. The native stack and mutex owner were not
  retained. Historical source fixture and original results/log are copied
  alongside this index.
- The copied source fixture, build helper, JSON, and event log have SHA-256
  values `594a3c6d31f243d6c3c2de3426b546a4acd3cb1591efaee29b88e5f6bfe708ff`,
  `6f2a3bcf7dad52818537bab973dd3c6cddb8651271285b2a566982523d0f80c1`,
  `fce8b33fdcf78d0ac545800524f3940d017c42b0ea924bfc34e8709dd0afb2c9`, and
  `66aded4222f7137d7db2b28803973294094aad89d8f4c94f1599cd3e0cf72ac6`,
  respectively. `.txt` suffixes preserve these historical files as evidence,
  not active product/test sources.

## Current Investigation

| Time (UTC) | Revision/configuration | Evidence | Result |
| --- | --- | --- | --- |
| 2026-12-02 | Common `origin/master` `6beef491f28c63aa364d3661dd5c37ccff01fb0d`, tree `9ddcd0275dad076260e3a60169ab1da870351252` | New isolated worktree; no source changes | Baseline established; emulator not yet started |

Append one compact record per material experiment. Store full logs outside
tracked source; preserve only short relevant excerpts, hashes, and retrieval
instructions here.
