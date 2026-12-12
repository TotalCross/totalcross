#!/usr/bin/env python3
# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Deploy and run the native Linux POSIX shutdown matrix on a hosted runner."""

import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time


APP_NAME = "PosixShutdownProbe"
REQUIRED_STARTUP_MARKERS = (
    "TC_STARTUP_MARKER",
    "TC_STARTUP_COMPLETE",
    "TC_WORKER_READY",
    "TC_ON_EXIT_RELEASE_SENT",
    "TC_WORKER_RELEASE_OBSERVED",
    "TC_WORKER_WRITE_COMPLETE",
    "TC_ON_EXIT_ADMISSION_REJECTED",
    "TC_FINALIZER_RAN",
)
REQUIRED_CONTROL_MARKERS = (
    "TC_FILE_CONTROL_PASS",
    "TC_SQLITE_CONTROL_PASS integrity_check=ok",
    "TC_JPEG_CONTROL_PASS width=8 height=8",
)
WORKER_PREFIX = b"TC_WORKER_PREFIX\n"
WORKER_DATA = WORKER_PREFIX + bytes((index * 17 + 3) & 0xff for index in range(65536))
PERSISTED_VALUE = "worker-shutdown-committed"


def fail(message):
    raise RuntimeError(message)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def native_directory(root):
    root = Path(root).resolve()
    matches = [path.parent for path in root.rglob("libtcvm.so")
               if (path.parent / "Launcher").is_file()]
    if len(matches) != 1:
        fail("expected one Linux native artifact directory with libtcvm.so and Launcher")
    return matches[0]


def prepare_install(args):
    sys.path.insert(0, str(Path(args.investigation_root).resolve() / "tools"))
    harness = importlib.import_module("functional_validation_730")
    harness.STARTUP_SOURCE = Path(args.java_source).resolve()
    harness.APP_NAMES["startup"] = APP_NAME
    prepared = Path(args.output).resolve() / "prepared"
    namespace = argparse.Namespace(
        kind="startup",
        sdk_root=Path(args.sdk_root).resolve(),
        package=None,
        native_dir=native_directory(args.native_root),
        out=prepared,
    )
    harness.build_probe(namespace)

    install = prepared / "deployed/install/linux"
    executable = install / APP_NAME
    library = install / "libtcvm.so"
    if not executable.is_file() or not library.is_file():
        fail("deployment must include the executable and its native libtcvm.so")
    native_lib = namespace.native_dir / "libtcvm.so"
    if sha256(library) != sha256(native_lib):
        fail("deployed Linux VM does not match the canonical build artifact")
    shutil.copy2(args.jpeg_fixture, install / "comparison-control.jpg")
    return install, executable, native_lib, namespace.native_dir / "Launcher"


def copy_install(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination)
    return destination


def verify_worker_persistence(install, expected_file=WORKER_DATA,
                              expected_state=PERSISTED_VALUE):
    install = Path(install)
    payload = (install / "native-worker-write.bin").read_bytes()
    if payload != expected_file:
        fail("managed worker file differs from the exact expected bytes")
    database_path = install / "native-worker.sqlite"
    with sqlite3.connect(database_path) as database:
        integrity = database.execute("pragma integrity_check").fetchone()[0]
        row = database.execute(
            "select state from shutdown_probe where id=1").fetchone()
    if integrity != "ok" or row != (expected_state,):
        fail("worker SQLite persistence mismatch: integrity=%r row=%r" % (integrity, row))


def launch(install, log_path, timeout=30):
    environment = os.environ.copy()
    environment["LD_LIBRARY_PATH"] = str(install)
    environment.pop("LD_PRELOAD", None)
    with Path(log_path).open("w", encoding="utf-8") as log:
        started = time.monotonic()
        process = subprocess.run(
            ["xvfb-run", "-a", "env", str(Path(install) / APP_NAME)],
            cwd=str(install),
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
            check=False,
        )
    return process, time.monotonic() - started


def scenario_installations(base, executable, output):
    temporary_root = Path(tempfile.mkdtemp(prefix="tc", dir="/tmp"))
    short_install = copy_install(base, temporary_root / "s" / "i")

    long_install = temporary_root / "long"
    long_install.mkdir()
    index = 0
    while len(str(long_install / "install" / executable.name)) <= 200:
        component = "segment_%02d_" % index + ("x" * 20)
        long_install = long_install / component
        long_install.mkdir()
        index += 1
    long_install = copy_install(base, long_install / "install")

    alias_parent = Path(output).resolve() / "paths/symlink"
    alias_parent.mkdir(parents=True, exist_ok=True)
    symlink_install = alias_parent / "install"
    symlink_install.symlink_to(base, target_is_directory=True)

    cases = [
        ("normal-path", base, False),
        ("short-path", short_install, False),
        ("bounded-long-path", long_install, False),
        ("symlink", symlink_install, False),
        ("relative-path", base, True),
    ]
    for name, install, relative in cases:
        launch_path = "./" + executable.name if relative else install / executable.name
        path_length = len(str(launch_path if relative else install / executable.name))
        if name == "short-path" and path_length >= 80:
            fail("short executable path exceeded 79 bytes")
        if name == "bounded-long-path" and not 200 < path_length < 238:
            fail("bounded long executable path must remain between 201 and 237 bytes")
        if path_length >= 512:
            fail("executable path exceeds the independent launcher command-line limit")
        yield name, install, launch_path, relative, path_length


