<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Test matrix

Status codes: PASS, FAIL, BLOCKED, NOT_RUN, NOT_APPLICABLE.
Native columns describe semantic results from the independent oracle:
baseline means uncorrected SDK; candidate means PR #584 SDK.

| Scenario | JavaSE | Baseline converter | Candidate converter/TCZ | Baseline native | Candidate native |
|---|---|---|---|---|---|
| Static scalar long field | PASS | FAIL | PASS | FAIL | PASS |
| Static long array initializer | PASS | FAIL | PASS | FAIL | PASS |
| Instance scalar and long array initialization | PASS | FAIL | PASS | FAIL | PASS |
| Runtime long array writes | PASS | FAIL | PASS | FAIL | PASS |
| Affected values passed from long arrays through method parameters | PASS | FAIL (array value already corrupted) | PASS | FAIL | PASS |
| Direct long parameter with 32768L | PASS | PASS | PASS | PASS | PASS |
| Literal long return with 32768L | PASS | PASS | PASS | PASS | PASS |
| Local long value | PASS | PASS | PASS | PASS | PASS |
| Long arithmetic above 2^53 | PASS | PASS | PASS | PASS | PASS |
| Long values 32768 through 65536 | PASS | FAIL | PASS | FAIL | PASS |
| 65537 and adjacent positive controls | PASS | PASS | PASS | PASS | PASS |
| Negative and signed-width boundaries | PASS | PASS | PASS | PASS | PASS |
| 32-bit integer boundaries | PASS | PASS | PASS | PASS | PASS |
| Long.MIN_VALUE, Long.MAX_VALUE, and values around 2^53 | PASS | PASS | PASS | PASS | PASS |
| int[] and double[] controls | PASS | PASS | PASS | PASS | PASS |
| TCZ class/constant-pool chunk round-trip | N/A | N/A | PASS | N/A | N/A |

## Hosted platform jobs

| Platform | Baseline deployed probe | Candidate deployed probe | Native build |
|---|---|---|---|
| Linux x86_64 | FAIL: defect reproduced | PASS: 100/100 exact | PASS |
| macOS ARM64 | FAIL: defect reproduced | PASS: 100/100 exact | PASS |
| Windows Win32/I386 | FAIL: defect reproduced | PASS: 100/100 exact | PASS |

The native probe compares 100 values against Python integer expectations.
Baseline mismatches are accepted only when they equal the predicted double-bit
reinterpretation in an affected long context; the baseline must include the
historical 32768L pattern. Candidate runs require exact values and zero
mismatches. Run 46932712066 and artifact hashes are indexed in evidence/INDEX.md.

The clean PR SDK focused test, complete SDK test suite, and distribution build
passed on head b7c3b288136577e8140bcd42af402fc2762f2314. The canonical
merge.yml run 46931233149 passed its required macOS ARM64, Linux x86_64, and
Windows Win32/I386 build jobs. Its Linux ARM32 cross job was workflow-skipped.
