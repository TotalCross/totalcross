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
