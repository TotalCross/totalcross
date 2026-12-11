#!/usr/bin/env python3
#
# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

import json
from io import StringIO
from pathlib import Path
import tempfile
import unittest

from release_publication import (
    authorization_text,
    central_component_is_published,
    central_bundle_version_dir,
    central_coordinate_conflicts,
    central_state_action,
    existing_asset_action,
    select_exact_deployment,
    s3_put_action,
    s3_content_type,
    s3_debug_summary,
    sha256_file,
    s3_release_object_names,
    s3_versioned_manifest_sidecar,
    validate_github_release_snapshot,
    validate_publication_authorization,
    validate_source_attributes,
    validate_prepared_release,
    verify_download,
    write_release_manifest,
)


COMMIT = "a" * 40
TREE = "b" * 40
TAG = "v7.3.0"


class ReleasePublicationTests(unittest.TestCase):
    def test_source_identity_requires_exact_commit_tree_and_clean_build(self):
        attributes = {
            "totalcross-source-commit": COMMIT,
            "totalcross-source-tree": TREE,
            "totalcross-source-dirty": "false",
        }
        validate_source_attributes(attributes, COMMIT, TREE)
        for key, value in (
            ("totalcross-source-commit", "c" * 40),
            ("totalcross-source-tree", "d" * 40),
            ("totalcross-source-dirty", "true"),
        ):
            with self.subTest(key=key):
                changed = dict(attributes)
                changed[key] = value
                with self.assertRaises(ValueError):
                    validate_source_attributes(changed, COMMIT, TREE)

    def test_publication_requires_master_and_exact_tag_source_authorization(self):
        args = {
            "dry_run": False,
            "channels": ["s3"],
            "ref_type": "branch",
            "ref_name": "master",
            "tag": TAG,
            "tag_commit": COMMIT,
            "source_commit": COMMIT,
            "authorization": authorization_text(TAG, COMMIT),
        }
        self.assertTrue(validate_publication_authorization(**args))
        self.assertFalse(
            validate_publication_authorization(**{**args, "dry_run": True})
        )
        self.assertFalse(
            validate_publication_authorization(**{**args, "channels": []})
        )
        for changes in (
            {"ref_type": "tag"},
            {"ref_name": "release/7.3.0-preparation"},
            {"tag_commit": "c" * 40},
            {"source_commit": "d" * 40},
            {"authorization": "approve"},
        ):
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    validate_publication_authorization(**{**args, **changes})

    def test_existing_immutable_asset_is_uploaded_skipped_or_rejected(self):
        digest = "1" * 64
        self.assertEqual(existing_asset_action(None, digest), "upload")
        self.assertEqual(existing_asset_action(digest, digest), "skip")
        with self.assertRaisesRegex(ValueError, "different SHA-256"):
            existing_asset_action("2" * 64, digest)
        with self.assertRaises(ValueError):
            existing_asset_action(None, "bad")

    def test_s3_conditional_put_never_overwrites_and_reconciles_existing_objects(self):
        digest = "1" * 64
        self.assertEqual(s3_put_action("200", digest), "uploaded")
        self.assertEqual(s3_put_action("409", digest), "retry")
        self.assertEqual(s3_put_action("412", digest, digest), "skip")
        with self.assertRaisesRegex(ValueError, "hash was not checked"):
            s3_put_action("412", digest)
        with self.assertRaisesRegex(ValueError, "different SHA-256"):
            s3_put_action("412", digest, "2" * 64)
        for status in ("403", "404", "500", "000"):
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, "refusing"):
                s3_put_action(status, digest)

    def test_s3_objects_use_explicit_content_types(self):
        self.assertEqual(s3_content_type("7.3/TotalCross-7.3.0.zip"), "application/zip")
        self.assertEqual(
            s3_content_type("7.3/TotalCross-7.3.0-manifest.json"), "application/json"
        )
        self.assertEqual(
            s3_content_type("7.3/TotalCross-7.3.0.zip.sha256"),
            "text/plain; charset=utf-8",
        )
        self.assertEqual(
            s3_content_type("7.3/TotalCross-7.3.0-manifest.json.sha256"),
            "text/plain; charset=utf-8",
        )
        with self.assertRaisesRegex(ValueError, "unsupported"):
            s3_content_type("7.3/unexpected.bin")

    def test_s3_debug_summary_extracts_diagnostics_without_credentials(self):
        debug = StringIO(
            "\n".join(
                (
                    "Endpoint provider result: "
                    "https://totalcross-release.s3.us-west-2.amazonaws.com",
                    "Sending http request: <AWSPreparedRequest "
                    "url=https://totalcross-release.s3.us-west-2.amazonaws.com/7.3/TotalCross-7.3.0.zip, "
                    "headers={'Authorization': 'AWS4-HMAC-SHA256 Credential=AKIAEXAMPLE/20261211/"
                    "us-west-2/s3/aws4_request, SignedHeaders=host, Signature=SIGNATURESECRET', "
                    "'X-Amz-Security-Token': 'SESSIONSECRET'}>",
                    "Response: {'ResponseMetadata': {'HTTPStatusCode': 403, "
                    "'HTTPHeaders': {'x-amz-request-id': 'REQUEST-123'}}, "
                    "'Error': {'Code': 'AccessDenied'}}",
                )
            )
        )
        summary = s3_debug_summary(debug, "7.3/TotalCross-7.3.0.zip")
        self.assertEqual(
            summary["endpoint"], "https://totalcross-release.s3.us-west-2.amazonaws.com"
        )
        self.assertEqual(summary["signing_region"], "us-west-2")
        self.assertEqual(summary["http_status"], "403")
        self.assertEqual(summary["request_id"], "REQUEST-123")
        self.assertEqual(summary["error_code"], "AccessDenied")
        serialized = json.dumps(summary)
        for secret_marker in (
            "AKIAEXAMPLE",
            "SIGNATURESECRET",
            "SESSIONSECRET",
            "Authorization",
        ):
            self.assertNotIn(secret_marker, serialized)

        inferred = s3_debug_summary(
            StringIO("An error occurred (AccessDenied) during PutObject"),
            "7.3/TotalCross-7.3.0.zip",
        )
        self.assertEqual(inferred["http_status"], "403")

    def test_s3_release_keys_are_patch_specific_under_major_minor_prefix(self):
        expected = {
            "zip_name": "TotalCross-7.3.0.zip",
            "zip_key": "7.3/TotalCross-7.3.0.zip",
            "zip_sidecar_name": "TotalCross-7.3.0.zip.sha256",
            "zip_sidecar_key": "7.3/TotalCross-7.3.0.zip.sha256",
            "manifest_name": "TotalCross-7.3.0-manifest.json",
            "manifest_key": "7.3/TotalCross-7.3.0-manifest.json",
            "manifest_sidecar_name": "TotalCross-7.3.0-manifest.json.sha256",
            "manifest_sidecar_key": "7.3/TotalCross-7.3.0-manifest.json.sha256",
        }
        self.assertEqual(s3_release_object_names("7.3.0"), expected)
        next_patch = s3_release_object_names("7.3.1")
        self.assertTrue(
            all(
                next_patch[key].startswith("7.3/")
                for key in ("zip_key", "zip_sidecar_key", "manifest_key", "manifest_sidecar_key")
            )
        )
        self.assertNotEqual(expected["manifest_key"], next_patch["manifest_key"])
        with self.assertRaisesRegex(ValueError, "invalid release version"):
            s3_release_object_names("7.3")

    def test_versioned_s3_manifest_sidecar_names_the_published_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            manifest = Path(temporary) / "release-manifest.json"
            manifest.write_bytes(b"release manifest contents")
            sidecar = s3_versioned_manifest_sidecar(manifest, "7.3.0")
            self.assertEqual(
                sidecar,
                f"{sha256_file(manifest)}  TotalCross-7.3.0-manifest.json\n",
            )
            self.assertNotIn("release-manifest.json", sidecar)

    def test_central_bundle_layout_finds_root_and_legacy_repository_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            root_layout = root / "root-layout"
            wrapped_layout = root / "wrapped-layout"
            root_version = root_layout / "com/totalcross/totalcross-sdk/7.3.0"
            wrapped_version = (
                wrapped_layout / "repository/com/totalcross/totalcross-sdk/7.3.0"
            )
            root_version.mkdir(parents=True)
            wrapped_version.mkdir(parents=True)
            self.assertEqual(central_bundle_version_dir(root_layout, "7.3.0"), root_version)
            self.assertEqual(central_bundle_version_dir(wrapped_layout, "7.3.0"), wrapped_version)
            (wrapped_layout / "com/totalcross/totalcross-sdk/7.3.0").mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                central_bundle_version_dir(wrapped_layout, "7.3.0")
            with self.assertRaisesRegex(ValueError, "expected signed files"):
                central_bundle_version_dir(root / "missing", "7.3.0")

    def test_github_release_snapshot_requires_exact_tag_notes_and_unique_assets(self):
        release = {
            "tag_name": TAG,
            "draft": False,
            "body": "release notes\n",
            "assets": [{"name": "sdk.zip"}],
        }
        validate_github_release_snapshot(release, TAG, "release notes\n")
        invalid = (
            {**release, "tag_name": "v7.2.2"},
            {**release, "draft": True},
            {**release, "body": "different notes"},
            {**release, "assets": [{"name": "same"}, {"name": "same"}]},
            {**release, "assets": [None]},
        )
        for snapshot in invalid:
            with self.subTest(snapshot=snapshot), self.assertRaises(ValueError):
                validate_github_release_snapshot(snapshot, TAG, "release notes\n")
        with self.assertRaisesRegex(ValueError, "JSON object"):
            validate_github_release_snapshot([], TAG, "release notes\n")

    def test_sonatype_published_response_requires_a_boolean(self):
        self.assertTrue(central_component_is_published({"published": True}))
        self.assertFalse(central_component_is_published({"published": False}))
        for response in ({}, {"published": "true"}, {"published": 1}):
            with self.subTest(response=response), self.assertRaisesRegex(ValueError, "malformed"):
                central_component_is_published(response)

    def test_central_conflicts_include_unindexed_release_names_and_exact_coordinates(self):
        expected_name = "totalcross-sdk-7.3.0-sha256-" + "1" * 64
        coordinate = "pkg:maven/com.totalcross/totalcross-sdk@7.3.0"
        by_name = {"deploymentName": "totalcross-sdk-7.3.0-sha256-" + "2" * 64}
        by_coordinate = {
            "deploymentName": "unrelated-name",
            "deploymentComponents": [{"purl": coordinate}],
        }
        unrelated = {"deploymentName": "totalcross-sdk-7.2.2-sha256-" + "3" * 64}
        expected = {"deploymentName": expected_name, "deploymentComponents": None}
        conflicts = central_coordinate_conflicts(
            [by_name, by_coordinate, unrelated, expected],
            coordinate,
            "7.3.0",
            expected_name,
        )
        self.assertEqual(conflicts, [by_name, by_coordinate])

    def test_central_retry_states_never_reupload_or_republish_active_deployments(self):
        self.assertEqual(central_state_action(None, True), "upload")
        self.assertEqual(central_state_action("PENDING", True), "poll")
        self.assertEqual(central_state_action("VALIDATING", True), "poll")
        self.assertEqual(central_state_action("VALIDATED", False), "await-authorization")
        self.assertEqual(central_state_action("VALIDATED", True), "publish")
        self.assertEqual(central_state_action("PUBLISHING", True), "poll")
        self.assertEqual(central_state_action("PUBLISHED", True), "verify-published")
        with self.assertRaisesRegex(ValueError, "FAILED"):
            central_state_action("FAILED", True)
        with self.assertRaisesRegex(ValueError, "unknown"):
            central_state_action("UNKNOWN", True)

    def test_sonatype_name_filter_is_checked_for_exact_identity_and_ambiguity(self):
        deployment = {"deploymentId": "abc", "deploymentName": "sdk-7.3.0-" + "1" * 64}
        self.assertEqual(
            select_exact_deployment(
                [{**deployment, "deploymentName": deployment["deploymentName"] + "-retry"}, deployment],
                deployment["deploymentName"],
            ),
            deployment,
        )
        self.assertIsNone(select_exact_deployment([], deployment["deploymentName"]))
        with self.assertRaisesRegex(ValueError, "deployment ID"):
            select_exact_deployment(
                [{"deploymentName": deployment["deploymentName"]}],
                deployment["deploymentName"],
            )
        with self.assertRaisesRegex(ValueError, "multiple"):
            select_exact_deployment([deployment, deployment], deployment["deploymentName"])

    def test_download_hash_verification_checks_actual_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "download.zip"
            path.write_bytes(b"public download")
            expected = sha256_file(path)
            verify_download(path, expected)
            with self.assertRaisesRegex(ValueError, "mismatch"):
                verify_download(path, "0" * 64)

    def test_manifest_binds_all_release_payloads_and_sidecars_to_one_revision(self):
        version = "7.3.0"
        bundle_name = f"totalcross-sdk-{version}-maven-central.zip"
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            payload_names = {
                f"TotalCross-{version}.zip",
                f"totalcross-sdk-{version}.jar",
                f"totalcross-sdk-{version}-sources.jar",
                f"totalcross-sdk-{version}-javadoc.jar",
                f"totalcross-sdk-{version}.pom",
                bundle_name,
                f"RELEASE-NOTES-{TAG}.md",
            }
            for name in payload_names:
                (directory / name).write_bytes(name.encode("utf-8"))
            central_bundle_sha = sha256_file(directory / bundle_name)
            (directory / "central-bundle-manifest.json").write_text(
                json.dumps(
                    {
                        "sourceCommit": COMMIT,
                        "sourceTree": TREE,
                        "bundleSha256": central_bundle_sha,
                    }
                ),
                encoding="utf-8",
            )

            result = write_release_manifest(directory, version, TAG, COMMIT, TREE)
            self.assertEqual(result["source"], {"commit": COMMIT, "tree": TREE})
            self.assertEqual(set(result["assets"]), payload_names | {"central-bundle-manifest.json"})
            self.assertTrue((directory / "release-manifest.json.sha256").is_file())
            self.assertTrue((directory / "SHA256SUMS").is_file())
            validate_prepared_release(directory, version, TAG, COMMIT, TREE)
            self.assertEqual(
                sha256_file(directory / "TotalCross-7.3.0.zip"),
                result["assets"]["TotalCross-7.3.0.zip"]["sha256"],
            )
            # Re-running over generated files remains deterministic and safe.
            self.assertEqual(
                write_release_manifest(directory, version, TAG, COMMIT, TREE), result
            )
            (directory / "TotalCross-7.3.0.zip").write_bytes(b"altered")
            with self.assertRaisesRegex(ValueError, "integrity"):
                validate_prepared_release(directory, version, TAG, COMMIT, TREE)

    def test_manifest_rejects_central_provenance_or_bundle_hash_mismatch(self):
        version = "7.3.0"
        bundle_name = f"totalcross-sdk-{version}-maven-central.zip"
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            for name in (
                f"TotalCross-{version}.zip",
                f"totalcross-sdk-{version}.jar",
                f"totalcross-sdk-{version}-sources.jar",
                f"totalcross-sdk-{version}-javadoc.jar",
                f"totalcross-sdk-{version}.pom",
                bundle_name,
                f"RELEASE-NOTES-{TAG}.md",
            ):
                (directory / name).write_bytes(name.encode("utf-8"))
            (directory / "central-bundle-manifest.json").write_text(
                json.dumps(
                    {
                        "sourceCommit": "c" * 40,
                        "sourceTree": TREE,
                        "bundleSha256": sha256_file(directory / bundle_name),
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "source commit"):
                write_release_manifest(directory, version, TAG, COMMIT, TREE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
