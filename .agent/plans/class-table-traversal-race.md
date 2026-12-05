<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Protect loaded-class table traversal

This ExecPlan follows `.agent/PLANS.md` and `AGENTS.md`.

## Purpose / Big Picture

Prevent `htLoadedClasses` rehash from freeing its bucket array while GC walks
that array. Keep the repair limited to this confirmed table-lifetime defect;
issue #432's broader thread and GC work remains out of scope.

## Working Set and Resume Protocol

The implementation is based on current GitHub `master` commit
`df36a9879afee8076347de704de78d58c9dd4fda` in branch
`codex/class-table-lifetime-fix`.

Active files:

- `TotalCrossVM/src/tcvm/tcclass.c`: synchronize loaded-class lookup, insert,
  traversal, and table destruction.
- `TotalCrossVM/src/tcvm/tcclass.h`: declare the GC traversal wrapper.
- `TotalCrossVM/src/tcvm/objectmemorymanager.c`: call the wrapper for static
  root marking.

The diagnosis is in the macOS worker race follow-up at commit
`a2b8ab61a5c134239ade96bc79c7bb6643cd8e7c`; the raw ASan archive is run
47057417569, artifact 15695940766. The existing ASan matrix is
`scripts/validate-posix-shutdown-macos.py` with the matching probe from
`investigation/macos-worker-context-race` at `d29578dc2aaa662d79a2ef11c4eb6e9d4e6fb271`.
Compatibility was tested in a disposable worktree at PR #583's validated head
`011aadfa83a301e9e99229102d9a46c6371a5937` with the candidate patch applied.
Do not change the PR worktree or remote PR ref.

## Progress

- [x] (2026-12-04) Read the ASan free/read stacks and verified current master,
  PR #583 state, all `htLoadedClasses` call sites, and the GC callback.
- [x] (2026-12-04) Finalize the PR/iOS release evidence separately in
  docs-only commit `d639ad098`; PR #583 remains Draft.
- [x] (2026-12-04) Add a dedicated loaded-class table lock for lookup, insert,
  traversal, and teardown; review the callback and lock ordering.
- [x] (2026-12-04) Build and validate PR #583 head plus the candidate in a
  disposable worktree. The matching macOS ARM64 ASan matrix passed 36/36 cases,
  including 30 cooperative S7 attempts, with no ASan report.
- [x] (2026-12-04) Run the focused blocked-worker timeout check: status 124 in
  2.829 seconds, flushed file prefix preserved, SQLite rollback/integrity
  passed, settings remained persisted, and finalizers did not run.
- [x] (2026-12-05) Commit the native-only correction as `e05ffa96` on
  `codex/class-table-lifetime-fix`, based on current master.
- [x] (2026-12-05) Record the focused assessment and 7.3.0 recommendation.

## Current Architecture and Scope

`loadClass` serializes loaders with `classLoaderLock`; it performs `htGetPtr`
and `htPutPtr` on `htLoadedClasses`. `gc2` holds `omm` and calls
`htTraverse(&htLoadedClasses, markClass)` without sharing a lock with rehash.
`htRehash` replaces `items`, relinks entries, and frees the previous bucket
array. The ASan report confirms the GC read and class-loader free race on that
array.

Do not acquire `classLoaderLock` during GC traversal: class loading can allocate
managed objects while holding that lock, and GC already runs under `omm`.
Use a dedicated table lock. The intended order is `classLoaderLock` then table
lock for loader operations, and `omm` then table lock for GC. `markClass` marks
static object graphs and does not load classes. No table-lock holder may call
managed allocation or class loading.

This fix protects table storage and entry links. It does not establish
stop-the-world GC, atomic publication of an in-progress class's static roots,
or safe class-object lifetime during unsupported concurrent shutdown. Keep
those issues in #432.

## Plan of Work

1. Route every active `htLoadedClasses` read, write, traversal, and free through
   the dedicated table lock. Keep the lock around the complete traversal so
   rehash cannot mutate links or free the bucket array during `markClass`.
2. Inspect all lock ordering, callback behavior, error exits, initialization,
   and shutdown. Do not change `Hashtable` ABI or general-purpose behavior.
3. Build the changed native VM and Launcher on macOS ARM64 with the same ASan
   flags used by the existing diagnostic workflow.
4. Run the bounded 30-attempt S7 ASan matrix on PR #583 head plus the
   maintenance commit. Require no class-table ASan report, then require the
   existing POSIX shutdown persistence/timeout checks to pass.
