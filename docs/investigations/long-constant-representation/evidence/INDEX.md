<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Evidence index

Append compact records here. Full logs, TCZs, and generated classes stay outside
Git in task-specific temporary directories. Paths and hashes below preserve
their provenance; do not duplicate their contents in this file.

## Source and tool identities

- Shared baseline: commit
  `6beef491f28c63aa364d3661dd5c37ccff01fb0d`; tree
  `9ddcd0275dad076260e3a60169ab1da870351252`.
- `origin/master` was fetched from that SHA on 2026-12-02. The root checkout's
  local `master` was `61034a7562e7fa43df076dcc38bcd48128605395` and was left
  untouched.
- v7.2.2: commit `153fd11b03ea7004b08d2f61183650faeaf0bc16`; tree
  `7aea866eb0ec6d76ff6690bc3cdcf45ed65b52c2`.
- Historical issue commit: `abd74a8be83cbbdbd8a00e7356c8df267f7f7cc5`; tree
  `2f81ce35fd07c9ec75d5335094acc651df299f5d`.
- Baseline source SDK version: 7.2.2.0. Host Java/Javac: OpenJDK 17.0.12
  (Zulu). The v7.2.2 historical Gradle build used JDK 11.0.20; its fixture was
  compiled with `javac --release 8` for older converter compatibility.

## M1 — Reference and baseline conversion

- JavaSE reference command:
  `java -cp <fixture-dir>:TotalCrossSDK/dist/totalcross-sdk.jar LongConstantJavaSeReference`.
  Result: PASS; 37 output lines cover all requested values, direct parameter,
  return, arithmetic, and double controls.
- Reference output: `/tmp/totalcross-long-constant-representation-current.cgdBRh/javase-reference.txt`,
  SHA-256 `27f3ae0bf3f5c9b91589464b3685dd91ec0434a9309a5aaca3ae6a61af3a208b`.
- Baseline SDK build: `cd TotalCrossSDK && ./gradlew-agent dist -x test` — PASS,
  31 seconds. Full log:
  `TotalCrossSDK/agent-logs/20261202-044938-dist-full.log`.
- Baseline SDK JAR SHA-256:
  `f4c05468148f39515b48f33425ac5a40f157253fa73ace1427569def45f70496`.
- Bytecode inspection: `javap -c -v` on `LongConstantValues.class` confirmed
  `CONSTANT_Long 32768`, `ldc2_w`, and `lastore`; double controls use
  `CONSTANT_Double`. Output:
  `/tmp/totalcross-long-constant-representation-current.cgdBRh/LongConstantValues.javap.txt`,
  SHA-256 `78e78bd00dd59d4913c531104628fa83ab1192acc41c7c7cdd84f4372bb781be`.
- Baseline converter command:
  `java -cp 'dist/totalcross-sdk.jar:dist/libs/*' tc.Deploy <fixture.jar> -macos /d2`.
  Result: PASS conversion, FAIL representation. Debug output:
  `/tmp/totalcross-long-constant-representation-current.cgdBRh/deploy-debug.log`,
  SHA-256 `14e8445ba0bf2ef02f30c4f56b4dcc81b0b37b208bc4c2503bbd557bcac57eed`.
  It shows `MOV_regD_s18` for 32768, 32769, 65535, 65536 in static and
  instance initializers and runtime long-array writes. The local, direct
  parameter, and literal return use long instructions; `32768.0` uses the
  expected double instruction.
- Baseline TCZ:
  `/tmp/totalcross-long-constant-representation-current.cgdBRh/install/macos/LongConstantRepro.tcz`,
  SHA-256 `6cf14e8c1802737f64d453e934c88a0fdb3df80ce02236355bf780e80522c4ef`.
  TCZ generated, not executed.

## v7.2.2 historical comparison

- `./gradlew-agent` does not exist at this tag. The tag's Gradle build failed
  under host JDK 17 (legacy Groovy initialization), then passed with JDK 11:
  `JAVA_HOME=<Zulu 11> ./gradlew dist -x test --warning-mode=none --console=plain`.
  Log: `/tmp/totalcross-v722-longconst-build-jdk11.log`; result: BUILD SUCCESSFUL
  in 32 seconds.
- Historical SDK JAR SHA-256:
  `52cf7b60a17b9818d038644867df195eaffef37e86552c7ce54a599233e0d43c`.
- v7.2.2 converter command used `tc.Deploy <fixture.jar> macos /d2` because this
  older parser accepts the target without a leading dash. Result: same
  `MOV_regD_s18` failure for 32768–65536. Log:
  `/tmp/totalcross-long-constant-representation-v722.LoEr56/deploy-debug.log`,
  SHA-256 `3686ba412507d8320188abdf405f9775246825da07badeb54cbc4522d11565d4`.
- Historical TCZ:
  `/tmp/totalcross-long-constant-representation-v722.LoEr56/LongConstantRepro.tcz`,
  SHA-256 `2acf2ccbfdda39ace69e65066cb8526b0ce7febbfd5d3fa6d2ab403e33f5a1c6`.