def run_case(name, install, launch_path, relative, path_length, output):
    environment = os.environ.copy()
    environment["LD_LIBRARY_PATH"] = str(install)
    environment.pop("LD_PRELOAD", None)
    command = ["xvfb-run", "-a", "env", str(launch_path)]
    log_path = Path(output) / (name + ".log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.run(
            command,
            cwd=str(install),
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=120,
            check=False,
        )
    text = log_path.read_text(encoding="utf-8", errors="replace")
    if process.returncode != 0:
        fail("%s exited with code %s; see %s" % (name, process.returncode, log_path))
    if re.search(r"buffer overflow detected|SIGABRT|SIGSEGV|Segmentation fault", text, re.I):
        fail("%s emitted an abort or buffer-overflow diagnostic; see %s" % (name, log_path))
    for marker in REQUIRED_STARTUP_MARKERS:
        if marker not in text:
            fail("%s is missing %s; see %s" % (name, marker, log_path))

    path_line = next((line for line in text.splitlines()
                      if line.startswith("TC_PATH_MARKER appPath=")), None)
    if path_line is None:
        fail("%s is missing native path discovery output" % name)
    match = re.fullmatch(r"TC_PATH_MARKER appPath=(.*?) vmPath=(.*)", path_line)
    if not match:
        fail("%s emitted an invalid native path discovery marker" % name)
    app_path, vm_path = match.groups()
    expected_directory = os.path.realpath(install)
    if os.path.realpath(app_path) != expected_directory:
        fail("%s discovered appPath=%r, expected %r" % (name, app_path, expected_directory))
    if os.path.realpath(vm_path) != expected_directory:
        fail("%s discovered vmPath=%r, expected %r" % (name, vm_path, expected_directory))

    controls_expected = True
    if controls_expected:
        for marker in REQUIRED_CONTROL_MARKERS:
            if marker not in text:
                fail("%s is missing downstream control %s" % (name, marker))
        verify_worker_persistence(install)

    result = {
        "case": name,
        "exitCode": process.returncode,
        "executablePathLength": path_length,
        "launchMode": "relative" if relative else "absolute",
        "appPath": app_path,
        "vmPath": vm_path,
        "downstreamControls": controls_expected,
        "log": str(log_path),
    }
    print(json.dumps(result, sort_keys=True))
    return result


def run_timeout_case(base_install, output):
    install = copy_install(base_install, Path(output) / "timeout/install")
    (install / "native-shutdown-verify-settings").write_text("verify\n", encoding="utf-8")
    preflight_log = Path(output) / "timeout/settings-before-timeout.log"
    preflight, _ = launch(install, preflight_log)
    preflight_text = preflight_log.read_text(encoding="utf-8", errors="replace")
    if preflight.returncode != 0 or "TC_SETTINGS_PERSISTED" not in preflight_text:
        fail("successful shutdown did not persist appSettings; see %s" % preflight_log)
    verify_worker_persistence(install)
    (install / "native-shutdown-verify-settings").unlink()
    (install / "native-shutdown-timeout").write_text("timeout\n", encoding="utf-8")
    log_path = Path(output) / "timeout/blocked-worker.log"
    process, elapsed = launch(install, log_path, timeout=30)
    text = log_path.read_text(encoding="utf-8", errors="replace")
    if process.returncode != 124:
        fail("blocked worker exited with %s instead of the documented 124 status; see %s"
             % (process.returncode, log_path))
    if not 1.5 <= elapsed <= 5.0:
        fail("blocked worker fallback took %.3fs, outside the 2-second budget tolerance" % elapsed)
    for marker in ("TC_WORKER_READY", "TC_ON_EXIT_ADMISSION_REJECTED"):
        if marker not in text:
            fail("timeout run is missing %s; see %s" % (marker, log_path))
    for marker in ("TC_WORKER_WRITE_COMPLETE", "TC_FINALIZER_RAN"):
        if marker in text:
            fail("timeout run incorrectly completed %s; see %s" % (marker, log_path))
    if re.search(r"buffer overflow detected|SIGABRT|SIGSEGV|Segmentation fault", text, re.I):
        fail("timeout run emitted a native fatal diagnostic; see %s" % log_path)
    verify_worker_persistence(install, expected_file=WORKER_PREFIX)

    (install / "native-shutdown-timeout").unlink()
    (install / "native-shutdown-verify-settings").write_text("verify\n", encoding="utf-8")
    verify_log = Path(output) / "timeout/settings-restart.log"
    verify_process, _ = launch(install, verify_log)
    verify_text = verify_log.read_text(encoding="utf-8", errors="replace")
    if verify_process.returncode != 0 or "TC_SETTINGS_PERSISTED" not in verify_text:
        fail("settings changed on timeout; see %s" % verify_log)
    verify_worker_persistence(install, expected_file=WORKER_PREFIX)
    result = {
        "case": "blocked-worker-timeout",
        "exitCode": process.returncode,
        "elapsedSeconds": round(elapsed, 3),
        "filePrefixPreserved": True,
        "sqliteIntegrityAndRollback": True,
        "settingsPreservedAfterRestart": True,
        "finalizersSkipped": True,
        "log": str(log_path),
        "settingsRestartLog": str(verify_log),
    }
    print(json.dumps(result, sort_keys=True))
    return result


