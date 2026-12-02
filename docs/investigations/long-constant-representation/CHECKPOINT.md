<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Active checkpoint

- **Active milestone:** Complete — M1 through M6.
- **Starting revision:** `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- **Starting tree:** `9ddcd0275dad076260e3a60169ab1da870351252`.
- **Branch/worktree:** `investigation/long-constant-representation` at
  `/Users/flsobral/.codex/worktrees/investigation-long-constant-representation`.
- **Candidate source commit:** `3173939f9560cadbabe8192d38417575eed69986` (fix,
  regression test, standalone fixture, and investigation evidence).
- **Closeout state:** Final report is committed and pushed. Local `HEAD` and
  `origin/investigation/long-constant-representation` were verified equal.
- **Active paths:** `TotalCrossSDK/src/main/java/tc/tools/converter/oper/OperandConstant.java`,
  converter test fixture and test, standalone repro fixtures, and this
  investigation directory.
- **Next concrete action:** None; ready for joint review.
- **Validation completed:** Current master and v7.2.2 converter reproductions;
  full JavaSE reference; `javap -c -v`; controlled instruction differential;
  focused converter/TCZ regression; full SDK `test`; SDK `dist -x test`; focused
  copyright validation.
- **Hosted validation:** Run 46840244680 completed successfully. Required
  macOS ARM64, Linux x86_64, and Windows Win32/I386 jobs passed; all additional
  jobs passed except the workflow-skipped Linux ARM32 cross job. See the
  evidence index for exact results.
- **Deferred validation:** End-to-end native app execution. No local native
  desktop build was run. Android emulator is reserved by the other
  investigation.
- **Active decisions:** Use the pinned `origin/master` base; keep changes in the
  isolated worktree; preserve the long-specific immediate type; do not change
  native VM or TCZ ABI.
- **Limitations:** No existing canonical workflow executes this custom native
  app. Hosted build success does not establish runtime output.
- **Deliberately untouched:** Main checkout, other worktrees, shared caches,
  remote issues, workflows, release branches.
- **Resume command:** `cd /Users/flsobral/.codex/worktrees/investigation-long-constant-representation`
