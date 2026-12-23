"""Trusted default-branch writeback policy. Never run candidate repository code here."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import zipfile

REPOS = {"pedropaulofb/health-ri-metadata", "Health-RI/health-ri-metadata"}
CANDIDATE = "linkml-writeback-candidate"
WORKFLOW = {"workflow_dispatch": "ci.yml", "pull_request": "pr-regenerate.yml"}
EXACT_FILES = {
    "Formalisation(shacl)/Core/Properties.yaml",
    "Formalisation(shacl)/Reference/ValidationShape/HRI-Reference-Datamodel-shapes.ttl",
    "dist/linkml/reference-shacl-manifest.json",
    "Formalisation(shacl)/Core/ValidationShape/HRI-Datamodel-shapes.ttl",
    "dist/linkml/consolidated-reference.yaml", "dist/linkml/derived-fdp.yaml",
    "dist/linkml/release-manifest.json", "dist/excel/Health-RI_Reference.xlsx",
    "dist/diagrams/manifest.json",
}


def approved_branch(branch, allowed):
    return (branch in allowed and branch not in {"main", "master", "develop"}
            and not branch.startswith("linkml/phase-")
            and branch not in {"linkml/diagram-generation", "linkml/excel-export",
                               "linkml/automated-regeneration"}
            and branch.startswith(("linkml/", "feat/"))
            and re.fullmatch(r"[A-Za-z0-9._/-]+", branch) is not None
            and subprocess.run(["git", "check-ref-format", "refs/heads/" + branch],
                               capture_output=True).returncode == 0)


def gh_json(path, **fields):
    cmd = ["gh", "api", "--method", "GET", path]
    for key, value in fields.items():
        cmd += ["-f", f"{key}={value}"]
    return json.loads(subprocess.check_output(cmd))


def authorize(repo, run, branches, actors, bot, api=gh_json):
    """Return exact authorized candidate metadata, or None for a safe no-op."""
    event = run.get("event")
    sha, branch = run.get("head_sha", ""), run.get("head_branch", "")
    actor = (run.get("actor") or {}).get("login")
    triggering = (run.get("triggering_actor") or {}).get("login")
    if (repo not in REPOS or run.get("conclusion") != "success" or event not in WORKFLOW
            or (run.get("head_repository") or {}).get("full_name") != repo
            or not re.fullmatch(r"[0-9a-f]{40}", sha or "")
            or not approved_branch(branch or "", branches) or actor not in actors
            or triggering not in actors or not bot or bot in {actor, triggering}):
        return None
    run_id = run.get("id")
    if not isinstance(run_id, int) or run_id < 1:
        return None
    prefix = f"repos/{repo}"
    workflow = api(f"{prefix}/actions/workflows/{WORKFLOW[event]}")
    if run.get("workflow_id") != workflow.get("id"):
        return None
    if api(f"{prefix}/git/ref/heads/{branch}")["object"]["sha"] != sha:
        return None
    if event == "pull_request":
        targets = {"develop"} if repo.startswith("Health-RI/") else {"develop", "feat/linkml-ssot-migration"}
        pull_requests = api(f"{prefix}/pulls", state="open", head=f"{repo.split('/')[0]}:{branch}", per_page="100")
        matches = [p for p in pull_requests if p["base"]["ref"] in targets
                   and p["base"]["repo"]["full_name"] == repo
                   and (p["head"].get("repo") or {}).get("full_name") == repo
                   and p["head"]["ref"] == branch and p["head"]["sha"] == sha
                   and p["user"]["login"] in actors]
        if len(matches) != 1:
            return None
    artifacts = api(f"{prefix}/actions/runs/{run_id}/artifacts", per_page="100")
    if artifacts["total_count"] > 100:
        raise ValueError("Too many artifacts to verify")
    candidates = [a for a in artifacts["artifacts"] if a["name"] == CANDIDATE and not a["expired"]]
    if not candidates:
        return None  # preview or already synchronized
    if len(candidates) != 1 or not isinstance(candidates[0]["id"], int):
        raise ValueError("Ambiguous candidate artifact")
    return {"sha": sha, "branch": branch, "artifact_id": candidates[0]["id"]}


def publication(path):
    p = PurePosixPath(path)
    if p.as_posix() != path or p.is_absolute() or ".." in p.parts or "\\" in path:
        return False
    return (path in EXACT_FILES
            or (p.parent.as_posix() in {"Formalisation(shacl)/Core/PiecesShape",
                                        "Formalisation(shacl)/Core/FairDataPointShape",
                                        "Formalisation(shacl)/Reference/PiecesShape"} and p.suffix == ".ttl")
            or (path.startswith("dist/diagrams/") and p.suffix == ".svg")
            or (p.parent.as_posix() == "docs/src/property" and p.suffix == ".html"))


def stage_candidate(root, archive):
    """Read an artifact as data only, validate every path before modifying any file."""
    root = root.resolve()
    tracked = {}
    for entry in subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=root).split(b"\0"):
        if entry:
            meta, name = entry.split(b"\t", 1)
            tracked[name.decode()] = meta.split()[0]
    with zipfile.ZipFile(archive) as z:
        files = {}
        if len(z.infolist()) > 1000 or sum(i.file_size for i in z.infolist()) > 100 * 1024 * 1024:
            raise ValueError("Candidate exceeds permitted size")
        for item in z.infolist():
            if item.is_dir():
                continue  # never extract directory entries
            path = item.filename
            mode = (item.external_attr >> 16) & 0xFFFF
            target = root / path
            if (not publication(path) or tracked.get(path) != b"100644" or path in files
                    or stat.S_IFMT(mode) not in (0, stat.S_IFREG)
                    or target.resolve() != target or not target.is_file()):
                raise ValueError(f"Unauthorized writeback path: {path}")
            files[path] = z.read(item)
    if not files:
        raise ValueError("Empty writeback candidate")
    for path, data in files.items():
        (root / path).write_bytes(data)
    subprocess.run(["git", "add", "--", *files], cwd=root, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("authorize")
    stage = sub.add_parser("stage")
    stage.add_argument("root", type=Path)
    stage.add_argument("archive", type=Path)
    args = parser.parse_args()
    if args.command == "stage":
        stage_candidate(args.root, args.archive)
        return
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    result = authorize(os.environ["GITHUB_REPOSITORY"], event["workflow_run"],
                       set(os.environ.get("ALLOWED_BRANCHES", "").split(",")),
                       set(os.environ.get("ALLOWED_ACTORS", "").split(",")),
                       os.environ.get("BOT_LOGIN", ""))
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print(f"authorized={'true' if result else 'false'}", file=out)
        if result:
            for k, v in result.items():
                print(f"{k}={v}", file=out)
    print("Candidate authorized" if result else "No authorized candidate; no writeback")


if __name__ == "__main__":
    main()
