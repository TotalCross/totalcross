#!/usr/bin/env python3
#
# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

import hashlib
import json
import os
import subprocess
from io import BytesIO, StringIO
from pathlib import Path
import tempfile
import unittest
import zipfile
from unittest.mock import patch

import release_preparations as prep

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


class PreparationSelectionTests(unittest.TestCase):
    target = f"TotalCross-release-7.3.1-{COMMIT}"
    older = f"TotalCross-release-7.3.0-{'d' * 40}"

    def setUp(self):
        self.current = self.run_record(20)
        self.current["status"] = "in_progress"
        self.runs = [self.current]
        self.jobs = {}
        self.artifacts = {}
        env = patch.dict(os.environ, GITHUB_REPOSITORY="TotalCross/totalcross")
        env.start()
        self.addCleanup(env.stop)
        api = patch("subprocess.check_output", side_effect=self.api)
        api.start()
        self.addCleanup(api.stop)

    @staticmethod
    def run_record(rid):
        # Workflow HEAD may be newer than the tag commit it prepares.
        return dict(id=rid, head_branch="master", head_sha="e" * 40, run_attempt=1,
                    event="workflow_dispatch", path=".github/workflows/release.yml",
                    status="completed", conclusion="failure")

    def add(self, rid, name=None, copy=False):
        run = self.run_record(rid)
        self.runs.append(run)
        made, reused = ("skipped", "success") if copy else ("success", "skipped")
        steps = {prep.SIGN: made, prep.CREATE: made, prep.REUSE: reused,
                 prep.VALIDATE: reused, prep.VERIFY: "success", prep.UPLOAD: "success"}
        job = dict(id=rid * 10, run_id=rid, run_attempt=1, name=prep.PREPARE,
                   status="completed", conclusion="success",
                   started_at=f"2026-12-{rid:02}T12:00:00Z", completed_at=f"2026-12-{rid:02}T12:05:00Z",
                   steps=[dict(name=k, conclusion=v) for k, v in steps.items()])
        artifact = dict(id=rid * 100, name=name or self.target, expired=False, size_in_bytes=123,
                        expires_at="2099-01-01T00:00:00Z",
                        created_at=f"2026-12-{rid:02}T12:04:00Z", digest=f"sha256:{rid:064x}",
                        workflow_run=dict(id=rid, head_branch="master", head_sha=run["head_sha"]))
        self.jobs[rid] = [job]
        self.artifacts[rid] = [artifact]
        return run, job, artifact

    def api(self, cmd):
        self.assertEqual(cmd[:4], ["gh", "api", "--paginate", "--slurp"])
        path = cmd[-1].split("/actions/")[1]
        if path.startswith("workflows/"):
            self.assertIn("branch=master&event=workflow_dispatch", path)
            key, rows = "workflow_runs", self.runs
        else:
            _, rid, resource = path.split("/")
            if resource.startswith("jobs"):
                self.assertIn("filter=all", resource)
                key, rows = "jobs", self.jobs[int(rid)]
            else:
                key, rows = "artifacts", self.artifacts[int(rid)]
        # Force a page boundary after every row, including job and artifact pages.
        return json.dumps([{"total_count": len(rows), key: rows[i:i+1]}
                           for i in range(max(len(rows), 1))])

    def select(self):
        return prep.select(self.target, self.current["id"], self.current["run_attempt"])

    def test_730_and_its_reuploads_do_not_block_first_731(self):
        for i in range(7, 0, -1):
            self.add(i, self.older, copy=i != 1)
        self.artifacts[1][0]["expired"] = True
        self.assertEqual(self.select(), [])

    def test_legacy_failure_without_a_preparation(self):
        _, job, _ = self.add(1)
        job.update(name="Create Release", conclusion="failure", steps=[])
        self.artifacts[1].clear()
        self.assertEqual(self.select(), [])

    def test_first_exact_producer_even_when_later_jobs_failed(self):
        _, _, copy = self.add(4, copy=True)
        self.add(1, self.older)
        _, _, origin = self.add(2)
        self.assertEqual(self.select(), [origin, copy])

    def test_missing_original_never_promotes_copy(self):
        self.add(2, copy=True)
        with self.assertRaisesRegex(ValueError, "original"):
            self.select()
        self.add(1)
        self.artifacts[1].clear()
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.select()

    def test_expired_original_never_promotes_copy(self):
        self.add(1)[2]["expired"] = True
        self.add(2, copy=True)
        with self.assertRaisesRegex(ValueError, "Expired"):
            self.select()

    def test_conflicting_sha_and_malformed_identity(self):
        _, _, artifact = self.add(1)
        for name in (self.target[:-1] + "c", self.older + "-retry", "other", "TotalCross-release-7.3.0"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                artifact["name"] = name
                self.select()

    def test_independent_preparations_and_duplicate_uploads(self):
        _, _, first = self.add(1)
        self.add(2)[2]["digest"] = first["digest"]
        with self.assertRaisesRegex(ValueError, "original"):
            self.select()
        self.artifacts[1].append(dict(first, id=999))
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            self.select()

    def test_copy_must_follow_original_and_have_verified_reuse(self):
        self.add(2)
        _, job, item = self.add(1, copy=True)
        with self.assertRaisesRegex(ValueError, "predates"):
            self.select()
        item["name"] = self.older
        job["steps"] = [s for s in job["steps"] if s["name"] != prep.VALIDATE]
        with self.assertRaisesRegex(ValueError, "provenance"):
            self.select()

    def test_reject_bad_artifact_provenance(self):
        _, _, item = self.add(1)
        for change in (dict(workflow_run=dict(item["workflow_run"], id=2)),
                       dict(created_at="2025-01-01T00:00:00Z"), dict(expired=None),
                       dict(expires_at="2026-01-01T00:00:00Z"), dict(size_in_bytes=0), dict(digest="sha256:bad")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.artifacts[1] = [dict(item, **change)]
                self.select()

    def test_preserve_original_across_partial_reruns(self):
        run, job, item = self.add(1)
        run["run_attempt"] = 2
        repeated = dict(job, id=99, run_attempt=2)
        self.jobs[1].insert(0, repeated)
        self.assertEqual(self.select(), [item])
        repeated["completed_at"] = "2026-12-01T13:00:00Z"
        with self.assertRaisesRegex(ValueError, "Multiple"):
            self.select()

    def test_failed_retry_does_not_hide_success_or_missing_artifact(self):
        run, job, item = self.add(1)
        run["run_attempt"] = 2
        self.jobs[1].append(dict(job, id=98, run_attempt=2, conclusion="failure",
                                 steps=[dict(name=prep.UPLOAD, conclusion="skipped")]))
        self.assertEqual(self.select(), [item])
        self.artifacts[1].clear()
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.select()

    def test_current_run_retry_must_not_overwrite_its_own_upload(self):
        self.add(20)
        self.runs.pop()
        self.current["run_attempt"] = 2
        with self.assertRaisesRegex(ValueError, "new dispatch"):
            self.select()
        self.jobs[20][0].update(conclusion="failure", steps=[dict(name=prep.UPLOAD, conclusion="skipped")])
        self.artifacts[20].clear()
        self.assertEqual(self.select(), [])

    def test_incomplete_attempts_and_uncertain_upload(self):
        run, job, _ = self.add(1)
        run["run_attempt"] = 2
        with self.assertRaisesRegex(ValueError, "Missing preparation attempt"):
            self.select()
        run["run_attempt"] = 1
        job["conclusion"] = "failure"
        with self.assertRaisesRegex(ValueError, "Uncertain upload"):
            self.select()
        job["steps"] = []
        with self.assertRaisesRegex(ValueError, "Uncertain upload"):
            self.select()
        job["steps"] = [dict(name=prep.UPLOAD, conclusion="skipped")]
        with self.assertRaisesRegex(ValueError, "orphaned"):
            self.select()

    def test_fail_closed_on_bad_pages_or_api_faults(self):
        for response in ([], [{"total_count": 1, "jobs": []}],
                         [{"total_count": 2, "jobs": [{"id": 5}, {"id": 5}]}],
                         [{"total_count": 0, "jobs": []}, {"total_count": 1, "jobs": [{"id": 1}]}]):
            with self.subTest(response=response), patch("subprocess.check_output", return_value=json.dumps(response)):
                with self.assertRaises(ValueError):
                    prep.pages("runs/1/jobs", "jobs")
        with patch("subprocess.check_output", return_value="not JSON"), self.assertRaises(ValueError):
            self.select()
        with patch("subprocess.check_output", side_effect=subprocess.CalledProcessError(1, "gh")):
            with self.assertRaises(subprocess.CalledProcessError):
                self.select()

    def test_history_boundary_and_concurrency(self):
        with patch.object(prep, "pages", return_value=[{}] * 1000):
            with self.assertRaisesRegex(ValueError, "truncated"):
                self.select()
        run, _, _ = self.add(1)
        for status in ("in_progress", "waiting", "queued"):
            run["status"] = status
            with self.assertRaisesRegex(ValueError, "Concurrent"):
                self.select()
        self.runs.clear()
        with self.assertRaisesRegex(ValueError, "Current release"):
            self.select()

    def test_no_fresh_output_after_api_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "output"
            with patch.dict(os.environ, GITHUB_OUTPUT=str(output), ARTIFACT_NAME=self.target,
                            GITHUB_RUN_ID="20", GITHUB_RUN_ATTEMPT="1"):
                self.add(1)
                with patch("subprocess.check_output", side_effect=subprocess.CalledProcessError(1, "gh")):
                    with self.assertRaises(subprocess.CalledProcessError):
                        prep.main()
                self.assertFalse(output.exists())

    def test_reuse_is_pinned_to_original_and_checks_every_copy(self):
        _, _, copy = self.add(2, copy=True)
        _, _, original = self.add(1)
        archives = {}

        def pack(item, payload, name="release-manifest.json"):
            data = BytesIO()
            with zipfile.ZipFile(data, "w") as archive:
                archive.comment = str(item["id"]).encode()
                archive.writestr(name, payload)
            raw = data.getvalue()
            archives[item["id"]] = raw
            item.update(digest="sha256:" + hashlib.sha256(raw).hexdigest(), size_in_bytes=len(raw))

        def fetch(cmd, stdout, check):
            self.assertTrue(check)
            self.assertEqual(cmd[:2], ["gh", "api"])
            stdout.write(archives[int(cmd[-1].split("/")[-2])])

        def execute():
            with tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / "output"
                with patch.dict(os.environ, GITHUB_OUTPUT=str(output), ARTIFACT_NAME=self.target,
                                GITHUB_RUN_ID="20", GITHUB_RUN_ATTEMPT="1", RUNNER_TEMP=tmp, SOURCE_TREE=TREE):
                    with patch("subprocess.run", side_effect=fetch), patch("sys.stdout", new=StringIO()):
                        prep.main()
                self.assertEqual(output.read_text(), "run_id=1\n")
                self.assertEqual((Path(tmp) / "verified-preparation/release-manifest.json").read_bytes(), b"same")

        # Manifest validation itself is exercised with complete payloads above.
        with patch.object(prep, "validate_prepared_release") as validate:
            pack(original, b"same")
            pack(copy, b"same")
            self.assertNotEqual(original["digest"], copy["digest"])
            execute()
            self.assertEqual(validate.call_count, 2)
            self.assertEqual(validate.call_args.args[1:], ("7.3.1", "v7.3.1", COMMIT, TREE))
            pack(copy, b"changed")
            with self.assertRaisesRegex(ValueError, "Divergent"):
                execute()
            copy["digest"] = original["digest"]
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                execute()
            pack(copy, b"same", "../unsafe")
            with self.assertRaisesRegex(ValueError, "flat"):
                execute()


if __name__ == "__main__":
    unittest.main(verbosity=2)
