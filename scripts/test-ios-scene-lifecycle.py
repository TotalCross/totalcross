#!/usr/bin/env python3
# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Run a deployed Java lifecycle probe in an already booted, dedicated simulator."""

import argparse
import os
import plistlib
import re
import shutil
import subprocess
import tempfile
import time
import uuid
import zipfile
from pathlib import Path


PROBE = """import totalcross.io.File;
import totalcross.sys.Settings;
import totalcross.sys.Convert;
import totalcross.sys.Vm;
import totalcross.ui.MainWindow;

public class SceneProbe extends MainWindow {
  private String events = "";
  private void record(String event) {
    events += event + " ";
    try (File file = new File(Convert.appendPath(Settings.appPath, "scene.log"), File.CREATE_EMPTY)) {
      byte[] bytes = events.getBytes();
      file.writeBytes(bytes, 0, bytes.length);
    } catch (Exception failure) {
      throw new RuntimeException(failure.toString());
    }
  }

  public void initUI() {
    setBackColor(0x00ff00);
    record("start");
  }
  private int restores;
  public void onMinimize() {
    getGraphics().fillRect(0, 0, 8, 8); // exercise GPU admission while suspended
    record("minimize");
    // Hold the first callback across the return and layout on the main thread.
    if (restores == 0) {
      Vm.sleep(2500);
      record("finished");
    }
  }
  public void onRestore() {
    setBackColor((++restores & 1) == 1 ? 0x0000ff : 0x00ff00);
    repaintNow();
    record("restore");
  }
}
"""


def prepare(root, app, sdk, bundle, source=PROBE):
    # A device IPA cannot run in CoreSimulator. Use its deployed TCZs with
    # the matching simulator build, retaining that build's processed manifest.
    target = root / "SceneProbe.app"
    shutil.copytree(app, target)
    info = target / "Info.plist"
    plist = plistlib.loads(info.read_bytes())
    if plist["DTPlatformName"] != "iphonesimulator":
        raise ValueError("expected a Release simulator app")
    plist.update(CFBundleIdentifier=bundle, CFBundleName="SceneProbe")
    info.write_bytes(plistlib.dumps(plist))

    cp = os.pathsep.join([str(sdk / "dist/totalcross-sdk.jar"), str(sdk / "dist/libs/*")])
    env = dict(os.environ, TOTALCROSS3_HOME=str(sdk))
    (root / "SceneProbe.java").write_text(source)
    subprocess.run(["javac", "--release", "8", "-cp", cp, "SceneProbe.java"],
                   cwd=root, check=True)
    subprocess.run(["java", "-cp", cp, "tc.Deploy", "SceneProbe.class", "-ios"],
                   cwd=root, env=env, check=True)
    with zipfile.ZipFile(root / "install/ios/SceneProbe.ipa") as ipa:
        for path in ipa.namelist():
            if re.fullmatch(r"Payload/[^/]+\.app/[^/]+\.tcz", path):
                (target / Path(path).name).write_bytes(ipa.read(path))
    subprocess.run(["codesign", "--force", "--sign", "-", target], check=True)
    return target


def check_faults(trace):
    # Reject an uninstrumented executable or a short-circuit around a fault.
    cases = [("storage", n) for n in (2, 1, 2, 5, 11)]
    cases += [(stage, 1) for stage in ("context", "buffers", "dimensions", "framebuffer", "skia")]
    cases.append(("present", 2))
    lines = trace.read_text(errors="replace").splitlines()
    for index, (stage, count) in enumerate(cases):
        if index:
            paused = lines.index(f"TC610 {index - 1} paused")
            blocked = lines.index(f"TC610 {index - 1} blocked")
            active = lines.index(f"TC610 {index} active")
            if not paused < blocked < active:
                raise RuntimeError(f"missing blocked background draw before activation {index}")
        prefix = f"TC610 {index} fail {stage} "
        times = [int(line[len(prefix):]) for line in lines if line.startswith(prefix)]
        if len(times) != count:
            raise RuntimeError(f"activation {index} expected {count} {stage} failures, got {times}")
        for n, (first, second) in enumerate(zip(times, times[1:])):
            if second - first < min(16 << n, 1000):
                raise RuntimeError(f"retry loop at activation {index}, times {times}")
    print("PASS blocked background draws, injected failures and minimum retry intervals")