## M2/M3 — Cause and controlled differential

- Source trace: `JavaConstantPool` keeps constant-pool tags 5 and 6 distinct;
  `BC018_ldc` preserves Long/Double type; `Bytecode2TCCode` creates
  `OperandConstant64(type_Long)`; `OperandConstant.defineKind` dropped the type
  for the effective 32768–65536 interval by returning `opr_u16`.
- VM semantic confirmation: `TotalCrossVM/src/tcvm/tcvm.c` implements
  `MOV_regD_s18` by converting the signed immediate to double and implements
  `MOV_regL_s18` as signed int64 load. `MOV_arc_reg64` copies the 64-bit slot.
- Controlled candidate change: typed only long operands in the untyped
  unsigned-16 interval as `opr_s18L`. Fixed converter log:
  `/tmp/totalcross-long-constant-representation-fixed.0eq3fD/deploy-debug.log`,
  SHA-256 `95c4a52d0653d6ffcdc88f1412501796957e72584c70b91a2acad812b0513011`.
  Result: all affected long contexts emit `MOV_regL_s18`; the double-array
  control remains `MOV_regD_s18`.
- Candidate SDK JAR SHA-256:
  `dc79346d660719b13be6953857cee2ac53897ddd42e16d9af4f62e61f481f4f4`.
- Candidate TCZ:
  `/tmp/totalcross-long-constant-representation-fixed.0eq3fD/install/macos/LongConstantReproFixed.tcz`,
  SHA-256 `ca4cf22eb790470ccb24ac90f508577d969c9c54bb029d4db7c49f40d1dfa942`.
  TCZ generated and inspected, not executed.

## M5 — Regression and build validation

- Focused candidate SDK build: `./gradlew-agent dist -x test` — PASS, 18
  seconds. Log: `TotalCrossSDK/agent-logs/20261202-050329-dist-full.log`.
- Focused regression:
  `./gradlew-agent test --tests tc.tools.converter.LongConstantRepresentationConverterTest`
  — PASS (initial run 5 seconds; updated full-boundary assertions rerun passed in
  3 seconds). Latest log:
  `TotalCrossSDK/agent-logs/20261202-051328-test-full.log`.
- Complete SDK suite: `./gradlew-agent test` — PASS, 14 seconds, zero failed
  tasks. Log: `TotalCrossSDK/agent-logs/20261202-050953-test-full.log`. This run
  preceded the final expansion of boundary assertions; the focused test was
  rerun after that test-only edit.
- Copyright headers: `python3 scripts/validate-copyright-headers.sh --files ...`
  — PASS, 12 files, 0 changes.
- Hosted native app runtime: NOT_RUN; no existing non-PR canonical workflow
  executes this fixture.

## Hosted CI and closeout

- Candidate commit `3173939f9560cadbabe8192d38417575eed69986` was pushed to
  `origin/investigation/long-constant-representation`; `git ls-remote` matched
  the local head.
