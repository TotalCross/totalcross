<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Bounded hosted follow-up

The prior A control had only one S7 observation, so its absence of a native
fault cannot establish a POSIX regression. Compare exact A and B product
revisions with the same unchanged Java probe, one S6 observation and 100 S7
attempts per Release run. S1–S5 remain once each; A's new shutdown contract
is not asserted. Count native failures before worker readiness separately
from expected old shutdown behavior and post-shutdown failures.

Run a third independent B build with optimized symbols and five bounded LLDB
replays. The runner now uses LLDB batch crash commands and distinguishes
normal exit from inconclusive debugger output. No native stack is claimed
until a real stop reason and corresponding diagnostic evidence are observed.

The three investigation-only push workflows have separate artifact scopes
and fire only when their own caller file changes on this branch. This is a
one-time trigger because the connected API has no workflow-dispatch action.
Canonical build configuration and product revisions remain unchanged.
Do not interpret a successful observational workflow as proof of no crash;
inspect all process observations. ASan is deferred pending these results.
No changes to master, PR #583, or PR #587 are included.

## First follow-up dispatch and correction

All three initial push-triggered runs (47049665470, 47049665510,
47049665468) passed harness validation but failed copyright validation at
checkout: the canonical build used the investigation push's before SHA
against the pinned historical A/B checkout. No native build or runtime ran.

This branch-only change validates the actual investigation push in each
caller, and validates the exact pinned source revision with the existing
manual-build validation scope. The ordinary canonical push and PR paths
are unchanged. The pinned product source trees remain unchanged. No check
is disabled. The three caller file edits trigger one replacement series.

## Matched follow-up results

All three replacement workflows completed. Their green status means
observations were collected, not that every subprocess succeeded.
Downloaded all three runtime archives and verified their SHA-256 digests
against GitHub Actions. SDK and VM provenance agree with the exact clean
A/B source revisions; deployed VM hashes match the source artifacts.

| Run | Artifact | ZIP SHA-256 | S7 outcome |
|---|---|---|---|
| [A 47051926788](https://github.com/TotalCross/totalcross/actions/runs/47051926788) | 15693177934 | b17d5638faa10d97636584f09481b0e38fa0615f9b6d1b273f789aadef6bb104 | 95 exit 0 (observational), 1 exit -10, 4 watchdog timeouts |
| [B 47051926702](https://github.com/TotalCross/totalcross/actions/runs/47051926702) | 15692464561 | 7c9d07e7b09673d6ee68735e98bef65958fd2bb2eb6c8614ecbe6e3509ca21f6 | 99 cooperative passes, 1 exit -11 |
| [LLDB B 47051926681](https://github.com/TotalCross/totalcross/actions/runs/47051926681) | 15693866781 | b4a4562fa64c1f7b9258dc33dee920340c4f5a627bf42b99740f406b44724713 | One normal S7 observation; LLDB: 4 normal exits, 1 timeout, no captured fault |

A and B passed S1-S5; A S6 was observational, B S6 passed. A and B
Release SDK, launcher and VM SHA-256 identities match the previous M1
runs in evidence/INDEX.md. The symbolized B VM SHA-256 is
6ba9592c9dbd2be3470e8cf5d652b803d56db581352083e9e9914459410345ce;
launcher e02c2a5093bcf794ec5b4d67194681f6fca1c95bb597fff25e90a4f2557072b9.

- A S7 attempt 39: exit -10, 1.228 s, path and startup markers only.
- B S7 attempt 19: exit -11, 1.056 s, same marker boundary.
- Both failed archives contain the 17-byte worker file and 8192-byte
  SQLite file. Neither retains a native crash report.
- A timeouts: attempts 26, 60, 75, 77. All reached the worker-ready
  barrier, requested shutdown, accepted another thread in onExit and
  logged worker release. None logged worker completion or finalization.
  All retained 17-byte files. A exit 0 does not prove persistence.
- LLDB attempt 1 exceeded the debugger watchdog before the startup marker.
  Attempts 2-5 reached cooperative completion and exited 0. No fault
  address or backtrace was obtained.

## Interpretation and recommendation

A pre-shutdown native fault in this reproducer is demonstrably
PRE_EXISTING. A and B differ in fault signal; a shared root cause is not
established. These results disprove the claim that the POSIX change is
necessary for this class of fault, but cannot exclude an independent
candidate regression or establish equivalent fault probabilities.

The matched sample supports a distinct benefit of the POSIX shutdown
contract (99 validated cooperative S7 completions versus baseline
observations with four shutdown watchdog timeouts); it is not evidence
that the pre-readiness crash has been fixed. Keep #432 open and distinguish
this unresolved defect from the causally validated Android I05 fix.

Do not mark #583 or #587 ready or merge without a maintainer release
decision. If accepting the residual risk, retain an explicit record of
baseline and candidate failures, preserve strict runtime checks, and
track the native cause separately. A bounded ASan follow-up is the next
diagnostic option; no production fix is justified yet.

## Maintainer disposition and final diagnostic round

The maintainer accepted the residual pre-existing crash risk and documented
POSIX two-second fail-closed timeout limitations for release planning.
This is not a claim of complete homologation or a waiver of unrelated
regressions. Preserve strict test results and keep #432 open.

Run a final bounded A/B AddressSanitizer comparison on hosted macOS ARM64,
30 S7 attempts per pinned revision plus S1–S6 controls. Build optimized
Release with symbols, frame pointers and ASan in both VM and Launcher;
retain matching runtime library, linkage, dSYMs and raw reports. These are
non-release diagnostic artifacts. No product source, canonical production
workflow, or component branch is changed. A lack of ASan findings cannot
prove the race absent; ASan may alter scheduling and cannot detect all
custom allocator/GC errors. Review results before selecting any correction.
