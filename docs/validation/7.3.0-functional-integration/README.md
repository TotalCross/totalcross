<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# Functional integration evidence: historical report and current status

The accompanying [FINAL-REPORT.md](FINAL-REPORT.md) is preserved unchanged
from [PR #586, d361798f](https://github.com/TotalCross/totalcross/blob/d361798fddb49825301b0b1957243b42d59b2708/docs/validation/7.3.0-functional-integration/FINAL-REPORT.md).
Its recommendation and historical revision references must not be interpreted
as approval of a later release candidate.

- Android-tested product revision: `1f7d9fde95dbb1683b2626edfcc0d8a50d405b3d`,
  tree `555661668861e0fa37cfc6e67096116f364f3c46`.
- [#587](https://github.com/TotalCross/totalcross/pull/587) reconstructs the
  exact product tree at `fea3edafa1ce52d8c5f94a1e8f8d16d94c0cc72d` with
  conventional commit messages. Later changes are test/workflow changes.
  Its native runtime run [47024539632](https://github.com/TotalCross/totalcross/actions/runs/47024539632)
  failed on macOS; the canonical build and Linux/Windows controls passed.
- [#588](https://github.com/TotalCross/totalcross/pull/588) prepares release
  documentation and version alignment. Its build
  [47160111355](https://github.com/TotalCross/totalcross/actions/runs/47160111355)
  passed applicable jobs. Package validation and release dry run are separate
  outstanding gates.
- [macOS investigation](https://github.com/TotalCross/totalcross/tree/investigation/macos-worker-context-race)
  remains unresolved. Do not infer a confirmed native cause or release approval.
- Keep the distinction between tests executed on the final product revision and
  earlier Android observations reused by the original report.

The original report refers to raw logs and screenshots under
`/tmp/functional-integration-730/` on the investigator's computer.
Their continued availability was not verified when archiving this report.
Preserve available raw evidence in an approved evidence store with checksums
and an index; do not commit customer data, credentials, or transient binaries.
The text report and its original Git blob are retained regardless.

Closing the superseded integration PR does not close the related issues or
authorize merge, tag creation or publication.
