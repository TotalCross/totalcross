#!/usr/bin/env python3
#
# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Find the original immutable preparation of one master release, including retries."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from release_publication import sha256_file, validate_prepared_release


PREPARE = "Prepare immutable release assets"
CREATE = "Create release manifest and SHA-256 sidecars"
SIGN = "Prepare and validate the Maven Central bundle"
REUSE = "Reuse the prepared artifact from its exact prior run"
VALIDATE = "Validate reused immutable prepared assets"
VERIFY = "Verify prepared release manifest and all SHA-256 sidecars"
UPLOAD = "Upload immutable prepared release assets"
NAME = re.compile(r"TotalCross-release-([0-9]+\.[0-9]+\.[0-9]+)-([0-9a-f]{40}|[0-9a-f]{64})")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pages(endpoint, field):
    """Never interpret a truncated list or an API error as an empty history."""
    url = f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/{endpoint}"
    url += ("&" if "?" in url else "?") + "per_page=100"
    response = subprocess.check_output(["gh", "api", "--paginate", "--slurp", url])
    data = json.loads(response)
    require(isinstance(data, list) and data, f"Missing pages for {field}")
    count = data[0]["total_count"]
    require(type(count) is int and count >= 0, f"Invalid {field} count")
    rows = []
    for page in data:
        require(page["total_count"] == count and isinstance(page[field], list),
                f"Inconsistent pages for {field}")
        rows.extend(page[field])
    ids = [row["id"] for row in rows]
    require(all(type(i) is int and i > 0 for i in ids), f"Invalid {field} ID")
    require(len(set(ids)) == len(rows) == count, f"Incomplete or duplicate {field}")
    return rows


