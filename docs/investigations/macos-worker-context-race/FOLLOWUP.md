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
