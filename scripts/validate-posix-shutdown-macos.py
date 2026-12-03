#!/usr/bin/env python3
# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Deploy and run the native macOS POSIX shutdown smoke on an ARM64 runner."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import time


APP_NAME = "PosixShutdownProbe"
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


def read_build_provenance(root):
    root = Path(root).resolve()
    for directory in (root, *root.parents):
        path = directory / "build-provenance.json"
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8")), path
    fail("build-provenance.json was not found from " + str(root))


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
    return process


def sdk_home(root):
    root = Path(root).resolve()
    for jar in root.rglob("totalcross-sdk.jar"):
        candidate = jar.parent.parent
        if (candidate / "etc").is_dir():
            return candidate
    fail("SDK artifact has no dist/totalcross-sdk.jar and etc/ layout")


def native_directory(root):
    root = Path(root).resolve()
    matches = [path.parent for path in root.rglob("libtcvm.dylib")
               if (path.parent / "Launcher").is_file()]
    if len(matches) != 1:
        fail("expected one macOS native artifact directory with libtcvm.dylib and Launcher")
    return matches[0]


def verify_runtime_output(name, executable, install, environment, log_path):
    log_path = Path(log_path)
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
    output = log_path.read_text(encoding="utf-8", errors="replace")
    if process.returncode != 0:
        fail("%s exited with code %s; see %s" % (name, process.returncode, log_path))
    if re.search(r"buffer overflow detected|SIGABRT|SIGSEGV|Segmentation fault", output, re.I):
        fail("%s emitted an abort or buffer-overflow diagnostic; see %s" % (name, log_path))
    for marker in (
        "TC_STARTUP_MARKER",
        "TC_STARTUP_COMPLETE",
        "TC_WORKER_READY",
        "TC_ON_EXIT_RELEASE_SENT",
        "TC_WORKER_RELEASE_OBSERVED",
        "TC_WORKER_WRITE_COMPLETE",
        "TC_ON_EXIT_ADMISSION_REJECTED",
        "TC_FINALIZER_RAN",
    ):
        if marker not in output:
            fail("%s is missing %s; see %s" % (name, marker, log_path))
    line = next((item for item in output.splitlines()
                 if item.startswith("TC_PATH_MARKER appPath=")), None)
    match = re.fullmatch(r"TC_PATH_MARKER appPath=(.*?) vmPath=(.*)", line or "")
    if not match:
        fail("%s did not report application and VM directories" % name)
    app_path, vm_path = match.groups()
    expected = os.path.realpath(install)
    if os.path.realpath(app_path) != expected or os.path.realpath(vm_path) != expected:
        fail("%s discovered unexpected appPath=%r or vmPath=%r" % (name, app_path, vm_path))
    verify_worker_persistence(install)
    result = {
        "case": name,
        "exitCode": process.returncode,
        "appPath": app_path,
        "vmPath": vm_path,
        "log": str(log_path),
    }
    print(json.dumps(result, sort_keys=True))
    return result


def verify_worker_persistence(install, expected_file=WORKER_DATA,
                              expected_state=PERSISTED_VALUE):
    install = Path(install)
    payload = (install / "native-worker-write.bin").read_bytes()
    if payload != expected_file:
        fail("managed worker file differs from the exact expected bytes")
    with sqlite3.connect(install / "native-worker.sqlite") as database:
        integrity = database.execute("pragma integrity_check").fetchone()[0]
        row = database.execute(
            "select state from shutdown_probe where id=1").fetchone()
    if integrity != "ok" or row != (expected_state,):
        fail("worker SQLite persistence mismatch: integrity=%r row=%r" % (integrity, row))