def timestamp(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def producer(run, jobs, current):
    """Return the creation/reuse evidence, even when a later publication job failed."""
    rid = run["id"]
    attempts = run["run_attempt"] - int(current)
    seen = set()
    executions = set()
    for job in jobs:
        attempt = job["run_attempt"]
        require(job["run_id"] == rid and 1 <= attempt <= run["run_attempt"],
                f"Unexpected job provenance in run {rid}")
        if attempt > attempts:
            continue
        require(job["status"] == "completed", f"Incomplete job in run {rid}")
        if job["name"] != PREPARE:
            continue
        require(attempt not in seen, f"Duplicate preparation job in run {rid}")
        seen.add(attempt)
        steps = {step["name"]: step["conclusion"] for step in job["steps"]}
        require(len(steps) == len(job["steps"]), f"Duplicate steps in run {rid}")
        if job["conclusion"] != "success":
            require(job["conclusion"] in ("cancelled", "failure", "skipped", "timed_out")
                    and (steps.get(UPLOAD) == "skipped" or (not steps and job["conclusion"] == "skipped")),
                    f"Uncertain upload in run {rid}")
            continue
        require(steps.get(VERIFY) == steps.get(UPLOAD) == "success",
                f"Missing verified upload in run {rid}")
        evidence = tuple(steps.get(name) for name in (SIGN, CREATE, REUSE, VALIDATE))
        if evidence == ("success", "success", "skipped", "skipped"):
            reused = False
        elif evidence == ("skipped", "skipped", "success", "success"):
            reused = True
        else:
            raise ValueError(f"Cannot establish preparation provenance in run {rid}")
        # GitHub repeats unchanged jobs with new job IDs on partial reruns.
        executions.add((timestamp(job["started_at"]), timestamp(job["completed_at"]), reused))

    # The legacy, single-job workflow had no immutable preparation step.
    if not seen and len(jobs) == 1 and jobs[0]["name"] == "Create Release":
        require(jobs[0]["conclusion"] == "failure" and attempts == 1,
                f"Unknown legacy release in run {rid}")
        return None
    require(seen == set(range(1, attempts + 1)), f"Missing preparation attempt in run {rid}")
    require(len(executions) <= 1, f"Multiple preparation executions in run {rid}")
    return next(iter(executions), None)


def select(target, current_id, current_attempt):
    """Return the original followed by proven re-uploads. Only [] allows fresh signing."""
    identity = NAME.fullmatch(target)
    require(identity, "Invalid requested release identity")
    version = identity[1]
    runs = pages("workflows/release.yml/runs?branch=master&event=workflow_dispatch",
                 "workflow_runs")
    # GitHub caps filtered workflow run searches at 1,000 results.
    require(len(runs) < 1000, "Release history may be truncated at the search limit")
    originals, copies = [], []
    found_current = False
    for run in runs:
        rid = run["id"]
        current = rid == current_id
        require(run["path"] == ".github/workflows/release.yml"
                and run["head_branch"] == "master" and run["event"] == "workflow_dispatch"
                and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", run["head_sha"])
                and run["run_attempt"] >= 1, f"Unexpected release run {rid}")
        if current:
            found_current = True
            require(run["run_attempt"] == current_attempt, "Current attempt mismatch")
            if current_attempt == 1:
                continue
        else:
            require(run["status"] == "completed", f"Concurrent release run {rid}")

        job = producer(run, pages(f"runs/{rid}/jobs?filter=all", "jobs"), current)
        artifacts = pages(f"runs/{rid}/artifacts", "artifacts")
        if job is None and not artifacts:
            continue
        require(job is not None and len(artifacts) == 1,
                f"Missing, orphaned or ambiguous preparation in run {rid}")
        artifact = artifacts[0]
        source = artifact["workflow_run"]
        start, end, reused = job
        require(source["id"] == rid and source["head_branch"] == "master"
                and source["head_sha"] == run["head_sha"]
                and start <= timestamp(artifact["created_at"]) <= end,
                f"Artifact does not belong to the preparation in run {rid}")
        match = NAME.fullmatch(artifact["name"])
        require(match, f"Cannot identify release artifact in run {rid}")
        if match[1] != version:
            continue
        require(artifact["name"] == target, f"Conflicting commit for {version} in run {rid}")
        require(not current, "This run already prepared assets. Use a new dispatch to reuse them.")
        require(artifact["expired"] is False and artifact["size_in_bytes"] > 0
                and timestamp(artifact["expires_at"]) > datetime.now(timezone.utc)
                and re.fullmatch(r"sha256:[0-9a-f]{64}", artifact["digest"]),
                f"Expired or unverifiable preparation in run {rid}")
        (copies if reused else originals).append(artifact)

    require(found_current, "Current release run missing from history")
    if not originals and not copies:
        return []
    require(len(originals) == 1, "Expected exactly one original preparation")
    original = originals[0]
    require(all(a["created_at"] > original["created_at"] for a in copies),
            "Reuse predates the original preparation")
    return originals + copies


def download(artifact, root):
    """Pin the download to the immutable ID and verify the GitHub transport digest."""
    url = f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/artifacts/{artifact['id']}/zip"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "artifact.zip"
        with path.open("wb") as output:
            subprocess.run(["gh", "api", url], stdout=output, check=True)
        require(path.stat().st_size == artifact["size_in_bytes"]
                and "sha256:" + sha256_file(path) == artifact["digest"], "Artifact digest mismatch")
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            require(len(names) == len(set(names)) and all(Path(n).name == n and n != ".." for n in names),
                    "Expected unique, flat release assets")
            archive.extractall(root)


def materialize(artifacts, destination, version, commit, tree):
    # Re-uploading the same files can change ZIP headers and the outer digest.
    # Compare all payloads and sidecars, but only ever publish the original.
    for i, artifact in enumerate(artifacts):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) if i else destination
            download(artifact, root)
            validate_prepared_release(root, version, "v" + version, commit, tree)
            hashes = {p.name: sha256_file(p) for p in root.iterdir()}
            if i == 0:
                original = hashes
            else:
                require(hashes == original, f"Divergent release copy {artifact['id']}")


def main():
    target = os.environ["ARTIFACT_NAME"]
    selected = select(target, int(os.environ["GITHUB_RUN_ID"]), int(os.environ["GITHUB_RUN_ATTEMPT"]))
    run_id = ""
    if selected:
        version, commit = NAME.fullmatch(target).groups()
        destination = Path(os.environ["RUNNER_TEMP"]) / "verified-preparation"
        destination.mkdir()
        materialize(selected, destination, version, commit, os.environ["SOURCE_TREE"])
        run_id = selected[0]["workflow_run"]["id"]
        print(f"Verified original run {run_id}, artifact {selected[0]['id']} and {len(selected)-1} copies.")
    else:
        print("No previous preparation for this release.")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        print(f"run_id={run_id}", file=output)


if __name__ == "__main__":
    main()
