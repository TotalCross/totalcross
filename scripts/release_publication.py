#!/usr/bin/env python3
#
# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Shared checks for immutable, retry-safe TotalCross release publication."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
from typing import Iterable
from urllib.parse import urlsplit
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "provenance"))

from provenance.artifact_identity import (
    artifact_identity,
    validate_artifact_set,
    validate_identity,
)
from provenance.build_identity import is_git_object_id


VERSION_RE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+\Z")
RELEASE_STATES = {"PENDING", "VALIDATING", "VALIDATED", "PUBLISHING", "PUBLISHED", "FAILED"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _jar_manifest_attributes(path: Path) -> dict[str, str]:
    from provenance.artifact_identity import read_manifest_attributes

    with zipfile.ZipFile(path) as archive:
        name = next(
            (item for item in archive.namelist() if item.casefold() == "meta-inf/manifest.mf"),
            None,
        )
        if name is None:
            raise ValueError(f"JAR is missing META-INF/MANIFEST.MF: {path.name}")
        return read_manifest_attributes(archive.read(name))


def validate_source_attributes(
    attributes: dict[str, str], expected_commit: str, expected_tree: str
) -> None:
    if not is_git_object_id(expected_commit) or not is_git_object_id(expected_tree):
        raise ValueError("expected source commit and tree must be Git object IDs")
    actual_commit = attributes.get("totalcross-source-commit")
    actual_tree = attributes.get("totalcross-source-tree")
    if actual_commit != expected_commit:
        raise ValueError(
            f"SDK JAR source commit mismatch: expected {expected_commit}, got {actual_commit!r}"
        )
    if actual_tree != expected_tree:
        raise ValueError(
            f"SDK JAR source tree mismatch: expected {expected_tree}, got {actual_tree!r}"
        )
    if attributes.get("totalcross-source-dirty", "").casefold() != "false":
        raise ValueError("SDK JAR does not identify a clean source tree")


def _safe_extract(archive: zipfile.ZipFile, destination: Path) -> None:
    for entry in archive.infolist():
        path = PurePosixPath(entry.filename)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"SDK ZIP contains an unsafe path: {entry.filename!r}")
    archive.extractall(destination)


def validate_package_artifacts(
    version: str,
    source_commit: str,
    source_tree: str,
    repository: str,
    sdk_zip: Path,
    jars_dir: Path,
) -> None:
    if not VERSION_RE.fullmatch(version):
        raise ValueError(f"invalid release version: {version!r}")

    prefix = f"totalcross-sdk-{version}"
    main_jar = jars_dir / f"{prefix}.jar"
    sources_jar = jars_dir / f"{prefix}-sources.jar"
    javadoc_jar = jars_dir / f"{prefix}-javadoc.jar"
    for jar in (main_jar, sources_jar, javadoc_jar):
        if not jar.is_file():
            raise ValueError(f"missing release JAR: {jar.name}")
        with zipfile.ZipFile(jar) as archive:
            bad = archive.testzip()
            if bad:
                raise ValueError(f"{jar.name} has a corrupt ZIP entry: {bad}")

    attributes = _jar_manifest_attributes(main_jar)
    validate_source_attributes(attributes, source_commit, source_tree)
    main_identity = artifact_identity(main_jar)
    validate_identity(main_identity, repository, source_tree)

    with zipfile.ZipFile(sources_jar) as archive:
        if not any(name.endswith(".java") for name in archive.namelist()):
            raise ValueError(f"{sources_jar.name} contains no Java sources")
    with zipfile.ZipFile(javadoc_jar) as archive:
        if "index.html" not in archive.namelist():
            raise ValueError(f"{javadoc_jar.name} contains no index.html")

    with zipfile.ZipFile(sdk_zip) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"{sdk_zip.name} has a corrupt ZIP entry: {bad}")
        with tempfile.TemporaryDirectory(prefix="tc-release-sdk-") as temporary:
            root = Path(temporary)
            _safe_extract(archive, root)
            sdk_root = root / "TotalCross"
            packaged_main_jar = sdk_root / "dist" / f"{prefix}.jar"
            if not packaged_main_jar.is_file():
                raise ValueError(f"SDK ZIP is missing dist/{prefix}.jar")
            if sha256_file(packaged_main_jar) != sha256_file(main_jar):
                raise ValueError("SDK ZIP and JAR artifact contain different main JARs")

            identity_files = [
                path
                for path in (sdk_root / "dist").glob("totalcross-sdk*.jar")
                if "-sources" not in path.name.casefold()
                and "-javadoc" not in path.name.casefold()
            ]
            identity_files.extend(
                path
                for path in (sdk_root / "dist" / "vm").glob("*.tcz")
                if path.name.casefold() not in {"tcfont.tcz", "material icons.tcz"}
            )
            if not identity_files:
                raise ValueError("SDK ZIP contains no identity-bearing SDK payloads")
            identities = [artifact_identity(path) for path in identity_files]
            for identity in identities:
                validate_identity(identity, repository, source_tree)
            validate_artifact_set(identities)


