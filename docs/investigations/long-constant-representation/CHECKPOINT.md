<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Active checkpoint

- **Active milestone:** PR #584 homologation complete; ready for joint human review.
- **Shared baseline:** commit 6beef491f28c63aa364d3661dd5c37ccff01fb0d,
  tree 9ddcd0275dad076260e3a60169ab1da870351252.
- **Production PR:** branch fix/long-constant-representation at
  b7c3b288136577e8140bcd42af402fc2762f2314, tree
  28ce522be4e5da85bc3d1a1f093fc43281eadfc9. PR #584 remains OPEN and Draft.
- **Production commits:** f00294b5248b84383b203a542d3c0872bfc9c466 contains the
  operand correction; b7c3b288136577e8140bcd42af402fc2762f2314 adds expanded
  converter coverage and the standalone native probe/oracle.
- **Investigation branch:** investigation/long-constant-representation in
  /Users/flsobral/.codex/worktrees/investigation-long-constant-representation.
- **Isolated runtime validation:** branch
  codex/pr584-longconst-native-validation, head
  62d245d65f8e910afcd72d3b6ef94a20cf52b31d. It uses PR #585 harness revision
  6d9346288e64deb5315a6302b3461cfba059451d and adds validation-only wiring.
  PR #585 changed CI, scripts, and its Java fixture; it did not change VM
  implementation sources.
- **Runtime result:** hosted run 46932712066 passed baseline and candidate
  deployed probes on Linux x86_64, macOS ARM64, and Windows Win32/I386. Each
  baseline reproduced the 32768L bit pattern 0x40e0000000000000; the candidate
  matched the independent oracle on all 100 output keys on each platform.
- **Clean PR checks:** focused and full SDK tests, SDK distribution, and
  canonical workflow run 46931233149 passed on PR head b7c3b288.
- **Next action:** Joint human review. Do not merge or mark the Draft PR ready
  without explicit approval.
- **Deferred validation:** Android and iOS runtime tests, Windows AMD64, and
  performance work were not in scope. No local native desktop build was run.
- **Resume files:** FINDINGS.md, TEST-MATRIX.md, FINAL-REPORT.md, and
  evidence/INDEX.md hold the results and exact artifact identities.
