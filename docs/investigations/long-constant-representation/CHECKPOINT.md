<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Active checkpoint

- **Active milestone:** M5 — regression validation and hosted CI.
- **Starting revision:** `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- **Starting tree:** `9ddcd0275dad076260e3a60169ab1da870351252`.
- **Branch/worktree:** `investigation/long-constant-representation` at
  `/Users/flsobral/.codex/worktrees/investigation-long-constant-representation`.
- **Last commit:** none; M1–M5 evidence and candidate are prepared but not yet
  committed.
- **Active paths:** `TotalCrossSDK/src/main/java/tc/tools/converter/oper/OperandConstant.java`,
  converter test fixture and test, standalone repro fixtures, and this
  investigation directory.
- **Next concrete action:** Commit the checkpointed evidence and correction,
  push the dedicated branch, then dispatch the canonical `merge.yml` build on
  that ref and record its required-platform results.
- **Validation completed:** Current master and v7.2.2 converter reproductions;
  full JavaSE reference; `javap -c -v`; controlled instruction differential;
  focused converter/TCZ regression; full SDK `test`; SDK `dist -x test`; focused
  copyright validation.
- **Deferred validation:** Hosted native builds and end-to-end native app
  execution. No local native desktop build was run. Android emulator is reserved
  by the other investigation.
- **Active decisions:** Use the pinned `origin/master` base; keep changes in the
  isolated worktree; preserve the long-specific immediate type; do not change
  native VM or TCZ ABI.
- **Blockers:** No existing non-PR canonical workflow runs this custom native
  app. `merge.yml` can build the native platform matrix on a manual dispatch but
  does not execute the long-constant fixture.
- **Deliberately untouched:** Main checkout, other worktrees, shared caches,
  remote issues, workflows, release branches.
- **Resume command:** `cd /Users/flsobral/.codex/worktrees/investigation-long-constant-representation`