- The canonical `merge.yml` was manually dispatched on the investigation ref
  with `gh workflow run merge.yml --repo TotalCross/totalcross --ref
  investigation/long-constant-representation`. Run
  [46840244680](https://github.com/TotalCross/totalcross/actions/runs/46840244680)
  completed successfully with head `3173939f9560cadbabe8192d38417575eed69986`.
  Required jobs passed: macOS ARM64, Linux x86_64, and Windows Win32/I386.
  Additional Android, iOS build, Linux ARM64, Linux ARM32, and Windows legacy
  jobs passed; Linux ARM32 cross was skipped by the workflow. The full reusable
  build matrix ran because `merge.yml` has no narrowed workflow-dispatch input.
  No PR was created. These jobs did not execute the repro app.
- Issue #465 was read in full. It describes separate field-resolution and
  object/array-state failures, and its body explicitly distinguishes #464's
  long constant corruption. No #465 change was imported.
- The hosted jobs compile platform artifacts; they do not run the custom
  long-constant app. Do not interpret native build success as runtime evidence.
- Final documentation checks: `git diff --check` — PASS;
  `python3 scripts/validate-copyright-headers.sh --files <six investigation
  markdown files>` — PASS, 6 files, 0 changed. No tests were rerun for these
  documentation-only edits.
- Checkpoint completion-state update: `git diff --check` — PASS;
  copyright validation of `PLAN.md` and `CHECKPOINT.md` — PASS, 2 files,
  0 changed.

## PR #584 homologation — hosted native execution

The following records supersede the earlier milestone's NOT_RUN native runtime
status. The standalone long-constant probe was built and run using the baseline
and candidate SDKs on all three requested hosted desktop platforms.

- Clean PR branch: fix/long-constant-representation at
  b7c3b288136577e8140bcd42af402fc2762f2314, tree
  28ce522be4e5da85bc3d1a1f093fc43281eadfc9.
- Shared baseline: source-revision.txt in the baseline artifact records
  6beef491f28c63aa364d3661dd5c37ccff01fb0d. SDK JAR SHA-256:
  970876eb5223c494b5b4a5465fb51a1be9fab4e19cab742b53d4f59301a52f5a.
- Clean PR canonical workflow:
  [run 46931233149](https://github.com/TotalCross/totalcross/actions/runs/46931233149),
  head b7c3b288136577e8140bcd42af402fc2762f2314 — PASS. Required Linux x86_64,
  macOS ARM64, and Windows Win32/I386 build jobs passed.
- Native baseline/candidate workflow:
  [run 46932712066](https://github.com/TotalCross/totalcross/actions/runs/46932712066),
  validation branch head 62d245d65f8e910afcd72d3b6ef94a20cf52b31d — PASS.
- Runtime validation used the isolated PR #585 harness at exact revision
  6d9346288e64deb5315a6302b3461cfba059451d. It changed workflows, runner
  scripts, and a Java test fixture; it did not change native VM implementation
  sources. Validation-only wiring and its Linux app-name fix are not in the
  production PR.
- Candidate SDK JAR used in the native run SHA-256:
  f0cc41e72e405746c8c41279fd6fd85c6515e99f116b9c0d18fcade2e1fd71b1.
  The clean PR workflow SDK JAR SHA-256 is
  97296104b72d3c6d12a7079ed0ba64e7da4f084c5f08c00df13ddd546edf58c4. Both
  JARs contain 2,089 entries; all entry contents match except
  META-INF/MANIFEST.MF. The OperandConstant.class entry matches exactly:
  21ab322507dcfa3c59a2c15d3bbba381d6969b0fec8efbfec03540bbb4359805.
- Each platform baseline used SDK JAR hash
  970876eb5223c494b5b4a5465fb51a1be9fab4e19cab742b53d4f59301a52f5a; each
  candidate used f0cc41e72e405746c8c41279fd6fd85c6515e99f116b9c0d18fcade2e1fd71b1.
  The independent oracle compared 100 output keys per run. Each baseline had
  18 predicted mismatches, including the historical 32768L value
  0x40e0000000000000; every candidate had zero mismatches.

| Platform | Native VM/library SHA-256 | Launcher SHA-256 | Baseline log SHA-256 | Candidate log SHA-256 |
|---|---|---|---|---|
| Linux x86_64 | d4d9bfbe288eb5cf0832c47f2fc26fe096696d3045ce68a327bcde50138442fc | 7800c3f71f94f53009b0f35d6e7880b37cd078ab2cafc2e099290b52b72973b3 | c7efebb3f2aada63446d37f36105c4521bc6cb0a95ace3725a767569e6ff582f | 08903273edddb5e175e1fad282792d47af44d38a551e63766422ba0d46cc04d9 |
| macOS ARM64 | bc697411b5de1ac65ab4f0307a354c9e448c3dddedecbc0fa5244f596c0a1e58 | 1d4073c0a5e56477869e18a1af823433d8ae08ed21d4a6084e8b2e5b1f7aa681 | 2fbf4c567ba156cdc01e23776df939741f437aae6ffd0c19c5c3a519d8ecbae1 | 8b5f02aadb4c3f652fa6efcb614970d5e3fe7a2e61ffd722959948d438041c05 |
| Windows Win32/I386 | 46b7588d719462826e4dad6e0713530ee7355c80d4d1eb5dea895e965a40f439 | df7a5db122466cc0bd2965f69d6142c87b2337a17f8d5c1d77423897af540ba9 | 3527d359dcb8e97b1fb25ecc8da3b7029238971ed1f49901247364d1b82d2bbd | 92511937039d9ec810814a3422eb30d43f6645b39fb023ac38bb9e16e6f06a43 |

Validation JSON SHA-256 values, in platform baseline/candidate order:
- Linux x86_64: a6237bc1eae7ee53521a1f29802bf2f6400388ef2f8ed353d0b7e952ba1b946e;
  89f48348f5a3759c81235a02c5e62b6ff04f1ea8dbff877ee70f535e879079dc.
- macOS ARM64: 5546e19187f72e54d4f1f7af36aab22383eee6c37d3b4511487e7b847b6a86d9;
  e34ed982e39228b420ac5fd771ba9cacaffbd5021d3859b67fa3b066e2dec887.
- Windows Win32/I386: 9c338a363c404330a5f46dbcbc6ca57e6bd581e52ae79845ae974d4a2658c0ce;
  ea6d4a5ca00211a720e6516f22aa0d108acb493cb1613cd53343e7f9b9169545.

The first validation attempt, run 46932344110, failed before Linux native
execution because the Linux harness looked for its default executable name.
The validation-only fix is commit 62d245d65f8e910afcd72d3b6ef94a20cf52b31d.
The corrected run 46932712066 passed all three platforms. The exact GitHub
artifact names use the platform prefix native-startup-linux-runtime,
native-startup-macos-runtime, and native-startup-windows-runtime followed by
the validation head SHA above; artifacts are available from the run URL.