def run_exit_mode_case(install, mode, output):
    install = Path(install)
    marker = install / ("native-shutdown-" + mode)
    marker.write_text(mode + "\n", encoding="utf-8")
    log_path = Path(output) / (mode + ".log")
    process, elapsed = launch(install, log_path)
    marker.unlink()
    text = log_path.read_text(encoding="utf-8", errors="replace")
    if process.returncode != 0:
        fail("%s exited with code %s; see %s" % (mode, process.returncode, log_path))
    for item in ("TC_WORKER_READY", "TC_WORKER_WRITE_COMPLETE",
                 "TC_ON_EXIT_ADMISSION_REJECTED", "TC_ON_EXIT_RELEASE_SENT",
                 "TC_WORKER_RELEASE_OBSERVED",
                 "TC_FINALIZER_RAN"):
        if item not in text:
            fail("%s is missing %s; see %s" % (mode, item, log_path))
    verify_worker_persistence(install)
    result = {
        "case": mode,
        "exitCode": process.returncode,
        "elapsedSeconds": round(elapsed, 3),
        "fileAndSqlitePersistence": True,
        "log": str(log_path),
    }
    print(json.dumps(result, sort_keys=True))
    return result


def run_admission_race_case(install, output):
    marker = Path(install) / "native-shutdown-admission-race"
    marker.write_text("race\n", encoding="utf-8")
    log_path = Path(output) / "admission-race.log"
    process, elapsed = launch(install, log_path, timeout=30)
    marker.unlink()
    text = log_path.read_text(encoding="utf-8", errors="replace")
    if "TC_ADMISSION_RACE_REJECTED" not in text:
        fail("admission race did not observe closed-gate rejection; see %s" % log_path)
    if "TC_ON_EXIT_ADMISSION_REJECTED" not in text or "TC_ON_EXIT_RELEASE_SENT" not in text:
        fail("admission race did not complete the onExit gate/release checks; see %s" % log_path)
    if re.search(r"buffer overflow detected|SIGABRT|SIGSEGV|Segmentation fault", text, re.I):
        fail("admission race emitted a native fatal diagnostic; see %s" % log_path)
    if process.returncode == 0:
        for marker_text in ("TC_WORKER_RELEASE_OBSERVED", "TC_WORKER_WRITE_COMPLETE",
                            "TC_FINALIZER_RAN"):
            if marker_text not in text:
                fail("successful admission race is missing %s; see %s"
                     % (marker_text, log_path))
        verify_worker_persistence(install)
        outcome = "cooperative-drain"
    elif process.returncode == 124:
        if not 1.5 <= elapsed <= 5.0:
            fail("admission-race timeout took %.3fs, outside the 2-second budget tolerance"
                 % elapsed)
        for marker_text in ("TC_WORKER_WRITE_COMPLETE", "TC_FINALIZER_RAN"):
            if marker_text in text:
                fail("timed-out admission race incorrectly completed %s; see %s"
                     % (marker_text, log_path))
        verify_worker_persistence(install, expected_file=WORKER_PREFIX)
        outcome = "bounded-fail-closed"
    else:
        fail("admission race exited with code %s; see %s" % (process.returncode, log_path))
    result = {
        "case": "admission-race",
        "exitCode": process.returncode,
        "elapsedSeconds": round(elapsed, 3),
        "outcome": outcome,
        "log": str(log_path),
    }
    print(json.dumps(result, sort_keys=True))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sdk-root", required=True)
    parser.add_argument("--native-root", required=True)
    parser.add_argument("--investigation-root", required=True)
    parser.add_argument("--java-source", required=True)
    parser.add_argument("--jpeg-fixture", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    install, executable, native_lib, native_launcher = prepare_install(args)
    results = [run_case(*case, output) for case in
               scenario_installations(install, executable, output)]
    results.append(run_exit_mode_case(install, "worker-exit", output))
    results.append(run_exit_mode_case(install, "concurrent-exit", output))
    results.append(run_admission_race_case(install, output))
    results.append(run_timeout_case(install, output))
    summary = {
        "status": "passed",
        "nativeLibrarySha256": sha256(native_lib),
        "nativeLauncherSha256": sha256(native_launcher),
        "cases": results,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"status": summary["status"], "caseCount": len(results)}, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as failure:
        print("native Linux startup validation failed: " + str(failure), file=sys.stderr)
        sys.exit(1)
