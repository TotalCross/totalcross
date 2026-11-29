<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# M6 Boundary C — hosted graphics compatibility checkpoint

## Current disposition

Boundary C is closed as INCOMPLETE after one corrected hosted workflow run and
one focused Linux/Win32 follow-up. The clean
integration branch was built from commit
`3a200e50cb9a2a49e7f95a68377a45cf938433f8`, tree
`8408893fb78fc5f64afef04211aeda61d19228cf`. The workflow commit was
`739209aa00042c5524c761f3e454e8f4d25d849a`; its run is
[46221527311](https://github.com/TotalCross/totalcross/actions/runs/46221527311).

macOS ARM64 compilation, linking, and architecture/hash verification passed.
Windows compilation and linking passed; binary architecture verification is
blocked. Linux x86_64 compilation and linking are blocked before source
compilation. Desktop GLES is not applicable to the selected software
configurations. No integration source was changed, and no complete desktop
compatibility claim is made.

## Workflow correction and preflight

The isolated workflow branch is `codex/m6-boundary-c-ci-validation` at
`739209aa00042c5524c761f3e454e8f4d25d849a`. It now mirrors the canonical
`build.yml` non-empty dependency override export for each build-stage dependency.
Docker environment arguments include release/repository overrides only when
populated; credential forwarding remains unchanged. The Linux build also uses
the canonical `ccache-linux-amd64` key pattern.

Preflight passed before dispatch: YAML parsing, eight Bash scripts including
the nested container command, embedded Python syntax, Windows command/path
review, source revision/tree assertions, and artifact/manifest extraction.
Unset override simulations exported and forwarded nothing; non-empty
simulations propagated all ten tag/repository values. A dry run of
`prepare-native-dependencies.sh` showed the repository pins remain effective:
`zlib-ng-2.1.6-r3` and `skia-158dc9d7-r8`, while synthetic non-empty values were
honored. No native desktop build was run locally.

The corrected run reused dependency artifact 15289146736 and native bridge
artifact 15289626047 from run 46210167576. The previous run's preparation had
verified the same integration source revision/tree. The dependency tar hash,
bridge artifact digest, and prepared manifest details are recorded in
`M6-boundary-c-workflow-results.json`.

## Corrected run results

| Configuration | Job | Runner/toolchain | Result |
| --- | --- | --- | --- |
| Linux x86_64 Release | `141217084141` | ubuntu-22.04; canonical Docker image; CMake 3.25.2; GNU 7.5.0 | BLOCKED before compilation |
| macOS ARM64 Release | `141217084166` | xcode-27 / macos27 arm64; Xcode 27.1; AppleClang 21.0.0.21000334; CMake 4.5.1; Ninja 1.13.2 | PASS |
| Windows Win32/I386 Release | `141217083919` | windows-2022; VS 2022; CMake 3.31.6; MSVC 19.44.35230.0 | BLOCKED at post-build architecture validation |

Each runner passed exact source commit/tree assertions. All selected CMake
configurations requested Skia, software surfaces, SDL, and Release; the
successful macOS configure log records `GLES=OFF, Software=ON`. Desktop GLES
coverage is not applicable to these configurations.

Linux CMake configuration completed with x86_64, Skia, software, and SDL
selection. Its first Ninja build target failed in `build-identity.py` because
the container could use neither a Git worktree nor a `build-provenance.json`.
The failure occurred before compiling `skia.cpp` or `gfx_Graphics.c`. This is a
workflow setup issue, not a source compilation result.

macOS compiled `TotalCrossVM/src/nm/ui/skia/skia.cpp` and
`TotalCrossVM/src/nm/ui/gfx_Graphics.c`, then linked `Launcher` and
`libtcvm.dylib`. Both outputs were identified as Mach-O arm64. Their byte sizes
and SHA-256 values are in the machine-readable results. The uploaded GitHub
artifact retains build identities, CMake cache, and logs, but did not include
the raw executable/library files; the runner has expired. The hashes and
architecture evidence remain preserved, and this target will not be rebuilt in
this interval.

Windows configured with `-A Win32`. MSBuild logs show both modified
translation units, links to `Launcher.exe` and `tcvm.dll`, `Build succeeded`,
and zero errors. The compiler tools were `HostX64\x86` and the link command
used `/MACHINE:X86`. The job nevertheless exited 1 after its final cache-size
check. It also reported that `validation-artifacts` already existed because an
earlier step had created it. The cache-check output was redirected to `NUL`,
and the failed job did not produce a build identity or upload `CMakeCache.txt`
or PE files. Therefore the required `CMAKE_SIZEOF_VOID_P=4` and PE machine
`0x014c` assertions are unverified; Windows is not a passing architecture
validation.

## Failure classification and limitations

The first run, 46210167576, was blocked on all platforms by empty release-tag
environment overrides masking the zlib-ng pin. The corrected workflow removed
that defect and reused the verified prepared artifacts.

In run 46221527311, Linux was a workflow build-provenance blocker; Windows was
a post-build validation-wrapper failure after compilation/linking; neither
produced a source compile or linker error. macOS passed. This one run did not
preserve raw binary files in its uploads, even though macOS output identities
and SHA-256 values were validated and retained. No follow-up run is authorized
by this interval; no target is rebuilt and no repair loop is started.

## Evidence

Per-job IDs, statuses, source identity, dependency versions and hashes, output
identities, artifact IDs/digests, and classifications are in
`M6-boundary-c-workflow-results.json`. The corrected-run logs and source
identity files are `M6-boundary-c-run-46221527311-*` in this evidence
folder. The macOS `build-identities.json` records both validated ARM64 outputs.
The Linux and Windows GitHub artifacts retain their diagnostic logs for the
artifact retention period.

## Final disposition

Boundary C is closed as INCOMPLETE. Do not repair or dispatch the temporary
workflow again. Preserve the successful macOS evidence and keep the clean
integration branch unchanged. Boundary D is authorized and covers review and
documentation only.

## Focused provenance follow-up — run 46226270443

The only follow-up run used temporary workflow commit
`a1846636937d7ad13e2952f6831ab256d10377fb` and targeted Linux x86_64 Release
and Windows Win32/I386 Release only. It reused dependency artifact
15289146736 (digest
`sha256:1f3b8c9ab1d0330e1c9fe9d46c5d8bb0cb71517abeb176cbad549b152e55a001`)
and bridge artifact 15289626047 (digest
`sha256:6bc9487eff617cc72365fae611707e0c69a901d046a09dd39f607211ad417452`);
both remained unexpired.

Package job 141231929817 verified the clean integration commit/tree and passed
compatibility validation. Its source-provenance step then failed at the
clean-source assertion after the inline Python imported
`compatibility_contract`. A Python bytecode-cache side effect is a plausible
explanation, but CI did not identify an offending path; this remains a
hypothesis rather than a confirmed file-level finding. The workflow stopped
before writing `build-provenance.json` or packing source. The Linux and Windows
build jobs were skipped. There was no
compilation, linking, architecture validation, or final-run artifact upload.
This is a workflow setup failure, not a production compile/link regression.

Preflight on the temporary workflow passed YAML parsing, outer and nested Bash
syntax, all embedded Python syntax, source and tree assertions, both empty and
populated dependency override checks, PE parser fixtures (I386 PE32 accepted;
AMD64, PE32+, and malformed signatures rejected), compiler-config pointer-size
patterns, artifact path checks, `git diff --check`, and header validation.
Windows command paths and idempotent directory creation were reviewed.

The retained package log is
`M6-boundary-c-run-46226270443-package-source.log.gz` (9,777 bytes,
SHA-256 `9331ac3f16243c86cce2120688a6415a7cff94ce8f10776578aaa2f0086ef607`;
decompressed log SHA-256
`f4d766beb1373275df9ff22de09cc214b952741f35b896bbb123f97635df5223`).
The machine-readable outcome is `M6-boundary-c-run-46226270443.json`. Boundary C
is closed as INCOMPLETE due to the temporary workflow blockers. Do not repair
or dispatch the temporary workflow again. Boundary D documentation is
complete; no additional experiment is authorized by this checkpoint.
