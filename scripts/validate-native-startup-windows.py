#!/usr/bin/env python3
# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Deploy and run the native Windows Win32 field-array smoke on CI."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys


APP_NAME = "LinuxStartupProbe"
REQUIRED_MARKERS = ("TC_FIELD_ARRAY_PASS", "TC_STARTUP_COMPLETE")
EXPECTED_FAILURE = (
    "TC_STARTUP_FAILURE=java.lang.IllegalStateException:"
    "field array mismatch: forced failure propagation control"
)


def fail(message):
    raise RuntimeError(message)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_i386_pe(path, description):
    with Path(path).open("rb") as stream:
        if stream.read(2) != b"MZ":
            fail("%s is not a PE executable" % description)
        stream.seek(0x3C)
        offset_bytes = stream.read(4)
        if len(offset_bytes) != 4:
            fail("%s has a truncated DOS header" % description)
        pe_offset = struct.unpack("<I", offset_bytes)[0]
        stream.seek(pe_offset)
        if stream.read(4) != b"PE\0\0":
            fail("%s has no PE signature" % description)
        machine_bytes = stream.read(2)
        stream.seek(pe_offset + 24)
        magic_bytes = stream.read(2)
    if len(machine_bytes) != 2 or len(magic_bytes) != 2:
        fail("%s has a truncated PE header" % description)
    machine = struct.unpack("<H", machine_bytes)[0]
    optional_magic = struct.unpack("<H", magic_bytes)[0]
    if machine != 0x014C or optional_magic != 0x010B:
        fail("%s must be PE32 I386 (machine=0x%04X magic=0x%04X)"
             % (description, machine, optional_magic))
    return {"machine": "I386", "machineValue": "0x%04X" % machine,
            "optionalHeader": "PE32", "optionalHeaderValue": "0x%04X" % optional_magic}


def run_logged(command, cwd, environment, log_path, timeout=900):
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("w", encoding="utf-8") as log:
        log.write("$ " + " ".join(map(str, command)) + "\n")
        log.flush()
        process = subprocess.run(
            list(map(str, command)),
            cwd=str(cwd),
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            check=False,
        )
    if process.returncode != 0:
        fail("command exited with code %s; see %s" % (process.returncode, log_path))


def find_one(root, pattern, description):
    matches = list(Path(root).resolve().rglob(pattern))
    if len(matches) != 1:
        fail("expected one %s, found %s" % (description, len(matches)))
    return matches[0]


def sdk_home(root):
    jar = find_one(root, "totalcross-sdk.jar", "SDK jar")
    candidate = jar.parent.parent
    if not (candidate / "etc").is_dir():
        fail("SDK artifact has no dist/totalcross-sdk.jar and etc/ layout")
    return candidate


