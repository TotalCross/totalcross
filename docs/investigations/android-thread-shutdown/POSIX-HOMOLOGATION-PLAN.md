<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# POSIX Worker Shutdown Homologation

This plan evaluates PR #583 as an unvalidated cross-platform candidate. It is
separate from the completed Android-only investigation and must not inherit its
validation claims.

## Purpose / Big Picture

Prove safe managed-worker shutdown and data persistence, or document why the
candidate needs changes. Keep production fixes and permanent tests on
`fix/posix-worker-shutdown`; keep analysis, probes, and reports on
`investigation/android-thread-shutdown`. Do not merge, approve, close issue #432,
publish a release, or mark the PR ready for review.

## Working Set and Resume Protocol

- Read `.agent/state/posix-worker-shutdown-homologation.md` first when resuming.
- Read `docs/investigations/android-thread-shutdown/POSIX-FOLLOWUP.md` for the
  candidate's design and required scenarios; read `FINAL-REPORT.md`,
  `FINDINGS.md`, `TEST-MATRIX.md`, and `evidence/INDEX.md` for prior Android
  evidence and current classifications.
- Keep exact commands, source revisions, artifact hashes, CI runs, logs, and
  per-case results in `evidence/posix-homologation-results.json` and
  `evidence/INDEX.md`; do not duplicate raw logs in the plan.
- Production worktree: `/Users/flsobral/.codex/worktrees/posix-worker-shutdown-pr583`.
- Investigation worktree: `/Users/flsobral/.codex/worktrees/android-thread-shutdown`.

## Progress

- [x] (2026-12-02T16:23:23Z) Read PR #583 description and POSIX follow-up;
  fetched both branches and verified the PR head is `e152abe8bd8c0f76d013b7372e1551a8456421ac`.
- [x] Independent review of admission, rooting, contexts, reaper, startup,
  shutdown, partial failures, and Windows scope. No demonstrated production
  defect requiring a candidate fix was found.
- [x] Android API 30 ARM64 runtime and persistence matrix. Ten repeated cycles
  plus baseline passed; worker/concurrent exit, admission race, timeout,
  permission, settings, SQLite, and finalizer evidence is recorded.
- [x] Hosted Linux x86_64 and macOS ARM64 deployed startup/shutdown validators;
  Linux/macOS/Android/ARM32/Windows-I386/iOS canonical compatibility builds.
- [x] Background/foreground passed in a disposable integration of exact PR
  #571/#573 heads; no overlay was added to PR #583.
- [x] Final report recommends `APPROVE_WITH_LIMITATIONS`; records, production
  tests, and workflow trigger are committed/pushed. Both remote refs were
  verified; PR #583 remains open/draft; the emulator was restored and stopped.

## Current Architecture and Scope

The candidate changes `MainWindow.onExit` documentation, POSIX admission and
reaping in `tcthread_c.h`, common worker bookkeeping in `tcthread.c` and
`tcthread.h`, context cleanup, and `startup.c` shutdown ordering. It proposes a
two-second cooperative drain, native reaper joins, and fail-closed process exit
on timeout. The Android-only commit `189bb9bc` and its prior tests are history,
not evidence for this POSIX implementation.

Review worker admission and create/publication races, GC roots, context/VM
lifetime, reaper synchronization, failed pthread operations, partial startup,
reentrancy, embedding/TLS callbacks, loader unload, and cleanup/persistence
ordering. Windows behavior must remain unchanged unless evidence proves a
compatibility defect; no GC redesign or benchmark is in scope.

## Plan of Work

1. **Review and harness:** inspect the full PR diff and call paths; identify
   demonstrated defects; port deterministic lifecycle probes and add permanent
   regression coverage on the PR branch. Confirm default-on and default-off
   builds and safe test failure paths.
2. **Android runtime:** on the local hardware-accelerated ARM64 API 30 emulator,
   exercise ten write/exit cycles, exact bytes, flush/close, committed SQLite
   persistence and integrity, timeout recovery, finalizers/settings, permission
   flows, worker and concurrent exit, rapid/nested starts, admission races, GC
   pressure, and normal restart. Capture exit status and elapsed time.
3. **Hosted desktop runtime:** use GitHub Actions only for Linux x86_64 and
   macOS ARM64 native deployments. Demonstrate cooperative joins complete before
   launcher unload and check timeout status. Reuse the #465 native runtime
   regression infrastructure where applicable; preserve its provenance.
4. **Compatibility:** verify Android, Linux ARM64/ARM32, Windows Win32/I386, and
   iOS compile/link using canonical project paths. Run Windows I386 runtime
   checks through hosted CI where possible; no Windows AMD64 or iOS runtime.
5. **Graphics integration and closeout:** if baseline background/foreground
   remains blocked, make a disposable integration with PRs #571 and #573 and
   document exact revisions without adding their changes to PR #583. Reserve
   the final 15 minutes for result reconciliation, final docs, commit/push, and
   remote ref checks.

## Validation and Acceptance

Classify each case PASS, FAIL, BLOCKED, NOT_RUN, or NOT_APPLICABLE. Approval
requires evidence that no managed worker can access VM code/resources when
destructive cleanup or library unloading occurs; cooperative drain completes
within an explained bound; timeout preserves live worker resources and returns
the documented status; successful shutdown preserves exact file/SQLite/settings
data and runs intended finalizers; cross-platform builds and deployed desktop
behavior match their claims.

Build logs and runtime traces go under `/tmp/posix-worker-shutdown-homologation/`
and are summarized in the evidence JSON. Hosted runs must be tied to exact source
SHAs and artifact identities. Do not repeat the completed original causal
investigation unless a changed candidate invalidates it.

## Risks and Open Questions

- Whether the candidate's thread records and Java thread objects remain GC-rooted
  from admission through native join.
- Whether event/settings/finalizer work is correctly ordered around `onExit`.
- Whether the reaper's completion marker plus final `pthread_join` remains
  bounded on supported POSIX targets, including native TLS destructors.
- Whether custom hosts, JNI callbacks, partial initialization, and repeated
  `startProgram` calls are covered by the process-lifetime state.
- Whether two seconds and timeout status 124 are acceptable policy; do not treat
  the proposed values as approved guarantees.

## Idempotence and Recovery

Fetch both target refs before checkpoints and before final push. Never reset or
force-push either branch. Commit only scoped files in the designated worktree.
Do not stage generated dependencies, build outputs, local logs, or unrelated
worktree content. If a push races with remote updates, fetch and inspect the new
head before retrying. Stop the local emulator at closeout and restore only the
permissions and files changed by these probes.

## Outcomes & Retrospective

The outcome and rationale are in `POSIX-FINAL-REPORT.md`. The candidate passed
the exercised API 30, Linux, macOS, and cross-platform build paths. Recommend
`APPROVE_WITH_LIMITATIONS` because the two-second policy and timeout exit
contract need maintainer acceptance, and Windows runtime, embedded-host unload
scenarios, and pthread fault injection were not exercised.

## Revision Note

Created for PR #583 after fetching the new POSIX implementation. The Android
candidate's prior regression results do not transfer to this candidate.