def authorization_text(tag: str, commit: str) -> str:
    return f"PUBLISH {tag} {commit}"


def validate_publication_authorization(
    *,
    dry_run: bool,
    channels: list[str],
    ref_type: str,
    ref_name: str,
    tag: str,
    tag_commit: str,
    source_commit: str,
    authorization: str,
) -> bool:
    """Return true only when an actual channel write has exact tag approval."""
    if not channels or dry_run:
        return False
    if ref_type != "branch" or ref_name != "master":
        raise ValueError("production publication requires dispatching the reviewed master branch")
    if source_commit != tag_commit:
        raise ValueError("release tag and package source commits must match exactly")
    expected = authorization_text(tag, tag_commit)
    if authorization != expected:
        raise ValueError(f"type the exact authorization string: {expected}")
    return True


def existing_asset_action(existing_sha256: str | None, expected_sha256: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("expected SHA-256 must be 64 lowercase hexadecimal characters")
    if existing_sha256 is None:
        return "upload"
    if existing_sha256 != expected_sha256:
        raise ValueError("existing immutable release asset has a different SHA-256")
    return "skip"


def s3_put_action(status_code: str, expected_sha256: str, existing_sha256: str | None = None) -> str:
    if status_code == "200":
        return "uploaded"
    if status_code == "409":
        return "retry"
    if status_code == "412":
        if existing_sha256 is None:
            raise ValueError("S3 conditional PUT found an existing object but its hash was not checked")
        return existing_asset_action(existing_sha256, expected_sha256)
    raise ValueError(f"S3 conditional PUT returned HTTP {status_code}; refusing to continue")


def s3_content_type(key: str) -> str:
    name = PurePosixPath(key).name
    if name.endswith(".sha256"):
        return "text/plain; charset=utf-8"
    if name.endswith(".json"):
        return "application/json"
    if name.endswith(".zip"):
        return "application/zip"
    raise ValueError(f"unsupported S3 release object content type: {name!r}")


def s3_debug_summary(lines: Iterable[str], key: str) -> dict[str, str | None]:
    if not key or "\n" in key or "\r" in key:
        raise ValueError("S3 diagnostic key must be a non-empty single line")

    result: dict[str, str | None] = {
        "key": key,
        "endpoint": None,
        "signing_region": None,
        "http_status": None,
        "request_id": None,
        "error_code": None,
    }
    endpoint_pattern = re.compile(
        r"(?:url=|Endpoint provider result:\s*)(https?://[^\s,'\">]+)", re.IGNORECASE
    )
    signing_region_pattern = re.compile(
        r"\b\d{8}/([a-z0-9-]+)/s3/aws4_request\b", re.IGNORECASE
    )
    status_patterns = (
        re.compile(r"\bHTTPStatusCode['\"]?\s*:\s*['\"]?(\d{3})", re.IGNORECASE),
        re.compile(r"\bstatus_code\s*[:=]\s*['\"]?(\d{3})", re.IGNORECASE),
        re.compile(r"\bHTTP/\d(?:\.\d)?\"?\s+(\d{3})\b", re.IGNORECASE),
    )
    request_id_pattern = re.compile(
        r"(?:x-amz-request-id|RequestId)['\"]?\s*[:=]\s*['\"]?([A-Za-z0-9-]+)",
        re.IGNORECASE,
    )
    xml_request_id_pattern = re.compile(r"<RequestId>\s*([^<\s]+)", re.IGNORECASE)
    error_patterns = (
        re.compile(r"<Code>\s*([^<\s]+)", re.IGNORECASE),
        re.compile(r"An error occurred \(([^)]+)\)", re.IGNORECASE),
        re.compile(r"['\"]Code['\"]\s*:\s*['\"]([^'\"]+)", re.IGNORECASE),
    )
    status_by_error = {
        "AccessDenied": "403",
        "PreconditionFailed": "412",
        "ConditionalRequestConflict": "409",
    }

    for line in lines:
        endpoint_match = endpoint_pattern.search(line)
        if endpoint_match:
            parsed = urlsplit(endpoint_match.group(1))
            if parsed.scheme in {"http", "https"} and parsed.hostname:
                result["endpoint"] = f"{parsed.scheme}://{parsed.netloc}"

        region_match = signing_region_pattern.search(line)
        if region_match:
            result["signing_region"] = region_match.group(1)

        for pattern in status_patterns:
            status_match = pattern.search(line)
            if status_match:
                result["http_status"] = status_match.group(1)

        request_id_match = request_id_pattern.search(line) or xml_request_id_pattern.search(line)
        if request_id_match:
            result["request_id"] = request_id_match.group(1)

        for pattern in error_patterns:
            error_match = pattern.search(line)
            if error_match:
                result["error_code"] = error_match.group(1)

    if result["http_status"] is None and result["error_code"] in status_by_error:
        result["http_status"] = status_by_error[result["error_code"]]
    return result


def validate_github_release_snapshot(release: dict, tag: str, expected_notes: str) -> None:
    if not isinstance(release, dict):
        raise ValueError("GitHub Release response is not a JSON object")
    if release.get("tag_name") != tag:
        raise ValueError("GitHub Release tag does not match the selected tag")
    if release.get("draft") is not False:
        raise ValueError("GitHub Release is a draft or has no valid draft state")
    if release.get("body") != expected_notes:
        raise ValueError("GitHub Release notes differ from the tagged source notes")
    assets = release.get("assets")
    if not isinstance(assets, list):
        raise ValueError("GitHub Release response has no asset list")
    names = [asset.get("name") for asset in assets if isinstance(asset, dict)]
    if len(names) != len(assets) or len(names) != len(set(names)):
        raise ValueError("GitHub Release contains malformed or duplicate asset names")


def central_component_is_published(response: dict) -> bool:
    published = response.get("published")
    if type(published) is not bool:
        raise ValueError("Sonatype published-component response is malformed")
    return published


def central_coordinate_conflicts(
    deployments: list[dict], coordinate: str, version: str, expected_name: str
) -> list[dict]:
    prefix = f"totalcross-sdk-{version}"
    conflicts = []
    for row in deployments:
        name = row.get("deploymentName", "")
        if name == expected_name:
            continue
        components = row.get("deploymentComponents")
        same_coordinate = isinstance(components, list) and any(
            item.get("purl") == coordinate
            for item in components
            if isinstance(item, dict)
        )
        same_version_name = name == prefix or name.startswith(prefix + "-")
        if same_coordinate or same_version_name:
            conflicts.append(row)
    return conflicts


def central_state_action(state: str | None, authorized: bool) -> str:
    if state is None:
        return "upload"
    normalized = state.upper()
    if normalized not in RELEASE_STATES:
        raise ValueError(f"unknown Sonatype deployment state: {state!r}")
    if normalized in {"PENDING", "VALIDATING", "PUBLISHING"}:
        return "poll"
    if normalized == "VALIDATED":
        return "publish" if authorized else "await-authorization"
    if normalized == "PUBLISHED":
        return "verify-published"
    raise ValueError("Sonatype deployment is FAILED; inspect the Portal error before retrying")


def select_exact_deployment(deployments: list[dict], expected_name: str) -> dict | None:
    exact = [row for row in deployments if row.get("deploymentName") == expected_name]
    if len(exact) > 1:
        raise ValueError("multiple Sonatype deployments have the exact release identity")
    if exact and not exact[0].get("deploymentId"):
        raise ValueError("Sonatype deployment is missing its deployment ID")
    return exact[0] if exact else None


def verify_download(path: Path, expected_sha256: str) -> None:
    actual = sha256_file(path)
    if actual != expected_sha256:
        raise ValueError(
            f"download SHA-256 mismatch: expected {expected_sha256}, got {actual}"
        )


def s3_release_object_names(version: str) -> dict[str, str]:
    if not VERSION_RE.fullmatch(version):
        raise ValueError(f"invalid release version: {version!r}")
    major_minor = ".".join(version.split(".")[:2])
    zip_name = f"TotalCross-{version}.zip"
    manifest_name = f"TotalCross-{version}-manifest.json"
    return {
        "zip_name": zip_name,
        "zip_key": f"{major_minor}/{zip_name}",
        "zip_sidecar_name": f"{zip_name}.sha256",
        "zip_sidecar_key": f"{major_minor}/{zip_name}.sha256",
        "manifest_name": manifest_name,
        "manifest_key": f"{major_minor}/{manifest_name}",
        "manifest_sidecar_name": f"{manifest_name}.sha256",
        "manifest_sidecar_key": f"{major_minor}/{manifest_name}.sha256",
    }


def s3_versioned_manifest_sidecar(manifest_path: Path, version: str) -> str:
    names = s3_release_object_names(version)
    return f"{sha256_file(manifest_path)}  {names['manifest_name']}\n"


def central_bundle_version_dir(extracted_root: Path, version: str) -> Path:
    if not VERSION_RE.fullmatch(version):
        raise ValueError(f"invalid release version: {version!r}")
    coordinate_path = Path("com/totalcross/totalcross-sdk") / version
    candidates = (
        extracted_root / coordinate_path,
        extracted_root / "repository" / coordinate_path,
    )
    existing = [path for path in candidates if path.is_dir()]
    if len(existing) > 1:
        raise ValueError("Maven bundle contains ambiguous repository layouts")
    if not existing:
        raise ValueError("Maven bundle does not contain the expected signed files")
    return existing[0]


def _required_payloads(version: str, tag: str) -> set[str]:
    return {
        f"TotalCross-{version}.zip",
        f"totalcross-sdk-{version}.jar",
        f"totalcross-sdk-{version}-sources.jar",
        f"totalcross-sdk-{version}-javadoc.jar",
        f"totalcross-sdk-{version}.pom",
        f"totalcross-sdk-{version}-maven-central.zip",
        "central-bundle-manifest.json",
        f"RELEASE-NOTES-{tag}.md",
    }


def write_release_manifest(
    directory: Path, version: str, tag: str, source_commit: str, source_tree: str
) -> dict:
    if not VERSION_RE.fullmatch(version):
        raise ValueError(f"invalid release version: {version!r}")
    if not is_git_object_id(source_commit) or not is_git_object_id(source_tree):
        raise ValueError("release manifest source commit/tree must be Git object IDs")
    generated_names = {"release-manifest.json", "SHA256SUMS"}
    files = {
        path.name: path
        for path in directory.iterdir()
        if path.is_file()
        and path.name not in generated_names
        and not path.name.endswith(".sha256")
    }
    required = _required_payloads(version, tag)
    missing = sorted(required - set(files))
    unexpected = sorted(set(files) - required)
    if missing or unexpected:
        raise ValueError(f"release payload set mismatch: missing={missing}, unexpected={unexpected}")

    central_manifest = json.loads(files["central-bundle-manifest.json"].read_text(encoding="utf-8"))
    if central_manifest.get("sourceCommit") != source_commit:
        raise ValueError("Central bundle manifest source commit does not match the release")
    if central_manifest.get("sourceTree") != source_tree:
        raise ValueError("Central bundle manifest source tree does not match the release")
    bundle_name = f"totalcross-sdk-{version}-maven-central.zip"
    if central_manifest.get("bundleSha256") != sha256_file(files[bundle_name]):
        raise ValueError("Central bundle hash does not match its Central manifest")

    assets = {
        name: {"sizeBytes": path.stat().st_size, "sha256": sha256_file(path)}
        for name, path in sorted(files.items())
    }
    manifest = {
        "schemaVersion": 1,
        "tag": tag,
        "version": version,
        "coordinates": f"com.totalcross:totalcross-sdk:{version}",
        "source": {"commit": source_commit, "tree": source_tree},
        "assets": assets,
    }
    manifest_path = directory / "release-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    checksummed = [*sorted(files), manifest_path.name]
    for name in checksummed:
        digest = sha256_file(directory / name)
        (directory / f"{name}.sha256").write_text(f"{digest}  {name}\n", encoding="ascii")
    (directory / "SHA256SUMS").write_text(
        "".join(f"{sha256_file(directory / name)}  {name}\n" for name in checksummed),
        encoding="ascii",
    )
    validate_prepared_release(directory, version, tag, source_commit, source_tree)
    return manifest


def validate_prepared_release(
    directory: Path, version: str, tag: str, source_commit: str, source_tree: str
) -> None:
    manifest_path = directory / "release-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_identity = {
        "schemaVersion": 1,
        "tag": tag,
        "version": version,
        "coordinates": f"com.totalcross:totalcross-sdk:{version}",
        "source": {"commit": source_commit, "tree": source_tree},
    }
    for key, expected in expected_identity.items():
        if manifest.get(key) != expected:
            raise ValueError(f"prepared release manifest {key} does not match this run")

    required = _required_payloads(version, tag)
    assets = manifest.get("assets")
    if not isinstance(assets, dict) or set(assets) != required:
        raise ValueError("prepared release manifest has an unexpected asset set")

    central_path = directory / "central-bundle-manifest.json"
    central_manifest = json.loads(central_path.read_text(encoding="utf-8"))
    bundle_name = f"totalcross-sdk-{version}-maven-central.zip"
    if central_manifest.get("sourceCommit") != source_commit:
        raise ValueError("prepared Central manifest source commit does not match")
    if central_manifest.get("sourceTree") != source_tree:
        raise ValueError("prepared Central manifest source tree does not match")
    if central_manifest.get("bundleSha256") != sha256_file(directory / bundle_name):
        raise ValueError("prepared Central bundle does not match its manifest hash")

    checksummed = {*required, manifest_path.name}
    for name in required:
        path = directory / name
        if not path.is_file():
            raise ValueError(f"prepared release asset is missing: {name}")
        expected = assets[name]
        if not isinstance(expected, dict):
            raise ValueError(f"prepared release asset metadata is invalid: {name}")
        actual_sha = sha256_file(path)
        if expected.get("sha256") != actual_sha or expected.get("sizeBytes") != path.stat().st_size:
            raise ValueError(f"prepared release asset failed integrity validation: {name}")

    for name in checksummed:
        expected = sha256_file(directory / name)
        sidecar = (directory / f"{name}.sha256").read_text(encoding="ascii").split()
        if len(sidecar) != 2 or sidecar[0].lower() != expected or sidecar[1] != name:
            raise ValueError(f"prepared release SHA-256 sidecar is invalid: {name}")

    sums: dict[str, str] = {}
    for line in (directory / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        fields = line.split(maxsplit=1)
        if len(fields) != 2:
            raise ValueError("prepared SHA256SUMS contains a malformed line")
        digest, name = fields
        name = name.lstrip("*")
        if name in sums:
            raise ValueError(f"prepared SHA256SUMS contains a duplicate path: {name}")
        sums[name] = digest.lower()
    if set(sums) != checksummed:
        raise ValueError("prepared SHA256SUMS does not cover the exact release payload set")
    for name, expected in sums.items():
        if expected != sha256_file(directory / name):
            raise ValueError(f"prepared SHA256SUMS has an invalid hash for {name}")

    expected_files = checksummed | {"SHA256SUMS"} | {f"{name}.sha256" for name in checksummed}
    actual_files = {path.name for path in directory.iterdir() if path.is_file()}
    if actual_files != expected_files:
        raise ValueError(
            f"prepared release file set mismatch: missing={sorted(expected_files - actual_files)}, "
            f"unexpected={sorted(actual_files - expected_files)}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    manifest_parser = subparsers.add_parser("manifest")
    manifest_parser.add_argument("--directory", type=Path, required=True)
    manifest_parser.add_argument("--version", required=True)
    manifest_parser.add_argument("--tag", required=True)
    manifest_parser.add_argument("--source-commit", required=True)
    manifest_parser.add_argument("--source-tree", required=True)

    prepared_parser = subparsers.add_parser("validate-prepared")
    prepared_parser.add_argument("--directory", type=Path, required=True)
    prepared_parser.add_argument("--version", required=True)
    prepared_parser.add_argument("--tag", required=True)
    prepared_parser.add_argument("--source-commit", required=True)
    prepared_parser.add_argument("--source-tree", required=True)

    verify_parser = subparsers.add_parser("verify-file")
    verify_parser.add_argument("--path", type=Path, required=True)
    verify_parser.add_argument("--sha256", required=True)

    asset_parser = subparsers.add_parser("asset-action")
    asset_parser.add_argument("--expected-sha256", required=True)
    asset_parser.add_argument("--existing-sha256")

    s3_parser = subparsers.add_parser("s3-put-action")
    s3_parser.add_argument("--status", required=True)
    s3_parser.add_argument("--expected-sha256", required=True)
    s3_parser.add_argument("--existing-sha256")

    s3_names_parser = subparsers.add_parser("s3-object-names")
    s3_names_parser.add_argument("--version", required=True)

    s3_sidecar_parser = subparsers.add_parser("s3-manifest-sidecar")
    s3_sidecar_parser.add_argument("--version", required=True)
    s3_sidecar_parser.add_argument("--manifest", type=Path, required=True)

    s3_content_type_parser = subparsers.add_parser("s3-content-type")
    s3_content_type_parser.add_argument("--key", required=True)

    s3_debug_parser = subparsers.add_parser("s3-debug-summary")
    s3_debug_parser.add_argument("--key", required=True)

    central_dir_parser = subparsers.add_parser("central-bundle-version-dir")
    central_dir_parser.add_argument("--root", type=Path, required=True)
    central_dir_parser.add_argument("--version", required=True)

    github_release_parser = subparsers.add_parser("validate-github-release")
    github_release_parser.add_argument("--json", type=Path, required=True)
    github_release_parser.add_argument("--tag", required=True)
    github_release_parser.add_argument("--notes", type=Path, required=True)

    central_published_parser = subparsers.add_parser("central-published")
    central_published_parser.add_argument("--json", type=Path, required=True)

    central_parser = subparsers.add_parser("central-action")
    central_parser.add_argument("--state", default="MISSING")
    central_parser.add_argument("--authorized", action="store_true")

    deployment_parser = subparsers.add_parser("select-deployment")
    deployment_parser.add_argument("--expected-name", required=True)
    deployment_parser.add_argument("--input", type=Path, required=True)

    conflicts_parser = subparsers.add_parser("central-conflicts")
    conflicts_parser.add_argument("--input", type=Path, required=True)
    conflicts_parser.add_argument("--coordinate", required=True)
    conflicts_parser.add_argument("--version", required=True)
    conflicts_parser.add_argument("--expected-name", required=True)

    package_parser = subparsers.add_parser("validate-package")
    package_parser.add_argument("--version", required=True)
    package_parser.add_argument("--source-commit", required=True)
    package_parser.add_argument("--source-tree", required=True)
    package_parser.add_argument("--repository", required=True)
    package_parser.add_argument("--sdk-zip", type=Path, required=True)
    package_parser.add_argument("--jars-dir", type=Path, required=True)

    auth_parser = subparsers.add_parser("authorize")
    auth_parser.add_argument("--dry-run", action="store_true")
    auth_parser.add_argument("--channel", action="append", default=[])
    auth_parser.add_argument("--ref-type", required=True)
    auth_parser.add_argument("--ref-name", required=True)
    auth_parser.add_argument("--tag", required=True)
    auth_parser.add_argument("--tag-commit", required=True)
    auth_parser.add_argument("--source-commit", required=True)
    auth_parser.add_argument("--authorization", default="")

    args = parser.parse_args()
    try:
        if args.command == "manifest":
            result = write_release_manifest(
                args.directory, args.version, args.tag, args.source_commit, args.source_tree
            )
            print(json.dumps({"assets": len(result["assets"]), "source": result["source"]}, sort_keys=True))
        elif args.command == "validate-prepared":
            validate_prepared_release(
                args.directory, args.version, args.tag, args.source_commit, args.source_tree
            )
            print("Prepared release manifest, sidecars, and payload hashes verified")
        elif args.command == "verify-file":
            verify_download(args.path, args.sha256)
            print(f"SHA-256 verified: {args.path.name}")
        elif args.command == "asset-action":
            print(existing_asset_action(args.existing_sha256, args.expected_sha256))
        elif args.command == "s3-put-action":
            print(s3_put_action(args.status, args.expected_sha256, args.existing_sha256))
        elif args.command == "s3-object-names":
            print(json.dumps(s3_release_object_names(args.version), sort_keys=True))
        elif args.command == "s3-manifest-sidecar":
            print(s3_versioned_manifest_sidecar(args.manifest, args.version), end="")
        elif args.command == "s3-content-type":
            print(s3_content_type(args.key))
        elif args.command == "s3-debug-summary":
            print(json.dumps(s3_debug_summary(sys.stdin, args.key), sort_keys=True))
        elif args.command == "central-bundle-version-dir":
            print(central_bundle_version_dir(args.root, args.version))
        elif args.command == "validate-github-release":
            validate_github_release_snapshot(
                json.loads(args.json.read_text(encoding="utf-8")),
                args.tag,
                args.notes.read_text(encoding="utf-8"),
            )
            print("GitHub Release tag and notes match the exact source revision")
        elif args.command == "central-published":
            published = central_component_is_published(
                json.loads(args.json.read_text(encoding="utf-8"))
            )
            print("published" if published else "not-published")
        elif args.command == "central-action":
            state = None if args.state.upper() == "MISSING" else args.state
            print(central_state_action(state, args.authorized))
        elif args.command == "select-deployment":
            deployments = [
                json.loads(line)
                for line in args.input.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            result = select_exact_deployment(deployments, args.expected_name)
            if result is not None:
                print(json.dumps(result, sort_keys=True))
        elif args.command == "central-conflicts":
            deployments = [
                json.loads(line)
                for line in args.input.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            conflicts = central_coordinate_conflicts(
                deployments, args.coordinate, args.version, args.expected_name
            )
            for conflict in conflicts:
                print(json.dumps(conflict, sort_keys=True))
        elif args.command == "validate-package":
            validate_package_artifacts(
                args.version,
                args.source_commit,
                args.source_tree,
                args.repository,
                args.sdk_zip,
                args.jars_dir,
            )
            print("SDK ZIP and Maven JAR identities match the exact source commit/tree")
        else:
            authorized = validate_publication_authorization(
                dry_run=args.dry_run,
                channels=args.channel,
                ref_type=args.ref_type,
                ref_name=args.ref_name,
                tag=args.tag,
                tag_commit=args.tag_commit,
                source_commit=args.source_commit,
                authorization=args.authorization,
            )
            print("publication authorized" if authorized else "publication disabled")
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, json.JSONDecodeError) as error:
        print(f"release validation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
