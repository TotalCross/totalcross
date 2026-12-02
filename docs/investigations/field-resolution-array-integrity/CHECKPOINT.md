<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# Checkpoint

- **Status:** M0–M3 complete at JavaSE/converter/TCZ level. M4/M5 hosted runtime validation pending; current evidence does not justify a product correction.
- **Started:** 2026-12-02 07:46 UTC (2026-12-02 04:46 America/Sao_Paulo).
- **Budget:** 180 minutes total; reserve the final 15 minutes for closeout; stop new experiments/builds at approximately minute 165.
- **Worktree:** `/Users/flsobral/.codex/worktrees/field-resolution-array-integrity`.
- **Branch:** `investigation/field-resolution-array-integrity`.
- **Baseline:** commit `6beef491f28c63aa364d3661dd5c37ccff01fb0d`; tree `9ddcd0275dad076260e3a60169ab1da870351252`.
- **Baseline source:** `origin/master`, observed 2026-12-02 07:46 UTC. The main checkout remains untouched at local `master` commit `61034a7562e7fa43df076dcc38bcd48128605395`; its untracked files are unrelated and preserved.
- **Last completed milestone commit:** `2ae8609f1793e4a7fbb6836827823da51a75a8e2`, pushed and verified on the investigation branch; it records M1–M3 evidence.
- **Issue read:** complete issue #465 description read from GitHub on 2026-12-02.
- **Current next action:** commit and push the focused probe plus hosted CI routing, then dispatch the existing workflow through `merge.yml`. The manual dispatch targets the branch version of `merge.yml`, which calls the existing reusable native-startup workflow.
- **Validation completed:** JavaSE minimal and benchmark-shaped reference cases; `javap -c -v`; converter/TCZ semantic checks on current master, v7.2.2, and issue-era source; current/v7.2.2/historical SDK `dist` builds. See `evidence/INDEX.md` for identities and full-log paths.
- **Deferred:** native runtime, actual runtime field offsets/bound-cache instrumentation, and exception-after-field-access behavior. These require a hosted divergence or reproduction before expanding instrumentation.
- **Resume:** read this file, then `PLAN.md` sections “Plan of Work” and “Surprises & Discoveries”; inspect only the active CI changes and relevant `evidence/INDEX.md` entries.