5. Review the diff, provenance headers, focused validation, and compatibility
   evidence. If correctness requires locking across class loading or a broad GC
   protocol, stop and recommend deferral.

## Surprises & Discoveries

- The raw reports identify a READ in `htTraverse` and a concurrent FREE in
  `htRehash`; both point to the same 2,032-byte old bucket array.
- The class-loader lock does not protect the GC walk. The current master and
  PR #583 share identical class-table source.
- The first matrix attempt paired the PR's original probe with a later runner
  whose S1-S5 modes were absent from that probe. Those controls were discarded.
  The matching probe from the diagnostic revision passed all 36 cases with no
  ASan error or signal.

## Decision Log

- Decision: use a table-specific lock rather than `classLoaderLock` or a
  generic `Hashtable` layout change.
  Rationale: avoids the existing `classLoaderLock`/`omm` inversion and confines
  synchronization to the shared loaded-class table.
  Date: 2026-12-04.
- Decision: validate on the exact PR #583 source only in a disposable
  worktree, not by modifying its validated branch or PR ref.
  Rationale: directly tests compatibility while preserving the approved PR
  revision.
  Date: 2026-12-04.

## Validation and Acceptance

- `./gradlew-agent dist -x test --no-daemon --console=plain`: passed.
- Pinned depot-tools bootstrap, macOS ARM64 Release/ASan CMake configure, and
  `tcvm`/`Launcher` build: passed. The sanitizer runtime was staged beside the
  deployed executable; SDK JAR, probe TCZ, VM, and Launcher identities matched.
- Existing `validate-posix-shutdown-macos.py --m1-matrix` on PR #583 head plus
  this candidate: S1-S6 passed, all 30 S7 attempts cooperatively drained, and
  no AddressSanitizer error or class-table use-after-free was reported.
- Existing blocked-worker timeout check: passed. It returned status 124 within
  the 2-second bound, preserved the flushed file prefix, rolled back the SQLite
  transaction with integrity intact, preserved settings across restart, and
  skipped finalizers as expected.
- Focused copyright-header validation and `git diff --check`: passed.
- Logs and the compact identity/result index are under
  `/tmp/codex-class-table-validation/`; see `evidence-index.json`.
- Acceptance: the confirmed `htTraverse`/`htRehash` bucket-array UAF did not
  recur in the bounded ASan matrix; S1-S6, S7, persistence, and timeout checks
  passed without changing their assertions.
- No Android/iOS physical tests, full platform matrix, or release build will
  be repeated. If local dependencies or the supported harness cannot be
  prepared without widening scope, record the blocker and recommend deferral.

## Risks and Open Questions

- The lock serializes class lookups/inserts against GC's full static-root
  traversal. Measure only if evidence shows meaningful class-loading impact;
  normal object allocation and method execution do not take this lock.
- The bounded ASan sample is probabilistic. A clean run lowers concern but
  does not prove all class-table or GC races absent.
- The change is shared across POSIX and Windows mutex macros; macOS is the
  directly affected reproduction. No Windows runtime claim is planned.

## Idempotence and Recovery

Keep the release-review docs branch, PR #583 worktree, and user worktrees
untouched. Build outputs and downloaded artifacts stay in task-specific
`/tmp` paths or ignored build directories. The PR compatibility worktree is
throwaway; do not push or merge it.

## Outcomes & Retrospective

The narrow correction is feasible and maintainable. It confines the new mutex
to the loaded-class table, adds no Java API or `Hashtable` layout change, and
avoids taking `classLoaderLock` from GC. Recommend including this candidate in
7.3.0 after review of the maintenance branch. The fix addresses the confirmed
bucket-array lifetime race only; it does not establish stop-the-world GC,
atomic publication of in-progress static roots, or safe concurrent teardown on
platforms without the POSIX worker drain. Those remain outside this change and
tracked by issue #432.

The ASan sample is bounded and probabilistic, and runtime validation was on
macOS ARM64. No Windows runtime or other-platform shutdown claim is made. PR
#583 remains Draft at its validated head; compatibility was checked against a
disposable PR-head-plus-candidate worktree without modifying its worktree or
remote ref.

## Revision Note

Initial plan records the confirmed ASan race and confines work to synchronizing
the loaded-class table without redesigning GC or worker lifecycle.
