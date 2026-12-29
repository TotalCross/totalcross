#!/usr/bin/env python3
# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Validate the processed scene manifest and arm64 device executable on macOS."""

import argparse
import plistlib
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path


def read_app(path):
    if path.is_dir():
        return read_bundle(path)
    with zipfile.ZipFile(path) as archive:
        plists = [name for name in archive.namelist()
                  if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", name)]
        if len(plists) != 1:
            raise ValueError("expected exactly one Payload/*.app/Info.plist")
        return read_bundle(zipfile.Path(archive, plists[0]).parent)


def read_bundle(app):
    info = plistlib.loads((app / "Info.plist").read_bytes())
    name = info["CFBundleExecutable"]
    if not name or "/" in name:
        raise ValueError("invalid CFBundleExecutable")
    return info, (app / name).read_bytes()


def check_manifest(info):
    manifest = info["UIApplicationSceneManifest"]
    if manifest["UIApplicationSupportsMultipleScenes"] is not False:
        raise ValueError("UIApplicationSupportsMultipleScenes must be false")
    scenes = manifest["UISceneConfigurations"]["UIWindowSceneSessionRoleApplication"]
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("missing application scene configuration")
    for key, expected in (("UISceneClassName", "UIWindowScene"),
                          ("UISceneDelegateClassName", "SceneDelegate")):
        if scenes[0][key] != expected:
            raise ValueError(f"expected {key} = {expected}")
    return manifest


def check_executable(executable, sdk):
    build = subprocess.check_output(
        ["xcrun", "vtool", "-arch", "arm64", "-show-build", executable], text=True)
    fields = dict(re.findall(r"^\s*(platform|minos|sdk)\s+(\S+)", build, re.MULTILINE))
    if fields != {"platform": "IOS", "minos": "13.0", "sdk": sdk}:
        raise ValueError(f"expected arm64 iOS 13.0, SDK {sdk}, got {fields}")

    # Stripped builds can lack class symbols. Read actual class records, excluding
    # selector strings, protocol names and references to classes in other images.
    objc = subprocess.check_output(
        ["xcrun", "otool", "-arch", "arm64", "-ov", executable], text=True, errors="replace")
    classes = objc.partition(",__objc_classlist) section")[2].partition("Contents of (")[0]
    if not re.search(r"^        name[ \t]+0x[0-9a-fA-F]+[ \t]+SceneDelegate$", classes, re.MULTILINE):
        raise ValueError("SceneDelegate missing from arm64 Objective-C class list")


def validate(path, minimum_sdk):
    info, binary = read_app(path)
    manifest = check_manifest(info)
    match = re.fullmatch(r"iphoneos(\d+\.\d+(?:\.\d+)?)", info["DTSDKName"])
    if not match or int(match[1].split(".")[0]) < minimum_sdk:
        raise ValueError(f"expected iPhoneOS SDK >= {minimum_sdk}, got {info['DTSDKName']}")
    sdk = match[1]
    if info["MinimumOSVersion"] != "13.0":
        raise ValueError(f"expected MinimumOSVersion 13.0, got {info['MinimumOSVersion']}")
    with tempfile.TemporaryDirectory() as directory:
        executable = Path(directory) / "app"
        executable.write_bytes(binary)
        check_executable(executable, sdk)
    print(f"{path}: UIWindowScene / SceneDelegate, arm64 iOS 13.0, SDK {sdk}")
    return manifest, sdk


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path, help="device .app or .ipa")
    parser.add_argument("--reference", type=Path, help="template .app or .ipa before packaging")
    parser.add_argument("--minimum-sdk", type=int, default=0, help="minimum SDK major version")
    args = parser.parse_args()
    try:
        result = validate(args.artifact, args.minimum_sdk)
        if args.reference and result != validate(args.reference, args.minimum_sdk):
            raise ValueError("scene manifest or SDK changed during packaging")
    except (KeyError, OSError, ValueError, TypeError, zipfile.BadZipFile,
            plistlib.InvalidFileException, subprocess.CalledProcessError) as error:
        parser.exit(1, f"iOS scene validation failed: {error}\n")


if __name__ == "__main__":
    main()