def run_timeout_case(install, environment, output):
    timeout_install = Path(output) / "timeout/install"
    timeout_install.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(install, timeout_install)
    timeout_executable = timeout_install / APP_NAME
    (timeout_install / "native-shutdown-verify-settings").write_text("verify\n", encoding="utf-8")
    preflight_log = Path(output) / "timeout/settings-before-timeout.log"
    with preflight_log.open("w", encoding="utf-8") as log:
        preflight = subprocess.run(
            [str(timeout_executable)], cwd=str(timeout_install), env=environment,
            stdout=log, stderr=subprocess.STDOUT, timeout=30, check=False)
    preflight_text = preflight_log.read_text(encoding="utf-8", errors="replace")
    if preflight.returncode != 0 or "TC_SETTINGS_PERSISTED" not in preflight_text:
        fail("successful shutdown did not persist appSettings; see %s" % preflight_log)
    verify_worker_persistence(timeout_install)
    (timeout_install / "native-shutdown-verify-settings").unlink()
    (timeout_install / "native-shutdown-timeout").write_text("timeout\n", encoding="utf-8")
    log_path = Path(output) / "timeout/blocked-worker.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("w", encoding="utf-8") as log:
        started = time.monotonic()
        process = subprocess.run(
            [str(timeout_executable)], cwd=str(timeout_install), env=environment,
            stdout=log, stderr=subprocess.STDOUT, timeout=30, check=False)
    elapsed = time.monotonic() - started
    text = log_path.read_text(encoding="utf-8", errors="replace")
    if process.returncode != 124:
        fail("blocked worker exited with %s instead of status 124; see %s"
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
    verify_worker_persistence(timeout_install, expected_file=WORKER_PREFIX)

    (timeout_install / "native-shutdown-timeout").unlink()
    (timeout_install / "native-shutdown-verify-settings").write_text("verify\n", encoding="utf-8")
    verify_log = Path(output) / "timeout/settings-restart.log"
    with verify_log.open("w", encoding="utf-8") as log:
        verify_process = subprocess.run(
            [str(timeout_executable)], cwd=str(timeout_install), env=environment,
            stdout=log, stderr=subprocess.STDOUT, timeout=30, check=False)
    verify_text = verify_log.read_text(encoding="utf-8", errors="replace")
    if verify_process.returncode != 0 or "TC_SETTINGS_PERSISTED" not in verify_text:
        fail("settings changed on timeout; see %s" % verify_log)
    verify_worker_persistence(timeout_install, expected_file=WORKER_PREFIX)
    return {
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


def preserve_race_failure(install, output, attempt, failure, started_wall):
    """Retain the first failure without retrying or changing its result."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    for name in ("native-worker-write.bin", "native-worker.sqlite",
                 "native-worker.sqlite-journal", "native-worker.sqlite-wal",
                 "native-worker.sqlite-shm"):
        source = Path(install) / name
        if source.is_file():
            shutil.copy2(source, output / name)
    (output / "failure.json").write_text(
        json.dumps({"attempt": attempt, "error": str(failure)}, indent=2) + "\n")
    # Crash reports can be written shortly after the child terminates.
    # Keep only reports for this synthetic executable, created/updated
    # during this attempt. Their absence is not proof of a clean exit.
    time.sleep(3)
    for root in (Path.home() / "Library/Logs/DiagnosticReports",
                 Path("/Library/Logs/DiagnosticReports")):
        for report in root.glob(APP_NAME + "*"):
            try:
                if (report.is_file() and report.suffix in (".ips", ".crash")
                        and report.stat().st_mtime >= started_wall):
                    destination = output / "crash-reports"
                    destination.mkdir(exist_ok=True)
                    shutil.copy2(report, destination / report.name)
            except OSError as error:
                print("Could not retain crash report: %s" % error, file=sys.stderr)


def run_natural_scenario_case(install, scenario, environment, output):
    install = Path(install)
    name = "S%d" % scenario
    marker = install / ("native-shutdown-s%d" % scenario)
    marker.write_text(name + "\n", encoding="utf-8")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    log_path = output / (name + ".log")
    started = time.monotonic()
    process = None
    try:
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.run(
                [str(install / APP_NAME)], cwd=str(install), env=environment,
                stdout=log, stderr=subprocess.STDOUT, timeout=120, check=False)
    except subprocess.TimeoutExpired:
        pass
    finally:
        marker.unlink(missing_ok=True)
    elapsed = time.monotonic() - started
    text = log_path.read_text(encoding="utf-8", errors="replace")
    expected = [
        "TC_STARTUP_MARKER",
        "TC_SCENARIO_BEGIN=" + name,
        "TC_SCENARIO_WORKERS_READY=" + name,
        "TC_SCENARIO_WORKERS_COMPLETE=" + name,
        "TC_STARTUP_COMPLETE",
    ]
    if scenario in (3, 5):
        expected.append("TC_SCENARIO_GC_COMPLETE=" + name)
    if scenario in (4, 5):
        expected.append("TC_WORKER_WRITE_COMPLETE")
    diagnostic = {
        "case": name,
        "exitCode": process.returncode if process is not None else None,
        "timedOut": process is None,
        "elapsedSeconds": round(elapsed, 3),
        "markers": [item for item in expected if item in text],
        "missingMarkers": [item for item in expected if item not in text],
        "log": str(log_path),
    }
    (output / "process.json").write_text(json.dumps(diagnostic, indent=2) + "\n")
    print(json.dumps(diagnostic, sort_keys=True), flush=True)
    if process is None:
        fail("%s exceeded the 120-second watchdog; see %s" % (name, log_path))
    if process.returncode != 0:
        fail("%s exited with code %s; see %s" % (name, process.returncode, log_path))
    if diagnostic["missingMarkers"]:
        fail("%s is missing markers %s; see %s"
             % (name, diagnostic["missingMarkers"], log_path))
    path_line = next((item for item in text.splitlines()
                      if item.startswith("TC_PATH_MARKER appPath=")), None)
    path_match = re.fullmatch(r"TC_PATH_MARKER appPath=(.*?) vmPath=(.*)", path_line or "")
    if not path_match:
        fail("%s did not report application and VM paths; see %s" % (name, log_path))
    app_path, vm_path = path_match.groups()
    expected_path = os.path.realpath(install)
    if os.path.realpath(app_path) != expected_path or os.path.realpath(vm_path) != expected_path:
        fail("%s discovered unexpected appPath=%r or vmPath=%r"
             % (name, app_path, vm_path))
    if scenario in (4, 5):
        verify_worker_persistence(install)
    return {
        "case": name,
        "status": "passed",
        "exitCode": process.returncode,
        "elapsedSeconds": round(elapsed, 3),
        "fileAndSqlitePersistence": scenario in (4, 5),
        "log": str(log_path),
    }


def run_exit_mode_case(install, mode, environment, output, variant="C"):
    install = Path(install)
    marker = install / ("native-shutdown-" + mode)
    marker.write_text(mode + "\n", encoding="utf-8")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    log_path = output / (mode + ".log")
    started = time.monotonic()
    process = None
    try:
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.run(
                [str(install / APP_NAME)], cwd=str(install), env=environment,
                stdout=log, stderr=subprocess.STDOUT, timeout=120, check=False)
    except subprocess.TimeoutExpired:
        pass
    finally:
        marker.unlink(missing_ok=True)
    elapsed = time.monotonic() - started
    text = log_path.read_text(encoding="utf-8", errors="replace")
    diagnostic = {
        "case": mode + "-process",
        "exitCode": process.returncode if process is not None else None,
        "timedOut": process is None,
        "elapsedSeconds": round(elapsed, 3),
        "variant": variant,
        "markers": [item for item in (
            "TC_STARTUP_MARKER", "TC_WORKER_READY", "TC_STARTUP_COMPLETE",
            "TC_ON_EXIT_ENTER", "TC_ON_EXIT_ADMISSION_REJECTED",
            "TC_ON_EXIT_ADMISSION_FAILURE", "TC_WORKER_WAIT_ENTER",
            "TC_ON_EXIT_RELEASE_SENT", "TC_WORKER_RELEASE_OBSERVED",
            "TC_WORKER_WRITE_COMPLETE", "TC_WORKER_FAILURE",
            "TC_FINALIZER_RAN") if item in text],
        "workerFileBytes": ((Path(install) / "native-worker-write.bin").stat().st_size
                            if (Path(install) / "native-worker-write.bin").is_file()
                            else None),
        "log": str(log_path),
    }
    (output / "process.json").write_text(json.dumps(diagnostic, indent=2) + "\n")
    print(json.dumps(diagnostic, sort_keys=True), flush=True)
    if process is None:
        fail("%s exceeded the watchdog; see %s" % (mode, log_path))
    if mode == "concurrent-exit" and variant == "A" and process.returncode == 0:
        for marker_text in ("TC_STARTUP_MARKER", "TC_STARTUP_COMPLETE"):
            if marker_text not in text:
                fail("A concurrent-exit observation is missing %s; see %s"
                     % (marker_text, log_path))
        return {
            "case": mode,
            "status": "observed-without-posix-drain-contract",
            "exitCode": process.returncode,
            "elapsedSeconds": round(elapsed, 3),
            "markers": diagnostic["markers"],
            "workerFileBytes": diagnostic["workerFileBytes"],
            "log": str(log_path),
        }
    if process.returncode != 0:
        fail("%s exited with code %s; see %s" % (mode, process.returncode, log_path))
    for item in ("TC_WORKER_READY", "TC_WORKER_WRITE_COMPLETE",
                 "TC_ON_EXIT_ADMISSION_REJECTED", "TC_ON_EXIT_RELEASE_SENT",
                 "TC_WORKER_RELEASE_OBSERVED",
                 "TC_FINALIZER_RAN"):
        if item not in text:
            fail("%s is missing %s; see %s" % (mode, item, log_path))
    verify_worker_persistence(install)
    return {
        "case": mode,
        "status": "passed",
        "exitCode": process.returncode,
        "elapsedSeconds": round(elapsed, 3),
        "fileAndSqlitePersistence": True,
        "log": str(log_path),
    }


def parse_lldb_faults(text):
    """Return native faults reported as LLDB process stop reasons."""
    signals = sorted(set(re.findall(
        r"stop reason\s*=\s*signal\s+(SIGBUS|SIGSEGV|SIGABRT)", text)))
    bad_access = "stop reason = EXC_BAD_ACCESS" in text
    addresses = re.findall(
        r"stop reason\s*=\s*EXC_BAD_ACCESS[^\n]*address[= ](0x[0-9a-fA-F]+)",
        text,
    )
    return signals, bad_access, sorted(set(addresses))


def run_lldb_capture_case(install, environment, output, repetitions=1):
    """Run bounded admission-race diagnostics under LLDB."""
    install = Path(install)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    register_dump = Path(__file__).with_name("dump-lldb-thread-registers.py").resolve()
    lldb = shutil.which("lldb")
    if not lldb:
        fail("LLDB is unavailable on the hosted macOS runner")
    command = [
        lldb, "--batch", "--no-lldbinit",
        "-o", "process handle SIGBUS --stop true --notify true --pass false",
        "-o", "process handle SIGSEGV --stop true --notify true --pass false",
        "-o", "process handle SIGABRT --stop true --notify true --pass false",
        "-o", "run",
        # LLDB batch mode runs crash handlers even when run stops on a fault.
        "-k", "process status",
        "-k", "thread list",
        "-k", "thread backtrace all",
        "-k", "disassemble --pc --count 12",
        "-k", "command script import " + str(register_dump),
        "-k", "image list -o -f",
        "-k", "process kill",
        "--", str(install / APP_NAME),
    ]
    attempts = []
    all_signals = set()
    all_addresses = set()
    timed_out = False
    for attempt in range(1, repetitions + 1):
        marker = install / "native-shutdown-admission-race"
        marker.write_text("race\n", encoding="utf-8")
        log_path = output / ("lldb-admission-race-%02d.log" % attempt)
        started = time.monotonic()
        return_code = None
        attempt_timed_out = False
        try:
            with log_path.open("w", encoding="utf-8") as log:
                process = subprocess.Popen(
                    command, cwd=str(install), env=environment,
                    stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
                try:
                    return_code = process.wait(timeout=25)
                except subprocess.TimeoutExpired:
                    attempt_timed_out = True
                    timed_out = True
                    try:
                        os.killpg(process.pid, signal.SIGTERM)
                        return_code = process.wait(timeout=5)
                    except (ProcessLookupError, subprocess.TimeoutExpired):
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        return_code = process.wait()
        finally:
            marker.unlink(missing_ok=True)
        elapsed = time.monotonic() - started
        text = log_path.read_text(encoding="utf-8", errors="replace")
        signals, bad_access, addresses = parse_lldb_faults(text)
        all_signals.update(signals)
        all_addresses.update(addresses)
        attempts.append({
            "attempt": attempt,
            "status": "timed-out" if attempt_timed_out else
                      ("captured-fault" if signals or bad_access else
                       ("completed-without-fault" if re.search(
                           r"Process \d+ exited with status = 0\b", text)
                        else "diagnostic-inconclusive")),
            "lldbExitCode": return_code,
            "elapsedSeconds": round(elapsed, 3),
            "signals": signals + (["EXC_BAD_ACCESS"] if bad_access else []),
            "faultAddresses": addresses,
            "log": str(log_path),
        })
        if attempts[-1]["status"] == "captured-fault":
            break
    result = {
        "case": "lldb-admission-race",
        "status": "captured-fault" if all_signals or any(
            "EXC_BAD_ACCESS" in item["signals"] for item in attempts) else
                  ("timed-out" if timed_out else
                   ("diagnostic-inconclusive" if any(
                       item["status"] == "diagnostic-inconclusive" for item in attempts)
                    else "completed-without-fault")),
        "repetitionsRequested": repetitions,
        "attemptsCompleted": len(attempts),
        "attempts": attempts,
        "signals": sorted(all_signals | ({"EXC_BAD_ACCESS"} if any(
            "EXC_BAD_ACCESS" in item["signals"] for item in attempts) else set())),
        "faultAddresses": sorted(all_addresses),
        "log": attempts[-1]["log"] if attempts else None,
        "registerDumpScript": str(register_dump),
    }
    (output / "lldb-capture.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, sort_keys=True), flush=True)
    return result


def run_admission_race_case(install, environment, output, variant="C"):
    marker = Path(install) / "native-shutdown-admission-race"
    marker.write_text("race\n", encoding="utf-8")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    log_path = output / "admission-race.log"
    started = time.monotonic()
    started_wall = time.time()
    process = None
    try:
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.run(
                [str(Path(install) / APP_NAME)], cwd=str(install), env=environment,
                stdout=log, stderr=subprocess.STDOUT, timeout=30, check=False)
    except subprocess.TimeoutExpired:
        pass  # subprocess.run kills and waits for the child before returning.
    finally:
        marker.unlink(missing_ok=True)
    elapsed = time.monotonic() - started
    text = log_path.read_text(encoding="utf-8", errors="replace")
    diagnostic_markers = (
        "TC_PATH_MARKER", "TC_STARTUP_MARKER", "TC_WORKER_READY",
        "TC_STARTUP_COMPLETE",
        "TC_PROBE_EXIT_CALL_BEGIN", "TC_PROBE_EXIT_CALL_RETURN",
        "TC_ADMISSION_RACE_REJECTED", "TC_ADMISSION_RACE_EXCEPTION_HANDLED",
        "TC_ON_EXIT_ENTER", "TC_ON_EXIT_ADMISSION_REJECTED",
        "TC_ON_EXIT_RELEASE_SENT", "TC_WORKER_RELEASE_OBSERVED",
        "TC_WORKER_WRITE_COMPLETE", "TC_FINALIZER_RAN",
    )
    diagnostic = {
        "case": "admission-race-process",
        "variant": variant,
        "exitCode": process.returncode if process is not None else None,
        "timedOut": process is None,
        "elapsedSeconds": round(elapsed, 3),
        "markers": [item for item in diagnostic_markers if item in text],
        "log": str(log_path),
    }
    (output / "process.json").write_text(json.dumps(diagnostic, indent=2) + "\n")
    print(json.dumps(diagnostic, sort_keys=True), flush=True)
    if process is None:
        fail("admission race process exceeded the 30-second watchdog; see %s" % log_path)
    if variant == "A":
        # A predates the closed-admission contract. Preserve its process result
        # and markers without making B/C shutdown semantics an A assertion.
        baseline_failure = process.returncode != 0
        if baseline_failure:
            preserve_race_failure(
                install, output, 1,
                "A admission-race process exited with code %s" % process.returncode,
                started_wall,
            )
        return {
            "case": "admission-race",
            "status": ("observed-native-failure" if baseline_failure
                       else "observed-without-admission-contract"),
            "exitCode": process.returncode,
            "elapsedSeconds": round(elapsed, 3),
            "markers": diagnostic["markers"],
            "log": str(log_path),
        }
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
    return {
        "case": "admission-race",
        "status": "passed",
        "exitCode": process.returncode,
        "elapsedSeconds": round(elapsed, 3),
        "outcome": outcome,
        "log": str(log_path),
    }


def run_m1_matrix(install, variant, environment, output,
                  concurrent_repetitions=1, admission_repetitions=1):
    """Collect S1-S7 observations without imposing B/C admission rules on A."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    results = []

    def record_observation(name, attempt_output, operation):
        started_wall = time.time()
        try:
            result = operation()
        except Exception as failure:
            attempt_match = re.search(r"attempt-(\d+)$", name)
            attempt = int(attempt_match.group(1)) if attempt_match else 1
            preserve_race_failure(install, attempt_output, attempt, failure, started_wall)
            process_path = Path(attempt_output) / "process.json"
            if process_path.is_file():
                result = json.loads(process_path.read_text(encoding="utf-8"))
            else:
                result = {"case": name, "log": None}
            result["case"] = name
            result["status"] = "observed-failure"
            result["error"] = str(failure)
        results.append(result)
        print(json.dumps(result, sort_keys=True), flush=True)

    for scenario in range(1, 6):
        attempt_output = output / ("S%d" % scenario)
        record_observation(
            "S%d" % scenario,
            attempt_output,
            lambda scenario=scenario, attempt_output=attempt_output:
                run_natural_scenario_case(install, scenario, environment, attempt_output),
        )

    for attempt in range(1, concurrent_repetitions + 1):
        attempt_output = output / "S6" / ("%02d" % attempt)
        record_observation(
            "S6-attempt-%02d" % attempt,
            attempt_output,
            lambda attempt_output=attempt_output:
                run_exit_mode_case(
                    install, "concurrent-exit", environment, attempt_output, variant),
        )

    for attempt in range(1, admission_repetitions + 1):
        attempt_output = output / "S7" / ("%02d" % attempt)
        record_observation(
            "S7-attempt-%02d" % attempt,
            attempt_output,
            lambda attempt_output=attempt_output:
                run_admission_race_case(install, environment, attempt_output, variant),
        )

    summary = {
        "status": "observations-collected",
        "variant": variant,
        "sourceRevision": os.environ.get("TC_INVESTIGATION_SOURCE_REVISION"),
        "concurrentExitRepetitions": concurrent_repetitions,
        "admissionRaceRepetitions": admission_repetitions,
        "cases": results,
    }
    (output / "m1-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": summary["status"],
        "variant": variant,
        "caseCount": len(results),
        "observedFailures": sum(1 for item in results
                                if item.get("status") in
                                ("observed-failure", "observed-native-failure")),
    }, sort_keys=True), flush=True)
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sdk-root", required=True)
    parser.add_argument("--native-root", required=True)
    parser.add_argument("--java-source", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--admission-race-repetitions", type=int, default=1,
                        choices=range(1, 101), metavar="1..100")
    parser.add_argument("--concurrent-exit-repetitions", type=int, default=1,
                        choices=range(1, 31), metavar="1..30")
    parser.add_argument("--m1-matrix", action="store_true",
                        help="run natural scenarios S1-S5, concurrent exit S6, and admission race S7")
    parser.add_argument("--asan-diagnostic", action="store_true",
                        help="stage the matching ASan runtime and retain diagnostic reports")
    parser.add_argument("--lldb-capture", action="store_true",
                        help="run bounded admission-race attempts under LLDB")
    parser.add_argument("--lldb-repetitions", type=int, default=1,
                        choices=range(1, 11), metavar="1..10",
                        help="number of bounded LLDB attempts (default: 1)")
    parser.add_argument("--variant", choices=("A", "B", "C"), default="C")
    args = parser.parse_args()

    if platform.machine().lower() not in ("arm64", "aarch64"):
        fail("native macOS startup smoke requires an ARM64 runner")
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    sdk = sdk_home(args.sdk_root)
    native = native_directory(args.native_root)
    java_source = Path(args.java_source).resolve()
    if not java_source.is_file():
        fail("Java startup probe source does not exist: " + str(java_source))
    if args.lldb_capture and not args.m1_matrix:
        fail("--lldb-capture requires --m1-matrix")
    runtime_source = native / "libtcvm.dylib"
    launcher_source = native / "Launcher"
    native_provenance, native_provenance_path = read_build_provenance(native)
    sdk_provenance, sdk_provenance_path = read_build_provenance(sdk)
    expected_source_revision = os.environ.get("TC_INVESTIGATION_SOURCE_REVISION")
    if expected_source_revision:
        for kind, provenance in (("macOS native", native_provenance),
                                 ("SDK", sdk_provenance)):
            actual = provenance.get("source", {}).get("commit")
            if actual != expected_source_revision:
                fail("%s artifact source %s differs from expected %s"
                     % (kind, actual, expected_source_revision))

    runtime_destination = sdk / "dist/vm/macos/libtcvm.dylib"
    launcher_destination = sdk / "etc/launchers/macos/Launcher"
    runtime_destination.parent.mkdir(parents=True, exist_ok=True)
    launcher_destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(runtime_source, runtime_destination)
    shutil.copy2(launcher_source, launcher_destination)

    classes = output / "classes"
    classes.mkdir()
    sdk_jar = sdk / "dist/totalcross-sdk.jar"
    classpath = str(sdk_jar) + os.pathsep + str(sdk / "dist/libs/*")
    environment = os.environ.copy()
    environment["TOTALCROSS3_HOME"] = str(sdk)
    compile_log = output / "compile.log"
    run_logged(
        ["javac", "--release", "8", "-cp", classpath, "-d", classes, java_source],
        output,
        environment,
        compile_log,
    )
    app_jar = output / (APP_NAME + ".jar")
    run_logged(["jar", "cf", app_jar, "-C", classes, "."], output, environment,
               output / "jar.log")
    deployed = output / "deployed"
    deploy_log = output / "deploy.log"
    run_logged(
        ["java", "-cp", classpath, "tc.Deploy", app_jar, "-macos", "/p", "/n",
         APP_NAME, "/o", str(deployed) + os.sep],
        output,
        environment,
        deploy_log,
        timeout=1800,
    )

    install = deployed / "install/macos"
    executable = install / APP_NAME
    if not executable.is_file():
        fail("deployer did not create " + str(executable))
    runtime_destination_install = install / "libtcvm.dylib"
    shutil.copy2(runtime_source, runtime_destination_install)
    shutil.copy2(launcher_source, executable)
    executable.chmod(executable.stat().st_mode | 0o111)
    if args.asan_diagnostic:
        runtime = native / "libclang_rt.asan_osx_dynamic.dylib"
        if not runtime.is_file():
            fail("missing matching ASan runtime artifact")
        shutil.copy2(runtime, install / runtime.name)
        shutil.copy2(native / "asan-linkage.txt", output / "asan-linkage.txt")
        (output / "asan-runtime-sha256.txt").write_text(sha256(runtime) + "\n")
    if args.lldb_capture or args.asan_diagnostic:
        runtime_dsyms = list(native.rglob("libtcvm.dylib.dSYM"))
        launcher_dsyms = list(native.rglob("Launcher.dSYM"))
        if len(runtime_dsyms) != 1 or len(launcher_dsyms) != 1:
            fail("LLDB capture requires one matching VM and Launcher dSYM")
        shutil.copytree(runtime_dsyms[0], install / "libtcvm.dylib.dSYM")
        shutil.copytree(launcher_dsyms[0], install / (APP_NAME + ".dSYM"))
    if sha256(runtime_source) != sha256(runtime_destination_install):
        fail("staged macOS VM differs from the canonical build artifact")

    linkage = subprocess.run(
        ["otool", "-L", str(runtime_source)],
        cwd=str(install),
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    if linkage.returncode != 0 or "@rpath/libtcvm.dylib" not in linkage.stdout:
        fail("macOS VM does not carry its expected @rpath install name")
    (output / "linkage.txt").write_text(linkage.stdout, encoding="utf-8")

    runtime_environment = environment.copy()
    runtime_environment.pop("DYLD_LIBRARY_PATH", None)
    runtime_environment.pop("DYLD_INSERT_LIBRARIES", None)
    if args.asan_diagnostic:
        runtime_environment["ASAN_OPTIONS"] = (
            "abort_on_error=1:detect_leaks=0:symbolize=1")
        runtime_environment["DYLD_FALLBACK_LIBRARY_PATH"] = str(install)
    if args.m1_matrix:
        os.environ["TC_INVESTIGATION_SOURCE_REVISION"] = os.environ.get(
            "TC_INVESTIGATION_SOURCE_REVISION", "unspecified")
        matrix_summary = run_m1_matrix(
            install,
            args.variant,
            runtime_environment,
            output / "m1-matrix",
            concurrent_repetitions=args.concurrent_exit_repetitions,
            admission_repetitions=args.admission_race_repetitions,
        )
        if args.lldb_capture:
            matrix_summary["lldbCapture"] = run_lldb_capture_case(
                install, runtime_environment, output / "lldb-capture",
                repetitions=args.lldb_repetitions)
        if args.asan_diagnostic:
            # Collect all sanitizer reports from the synthetic child logs.
            # A green observational workflow never means these reports passed.
            reports = []
            for log in sorted((output / "m1-matrix").rglob("*.log")):
                contents = log.read_text(encoding="utf-8", errors="replace")
                if re.search(r"ERROR: AddressSanitizer|AddressSanitizer:DEADLYSIGNAL|SUMMARY: AddressSanitizer", contents):
                    reports.append({"log": str(log.relative_to(output)),
                                    "diagnostic": contents[-24000:]})
            (output / "asan-reports.json").write_text(
                json.dumps(reports, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"asanReports": len(reports)}), flush=True)
            matrix_summary["asanDiagnostic"] = True
            matrix_summary["asanReports"] = len(reports)
        matrix_summary["identities"] = {
            "sourceRevision": os.environ.get("TC_INVESTIGATION_SOURCE_REVISION"),
            "nativeLibrarySha256": sha256(runtime_source),
            "deployedLibrarySha256": sha256(runtime_destination_install),
            "nativeLauncherSha256": sha256(launcher_source),
            "sdkJarSha256": sha256(sdk_jar),
            "nativeProvenancePath": str(native_provenance_path),
            "nativeProvenance": native_provenance,
            "sdkProvenancePath": str(sdk_provenance_path),
            "sdkProvenance": sdk_provenance,
        }
        (output / "m1-matrix" / "m1-summary.json").write_text(
            json.dumps(matrix_summary, indent=2) + "\n", encoding="utf-8")
        return
    results = [verify_runtime_output(
        "normal-path", executable, install, runtime_environment, output / "normal.log")]

    alias_parent = output / "paths/symlink"
    alias_parent.mkdir(parents=True, exist_ok=True)
    alias_install = alias_parent / "install"
    alias_install.symlink_to(install, target_is_directory=True)
    results.append(verify_runtime_output(
        "symlink", alias_install / APP_NAME, alias_install, runtime_environment,
        output / "symlink.log"))
    results.append(run_exit_mode_case(install, "worker-exit", runtime_environment, output))
    for mode, repetitions in (
            ("concurrent-exit", args.concurrent_exit_repetitions),
            ("admission-race", args.admission_race_repetitions)):
        for attempt in range(1, repetitions + 1):
            attempt_output = output / mode / ("%02d" % attempt)
            started_wall = time.time()
            try:
                if mode == "admission-race":
                    result = run_admission_race_case(
                        install, runtime_environment, attempt_output)
                else:
                    result = run_exit_mode_case(
                        install, mode, runtime_environment, attempt_output)
            except Exception as failure:
                preserve_race_failure(install, attempt_output, attempt, failure, started_wall)
                raise
            result["attempt"] = attempt
            (attempt_output / "result.json").write_text(
                json.dumps(result, indent=2) + "\n")
            results.append(result)
            print(json.dumps(result, sort_keys=True), flush=True)
    results.append(run_timeout_case(install, runtime_environment, output))

    summary = {
        "status": "passed",
        "architecture": platform.machine(),
        "nativeLibrarySha256": sha256(runtime_source),
        "deployedLibrarySha256": sha256(runtime_destination_install),
        "nativeLauncherSha256": sha256(launcher_source),
        "linkage": linkage.stdout.strip(),
        "cases": results,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"status": summary["status"], "caseCount": len(results)}, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as failure:
        print("native macOS startup validation failed: " + str(failure), file=sys.stderr)
        sys.exit(1)
