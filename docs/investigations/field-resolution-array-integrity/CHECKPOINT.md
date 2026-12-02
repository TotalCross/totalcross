<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# Checkpoint

- **Status:** M0–M6 complete; primary classification `NOT_REPRODUCED`. The historical benchmark reached process startup but not its field/array self-test. PR #585's focused desktop validation passed on its final head; no product correction is justified.
- **Started:** 2026-12-02 07:46 UTC (2026-12-02 04:46 America/Sao_Paulo).
- **Budget:** 180 minutes total; reserve the final 15 minutes for closeout; stop new experiments/builds at approximately minute 165.
- **Worktree:** `/Users/flsobral/.codex/worktrees/field-resolution-array-integrity`.
- **Branch:** `investigation/field-resolution-array-integrity`.
- **Baseline:** commit `6beef491f28c63aa364d3661dd5c37ccff01fb0d`; tree `9ddcd0275dad076260e3a60169ab1da870351252`.
- **Baseline source:** `origin/master`, observed 2026-12-02 07:46 UTC. The main checkout remains untouched at local `master` commit `61034a7562e7fa43df076dcc38bcd48128605395`; its untracked files are unrelated and preserved.
- **Evidence commits:** `2ae8609f1793e4a7fbb6836827823da51a75a8e2` (M1–M3 results), `f03082977054d8b69200c910f242480f96eedbca` and `1074553e020bc9c49ba3f39bbffe3dc7c252bfdc` (earlier probe/dispatch work, later removed from this branch's final tree because PR #585 owns the permanent tests), historical harness commits `b9718897c`, `ea8a15a1e`, `e046e969e`, `0847d3d44`, `092e684b4`, `93d5a9e08`, and separation commit `3afa45919`; pushed to the investigation branch.
- **Issue read:** complete issue #465 description read from GitHub on 2026-12-02.
- **Investigation source/workflow revision:** `3afa45919f8af4666336964fe8e454089dc4240a`, verified on local and remote branch before this documentation closeout. The permanent probe and desktop validators are isolated on the test branch in PR #585.
- **Closeout:** report/evidence changes are committed and pushed after focused validation; the accompanying closeout message records the final remote head and PR state.
- **Validation completed:** JavaSE minimal and benchmark-shaped references; `javap -c -v`; converter/TCZ semantic checks on current master, v7.2.2, and issue-era source; current/v7.2.2/historical SDK `dist` builds; Actions runs `46844026769` and `46845369669` passed the deployed probes; PR #585 final head passed focused Linux x86_64, macOS ARM64, and Windows Win32/I386 validation in `46933025713`. See `evidence/INDEX.md` for artifact identities, hashes, and logs.
- **Deferred / blocked:** historical benchmark field/array assertions (old VM stops in `Resources.uiStyleChanged` with file error 13; current VM with old deployment misses `RuntimeConfigurationStartup`); direct runtime offset/bound-cache instrumentation; exception-after-field-access and GC probes; Android/iOS and performance tests. No field/array divergence or memory-lifetime evidence justified broader runtime instrumentation.
- **Resume:** read this file, then `FINAL-REPORT.md` and the relevant `evidence/INDEX.md` entries.