def simulate(device, app, bundle, evidence, cycles, faults):
    def control(action, *args, options=()):
        return subprocess.check_output(["xcrun", "simctl", action, *options, device, *args],
                                       text=True, timeout=45)

    expected = []

    def expect(event):
        expected.append(event)
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            data = log.read_text(errors="replace") if log.exists() else ""
            events = data.split()
            if len(events) >= len(expected):
                break
            time.sleep(0.15)
        if events != expected:
            raise RuntimeError(f"expected {expected}, received {events}, log tail {data[-450:]}")

    def frame(index):
        # Sample the entire screen. System chrome cannot satisfy the threshold.
        path = evidence / f"frame-{index:02d}.png"
        bitmap = evidence / "sample.bmp"
        deadline = time.monotonic() + 12
        while True:
            control("io", "screenshot", str(path))
            subprocess.run(["sips", "-z", "1", "1", "-s", "format", "bmp", path,
                            "--out", bitmap], check=True, stdout=subprocess.DEVNULL)
            data = bitmap.read_bytes()
            start = int.from_bytes(data[10:14], "little")
            blue, green, red = data[start:start + 3]
            if (blue if index % 2 else green) > 200 and max(red, green if index % 2 else blue) < 80:
                print(f"frame {index} RGB {red} {green} {blue}", flush=True)
                return
            if time.monotonic() >= deadline:
                raise RuntimeError(f"stale or missing frame {index}, RGB {red} {green} {blue}")
            time.sleep(0.2)

    control("install", app)
    log = None
    try:
        container = Path(control("get_app_container", bundle, "data").strip())
        log = container / "Documents/scene.log"
        trace = evidence.resolve() / "native.log"
        pid = control("launch", bundle, options=(f"--stderr={trace}",))
        expect("start")
        frame(0)
        for index in range(1, cycles + 1):
            control("launch", "com.apple.Preferences")
            expect("minimize")
            if control("launch", bundle) != pid:
                raise RuntimeError("process restarted during scene transition")
            if index == 1:
                if "finished" in log.read_text():
                    raise RuntimeError("missed the slow minimize overlap")
                expected.append("finished")
            expect("restore")
            frame(index)
        time.sleep(0.5)
        if log.read_text().split() != expected:
            raise RuntimeError("unexpected lifecycle callback after last restore")
        if faults:
            check_faults(trace)
        print(f"PASS one startup, {cycles} pairs and {cycles + 1} visible frames in one process")
    finally:
        if log and log.exists():
            shutil.copyfile(log, evidence / "scene.log")
        control("uninstall", bundle)


def test_dialogs(root, sdk, simulator, device, bundle, evidence):
    fixtures = Path(__file__).resolve().parent / "ios-scene-tests"
    app = prepare(root, simulator, sdk, bundle, (fixtures / "SceneProbe.java").read_text())
    swift = (fixtures / "SceneTests.swift").read_text()
    (root / "SceneTests.swift").write_text(swift.replace("SCENE_PROBE_BUNDLE", bundle))
    subprocess.run(["ruby", fixtures / "project.rb"], cwd=root, check=True)

    def control(action, *args, options=()):
        return subprocess.check_output(["xcrun", "simctl", action, *options, device, *args],
                                       text=True, timeout=45)

    control("install", app)
    log = None
    try:
        container = Path(control("get_app_container", bundle, "data").strip())
        log = container / "Documents/scene.log"
        pid = control("launch", bundle, options=(f"--stderr={evidence / 'native.log'}",))
        subprocess.run(["xcodebuild", "test", "-project", "Tests.xcodeproj", "-scheme", "SceneTests",
                        "-destination", f"platform=iOS Simulator,id={device}", "-derivedDataPath", "derived",
                        "-parallel-testing-enabled", "NO", "-resultBundlePath", evidence / "dialogs.xcresult"],
                       cwd=root, check=True, timeout=180)
        if control("launch", bundle) != pid:
            raise RuntimeError("process restarted during modal test")
        # The pair queued while popup() was pumping must follow the first return.
        expected = """
            constructor-blue init-blue open-init tap-init closed-init initialized
            pause enter1 open-restore tick tap-restore closed-restore caught exit1-blue-blue
            pause enter2 exit2-blue-blue continued
            pause enter3 open-async exit3-blue-blue tap-async closed-async
            pause enter4 exit4-blue-blue
        """.split()
        events = log.read_text().split()
        if events != expected:
            raise RuntimeError(f"unexpected callback, thread or pixel trace {events}")
        print("PASS constructor image, blocking and nonblocking dialogs, nested timer, four ordered pairs",
              pid.strip())
    finally:
        if log and log.exists():
            shutil.copyfile(log, evidence / "scene.log")
        control("uninstall", bundle)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path, help="Release-iphonesimulator/TotalCross.app")
    parser.add_argument("sdk", type=Path, help="packaged TotalCross SDK with iOS template")
    parser.add_argument("device", help="dedicated booted simulator UDID")
    parser.add_argument("--evidence", type=Path, help="directory for screenshots and callback trace")
    parser.add_argument("--cycles", type=int, default=10)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dialogs", action="store_true",
                      help="run XCUITest on the constructor image and restore dialogs (requires xcodeproj)")
    mode.add_argument("--faults", action="store_true",
                      help="verify a simulator built with -DTC_IOS_SCENE_TESTS=1")
    args = parser.parse_args()
    if args.faults and args.cycles < 10:
        parser.error("--faults needs at least ten cycles")
    if args.cycles < 1:
        parser.error("--cycles must be positive")
    bundle = "org.totalcross.sceneprobe.x" + uuid.uuid4().hex
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        evidence = args.evidence.resolve() if args.evidence else root
        evidence.mkdir(parents=True, exist_ok=True)
        if args.dialogs:
            test_dialogs(root, args.sdk.resolve(), args.app, args.device, bundle, evidence)
        else:
            app = prepare(root, args.app, args.sdk.resolve(), bundle)
            simulate(args.device, app, bundle, evidence, args.cycles, args.faults)


if __name__ == "__main__":
    main()
