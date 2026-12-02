<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# Checkpoint

- **Status:** M0–M6 complete; primary classification `NOT_REPRODUCED`. Current hosted field-array probes passed on Linux x86_64, macOS ARM64, and Windows Win32. No product correction is justified.
- **Started:** 2026-12-02 07:46 UTC (2026-12-02 04:46 America/Sao_Paulo).
- **Budget:** 180 minutes total; reserve the final 15 minutes for closeout; stop new experiments/builds at approximately minute 165.
- **Worktree:** `/Users/flsobral/.codex/worktrees/field-resolution-array-integrity`.
- **Branch:** `investigation/field-resolution-array-integrity`.
- **Baseline:** commit `6beef491f28c63aa364d3661dd5c37ccff01fb0d`; tree `9ddcd0275dad076260e3a60169ab1da870351252`.
- **Baseline source:** `origin/master`, observed 2026-12-02 07:46 UTC. The main checkout remains untouched at local `master` commit `61034a7562e7fa43df076dcc38bcd48128605395`; its untracked files are unrelated and preserved.
- **Evidence commits:** `2ae8609f1793e4a7fbb6836827823da51a75a8e2` (M1–M3 results), `f03082977054d8b69200c910f242480f96eedbca` (probe and CI), and `1074553e020bc9c49ba3f39bbffe3dc7c252bfdc` (opt-in dispatch input); pushed to the investigation branch.
- **Issue read:** complete issue #465 description read from GitHub on 2026-12-02.
- **Current next action:** commit/push the reconciled final report and evidence, then verify local and remote heads match.
- **Validation completed:** JavaSE minimal and benchmark-shaped reference cases; `javap -c -v`; converter/TCZ semantic checks on current master, v7.2.2, and issue-era source; current/v7.2.2/historical SDK `dist` builds; GitHub Actions runs `46844026769` and `46845369669` passed Linux x86_64, macOS ARM64, and Windows Win32 deployed probes. The second run verifies the opt-in dispatch input. See `evidence/INDEX.md` for identities, artifact hashes, and full-log paths.
- **Deferred:** historical native artifact execution and direct runtime offset/bound-cache instrumentation; exception-after-field-access and GC probes. No current divergence or memory-lifetime evidence justified these broader experiments.
- **Resume:** read this file, then `FINAL-REPORT.md` and the relevant `evidence/INDEX.md` entries.
