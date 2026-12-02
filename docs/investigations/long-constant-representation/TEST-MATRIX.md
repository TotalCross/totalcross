<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Test matrix

Status codes: `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`, `NOT_APPLICABLE`.
“Candidate” means converter output and TCZ serialization after the correction;
native runtime execution is listed separately.

| Scenario | JavaSE reference | Baseline converter (current / v7.2.2) | Candidate converter/TCZ | Hosted build | Native runtime |
|---|---|---|---|---|---|
| Static scalar long constants | PASS | FAIL | PASS | N/A | NOT_RUN |
| Static long array initializer | PASS | FAIL | PASS | N/A | NOT_RUN |
| Instance long fields and arrays | PASS | FAIL | PASS | N/A | NOT_RUN |
| Local long variables | PASS | PASS | PASS | N/A | NOT_RUN |
| Runtime long array writes | PASS | FAIL | PASS | N/A | NOT_RUN |
| Direct long parameter and literal return | PASS | PASS | PASS | N/A | NOT_RUN |
| Long arithmetic | PASS | PASS | PASS | N/A | NOT_RUN |
| Negative and signed-width boundaries | PASS | PASS | PASS | N/A | NOT_RUN |
| 32768, 32769, 65535, 65536 long immediates | PASS | FAIL | PASS | N/A | NOT_RUN |
| 2147483647 through Long.MAX_VALUE and Long.MIN_VALUE | PASS | PASS | PASS | N/A | NOT_RUN |
| Double constants and array controls | PASS | PASS | PASS | N/A | NOT_RUN |
| TCZ class/constant-pool chunk round-trip regression | N/A | N/A | PASS | N/A | N/A |
| macOS ARM64 native build | N/A | N/A | N/A | PASS | NOT_RUN |
| Linux x86_64 native build | N/A | N/A | N/A | PASS | NOT_RUN |
| Windows Win32/I386 native build | N/A | N/A | N/A | PASS | NOT_RUN |

The SDK converter/TCZ regression test covers static `<S>`, instance `<C>`,
runtime array writes, locals, direct parameter and return paths, arithmetic,
double controls, all requested boundaries, and TCZ chunk round-trip bytes. Full
commands, SDK identities, artifact hashes, and log paths are in
`evidence/INDEX.md`.

The manually dispatched canonical workflow also passed Android, iOS, Linux
ARM64, Linux ARM32, and Windows legacy jobs; its Linux ARM32 cross job was
skipped by the workflow. These are build results, not execution of the custom
repro app; no iOS app test was performed.