def main():
    global APP_NAME
    parser = argparse.ArgumentParser()
    parser.add_argument("--sdk-root", required=True)
    parser.add_argument("--native-root", required=True)
    parser.add_argument("--java-source", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--long-constant-probe", action="store_true",
                        help="Deploy the independent long-constant regression instead of the field-array probe")
    args = parser.parse_args()
    if args.long_constant_probe:
        APP_NAME = "LongConstantNativeProbe"

    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    sdk = sdk_home(args.sdk_root)
    native_vm = find_one(args.native_root, "tcvm.dll", "Windows VM")
    native_launcher = find_one(args.native_root, "Launcher.exe", "Windows launcher")
    pe_identities = {
        "nativeVm": verify_i386_pe(native_vm, "canonical Windows VM"),
        "nativeLauncher": verify_i386_pe(native_launcher, "canonical Windows launcher"),
    }
    runtime_destination = sdk / "dist/vm/win32/tcvm.dll"
    launcher_destination = sdk / "etc/launchers/win32/Launcher.exe"
    runtime_destination.parent.mkdir(parents=True, exist_ok=True)
    launcher_destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(native_vm, runtime_destination)
    shutil.copy2(native_launcher, launcher_destination)

    java_source = Path(args.java_source).resolve()
    if not java_source.is_file():
        fail("Java startup probe source does not exist: " + str(java_source))
    classes = output / "classes"
    classes.mkdir()
    sdk_jar = sdk / "dist/totalcross-sdk.jar"
    classpath = str(sdk_jar) + os.pathsep + str(sdk / "dist/libs/*")
    environment = os.environ.copy()
    environment["TOTALCROSS3_HOME"] = str(sdk)
    run_logged(
        ["javac", "--release", "8", "-cp", classpath, "-d", classes, java_source],
        output,
        environment,
        output / "compile.log",
    )
    app_jar = output / (APP_NAME + ".jar")
    run_logged(["jar", "cf", app_jar, "-C", classes, "."], output,
               environment, output / "jar.log")

    deployed = output / "deployed"
    run_logged(
        ["java", "-cp", classpath, "tc.Deploy", app_jar, "-win32", "/p", "/n",
         APP_NAME, "/o", str(deployed) + os.sep],
        output,
        environment,
        output / "deploy.log",
        timeout=1800,
    )
    executable = find_one(deployed, APP_NAME + ".exe", "deployed probe executable")
    pe_identities["deployedProbe"] = verify_i386_pe(executable, "deployed Windows probe")
    install = executable.parent
    deployed_vm = find_one(install, "tcvm.dll", "deployed Windows VM")
    if sha256(deployed_vm).lower() != sha256(native_vm).lower():
        fail("deployed Windows VM differs from the canonical build artifact")
    pe_identities["deployedVm"] = verify_i386_pe(deployed_vm, "deployed Windows VM")

    log_path = output / "normal.log"
    marker_file = install / ("tc-long-constant-runtime-pass.txt" if args.long_constant_probe
                             else "tc-field-array-pass.txt")
    if marker_file.exists():
        marker_file.unlink()
    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.run(
            [str(executable)],
            cwd=str(install),
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=120,
            check=False,
        )
    text = log_path.read_text(encoding="utf-8", errors="replace")
    if process.returncode != 0:
        fail("Windows probe exited with code %s; see %s" % (process.returncode, log_path))
    if re.search(r"buffer overflow detected|SIGABRT|SIGSEGV|access violation", text, re.I):
        fail("Windows probe emitted a native failure diagnostic; see %s" % log_path)
    if not marker_file.is_file():
        fail("Windows probe did not create the field-array completion marker")
    marker_text = marker_file.read_text(encoding="utf-8", errors="replace")
    required_markers = (("TC_LONG_CONSTANT_PROBE_COMPLETE",)
                        if args.long_constant_probe else REQUIRED_MARKERS)
    for marker in required_markers:
        if marker not in marker_text:
            fail("Windows probe marker file is missing %s" % marker)

    failure_exit_code = None
    if not args.long_constant_probe:
        failure_trigger = install / "tc-field-array-force-failure.txt"
        failure_trigger.write_text("force failure propagation check\n", encoding="utf-8")
        marker_file.unlink()
        failure_log = output / "failure-control.log"
        try:
            with failure_log.open("w", encoding="utf-8") as log:
                failure_process = subprocess.run(
                    [str(executable)],
                    cwd=str(install),
                    env=environment,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=120,
                    check=False,
                )
        finally:
            if failure_trigger.exists():
                failure_trigger.unlink()
        failure_text = failure_log.read_text(encoding="utf-8", errors="replace")
        if failure_process.returncode == 0 or EXPECTED_FAILURE not in failure_text:
            fail("forced Windows assertion did not propagate as a failure; see %s" % failure_log)
        if "TC_STARTUP_COMPLETE" in failure_text or marker_file.exists():
            fail("forced Windows assertion emitted a completion marker")
        if re.search(r"buffer overflow detected|SIGABRT|SIGSEGV|access violation", failure_text, re.I):
            fail("forced Windows assertion emitted a native failure diagnostic")
        failure_exit_code = failure_process.returncode
    summary = {
        "status": "passed",
        "architecture": "Win32/I386",
        "nativeVmSha256": sha256(native_vm),
        "deployedVmSha256": sha256(deployed_vm),
        "nativeLauncherSha256": sha256(native_launcher),
        "peIdentities": pe_identities,
        "exitCode": process.returncode,
        "failureControlExitCode": failure_exit_code,
        "log": str(log_path),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"status": "passed", "architecture": summary["architecture"]}, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as failure:
        print("native Windows startup validation failed: " + str(failure), file=sys.stderr)
        sys.exit(1)
