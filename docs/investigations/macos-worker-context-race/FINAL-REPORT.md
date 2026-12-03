<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# macOS ARM64 Worker Context Crash Investigation — Final Report

**Status: Investigation checkpoint delivered; native cause unresolved.**

## Scope and Identity

The comparison used exact product revisions: A `6beef491f28c63aa364d3661dd5c37ccff01fb0d`,
B `e152abe8bd8c0f76d013b7372e1551a8456421ac`, and C
`b492090f23d7755f9a92b9268207ed6c591dd284`. SDK, VM, and Launcher hashes are
recorded in `evidence/INDEX.md`. All native execution was on hosted macOS ARM64.

## Failure Classification

| Observation | Matched result | Classification |
|---|---|---|
| A historical admission failure with missing markers | Not reproduced by the one-attempt A observation | Cause unknown; A has no B/C admission or drain contract |
| B historical concurrent-exit status `-10` | B S6 passed 30/30; B S7 failed once in 30 at attempt 26 with `-11` before `TC_WORKER_READY` | S7 fault reproduced before shutdown was requested; no native stack |
| C historical concurrent-exit status `-11` | C S6 passed 30/30; C S7 failed once in 30 at attempt 19 with `-11` before `TC_WORKER_READY` | Historical S6 failure not repeated; separate pre-readiness S7 fault reproduced |

A passed S1-S5. B and C passed S1-S5 and all 30 S6 attempts; each had 29/30
passing S7 attempts. The optimized symbol run of B passed S1-S7, 30 attempts
each for S6 and S7.

## Native Evidence and Cause

The single LLDB replay in run
[47046464198](https://github.com/TotalCross/totalcross/actions/runs/47046464198)
completed the worker-ready, shutdown, write-complete, and finalizer markers and
exited normally. It produced no process stop reason, fault address, thread
backtrace, or register dump. The VM and Launcher UUIDs matched their dSYMs.
This replay did not reproduce the intermittent fault and does not prove it is
absent.

The first LLDB JSON label was a parser false positive: it matched SIGBUS and
SIGSEGV in LLDB's signal-configuration table. The harness now requires an
actual process stop reason and the manual route requests five bounded replays.
The corrected five-replay route has not yet run on hosted macOS.

The failures occur before `TC_WORKER_READY` and before the probe requests exit.
The POSIX lifecycle files changed from A to B and are identical between B and
C, so that change remains a candidate area. No causal ordering or native
faulting location was captured. No production change is justified.

## Recommendations

- **PR #583:** its historical instrumented pass uses a different product
  revision and does not establish that the uninstrumented change is safe. Run
  the same hosted Release matrix on the exact PR head before treating it as a
  fix.
- **PR #587:** the exact integrated C revision reproduced a pre-readiness S7
  native failure. Do not treat it as cleared by the earlier S6 pass or the
  symbolized B run; retain the issue for follow-up and rerun after diagnosis.
- **TotalCross 7.3.0:** do not claim this race is fixed from the current
  evidence. Require a diagnosed correction with a matched failure/pass run, or
  an explicit release decision that accepts the unresolved risk.
- **Follow-up:** open a maintainer issue with the run IDs and evidence index,
  then run the corrected five-attempt LLDB path on hosted macOS ARM64. Keep any
  product correction in a separate change and preserve exact A/B/C provenance.

No PR, issue, release, or master branch was changed by this investigation.

## Validation and Limits

Passed locally: `git diff --check`; Python compilation of
`scripts/validate-posix-shutdown-macos.py`; three focused LLDB stop-reason
classification cases (including the original false-positive log); workflow YAML
parsing; and focused copyright validation for all changed files. Hosted run
47046464198 passed the symbolized B build, dSYM UUID checks, and S1-S7 runtime
matrix.

The corrected five-replay LLDB route, AddressSanitizer, and a production fix
were not run: the first is a required follow-up after the single replay did not
reproduce the crash; the latter two require a causal native fault to target.
Full logs and artifacts are retained outside Git under
`/tmp/macos-worker-context-race/`.
