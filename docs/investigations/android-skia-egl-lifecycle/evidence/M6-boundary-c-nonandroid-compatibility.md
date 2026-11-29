<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# M6 Boundary C — hosted graphics compatibility checkpoint

## Result

Boundary C is paused at a workflow configuration blocker. All three requested
hosted configurations reached CMake configuration on the exact integration
source revision, but each stopped before compilation or linking. No compiler
or linker failure was observed, and no production source change was made.

The final run was [46210167576](https://github.com/TotalCross/totalcross/actions/runs/46210167576),
using integration revision `3a200e50cb9a2a49e7f95a68377a45cf938433f8` and tree
`8408893fb78fc5f64afef04211aeda61d19228cf`. The run's dependency and bridge
preparation job passed. It prepared Skia `skia-158dc9d7-r8` and generated native
bridges from that source. The exact per-platform job IDs and earlier workflow
attempts are in `M6-boundary-c-workflow-results.json`.

## Failure classification

Linux x86_64, macOS ARM64, and Windows Win32 all stopped at
`AutoFetchZlibNg.cmake:27` with “No zlib-ng release is pinned in deps.yml.”
The hosted prepare artifact contains `zlib-ng-2.1.6-r3` in both its dependency
manifest and pinned `deps.yml`. The temporary workflow assigned empty
`ZLIB_NG_RELEASE_TAG` values from empty repository secrets to the build job and
Linux container. CMake treats a defined-but-empty environment value as an
explicit release override and therefore does not use the repository pin. This
is a temporary validation-workflow configuration failure, not evidence of a
source defect or a failure in master. The canonical workflow only exports
release overrides when they are non-empty.

Run 46209531079 also failed before CMake because its temporary metadata lookup
assumed fields absent from the prepared manifest. Run 46209791266 was cancelled
during preparation before any platform build. Run 46209895492 failed before
compilation due a Python mapping syntax issue and a Windows extraction-path
problem. These runs are preserved separately and are not counted as source
build failures.

## Requested target outcomes

| Configuration | Hosted environment and compiler | Result |
| --- | --- | --- |
| Linux x86_64 Release | `ubuntu-22.04`, canonical `totalcross/linux-amd64:v1.0.7`; GNU 7.5.0 | BLOCKED at CMake configure; no compile/link or binary artifact |
| macOS ARM64 Release | `xcode-27`; AppleClang 21.0.0.21000334, Ninja | BLOCKED at CMake configure; no compile/link or binary artifact |
| Windows Win32/I386 Release | `windows-2022`, VS 2022 generator `-A Win32`; MSVC 19.44.35230.0 | BLOCKED at CMake configure; no compile/link or binary artifact; PE architecture not verified |

The attempted desktop graphics selection was Skia renderer, software graphics
surface, and SDL windowing on each platform. Linux CMake identified x86_64;
macOS identified arm64. Windows used `-A Win32`, but configuration did not
complete and no executable or DLL was produced. The CMake system's `AMD64`
processor line describes its host environment and is not evidence of a Win32
artifact. The desktop configurations do not select GLES; the Android GLES/Skia
callers are not claimed as covered here.

Because CMake failed before generation/build, `skia.cpp`, `gfx_Graphics.c`,
and the selected software backend caller were not compiled. No source translation
unit or changed `initSkia()` caller can be reported as compile/link validated.
There are no resulting runtime artifacts or linker diagnostics. Full configure
and toolchain logs from run 46210167576 are retained in this directory.

## Resume action

The isolated workflow branch is `codex/m6-boundary-c-ci-validation`; its tested
workflow revision is `0bfc9be48345b13f89609f9bf66de7910109348a`. On resume, change
only that temporary workflow: export dependency release tags and repositories
using the canonical non-empty override guard, and pass Docker release variables
only when populated. Then rerun only the three requested hosted configurations
from the same integration revision. Keep the clean integration branch unchanged.
No further workflow was started after the 28-minute experiment cutoff, and
Boundary D has not started.
