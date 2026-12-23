from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.linkml_migration.workflow_writeback import authorize, approved_branch, stage_candidate

SHA = "a" * 40
BRANCH = "feat/linkml-ssot-migration"
ACTOR = "maintainer"
BOT = "app[bot]"


def data(repo, event):
    run = {"id": 12, "event": event, "conclusion": "success", "workflow_id": 34,
           "head_repository": {"full_name": repo}, "head_sha": SHA, "head_branch": BRANCH,
           "actor": {"login": ACTOR}, "triggering_actor": {"login": ACTOR}}
    pr = {"base": {"ref": "develop", "repo": {"full_name": repo}},
          "head": {"sha": SHA, "ref": BRANCH, "repo": {"full_name": repo}}, "user": {"login": ACTOR}}
    responses = {"workflow": {"id": 34}, "ref": {"object": {"sha": SHA}}, "pulls": [pr],
                 "artifacts": {"total_count": 1, "artifacts": [{"id": 56, "name": "linkml-writeback-candidate", "expired": False}]}}
    def api(path, **kwargs):
        if "/workflows/" in path:
            assert path.endswith("ci.yml" if event == "workflow_dispatch" else "pr-regenerate.yml")
            return responses["workflow"]
        if "/git/ref/" in path:
            return responses["ref"]
        if path.endswith("/pulls"):
            return responses["pulls"]
        if path.endswith("/artifacts"):
            return responses["artifacts"]
        raise AssertionError(path)
    return run, responses, api


@pytest.mark.parametrize("repo", ["pedropaulofb/health-ri-metadata", "Health-RI/health-ri-metadata"])
@pytest.mark.parametrize("event", ["workflow_dispatch", "pull_request"])
def test_authorized_candidate(repo, event):
    run, _, api = data(repo, event)
    assert authorize(repo, run, {BRANCH}, {ACTOR}, BOT, api) == {"sha": SHA, "branch": BRANCH, "artifact_id": 56}


@pytest.mark.parametrize("branch", ["main", "master", "develop", "linkml/phase-5-cutover", "linkml/diagram-generation", "linkml/excel-export", "linkml/automated-regeneration", "feat/bad..name", "feat/x\nfoo", "release/2.1.0"])
def test_protected_or_invalid_branch(branch):
    assert not approved_branch(branch, {branch})


@pytest.mark.parametrize("failure", ["external", "actor", "rerun", "bot", "branch", "workflow", "stale", "closed", "wrong_base", "wrong_author", "preview", "expired", "failed", "push"])
def test_denials(failure):
    repo = "Health-RI/health-ri-metadata"
    run, responses, api = data(repo, "pull_request")
    branches = {BRANCH}
    if failure == "external": run["head_repository"]["full_name"] = "external/health-ri-metadata"
    if failure == "actor": run["actor"]["login"] = "someone"
    if failure == "rerun": run["triggering_actor"]["login"] = "someone"
    if failure == "bot": run["actor"]["login"] = BOT
    if failure == "branch": branches = set()
    if failure == "workflow": run["workflow_id"] = 999
    if failure == "stale": responses["ref"]["object"]["sha"] = "b" * 40
    if failure == "closed": responses["pulls"] = []
    if failure == "wrong_base": responses["pulls"][0]["base"]["ref"] = BRANCH
    if failure == "wrong_author": responses["pulls"][0]["user"]["login"] = "someone"
    if failure == "preview": responses["artifacts"]["artifacts"][0]["name"] = "selected-linkml-publications"
    if failure == "expired": responses["artifacts"]["artifacts"][0]["expired"] = True
    if failure == "failed": run["conclusion"] = "failure"
    if failure == "push": run["event"] = "push"
    assert authorize(repo, run, branches, {ACTOR, BOT}, BOT, api) is None


@pytest.fixture
def candidate(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    files = ["dist/linkml/derived-fdp.yaml", "docs/src/property/example.html", "schema/common.yaml"]
    for name in files:
        f = root / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("old")
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    return root, tmp_path / "candidate.zip", files


def test_stage_only_generated(candidate):
    root, archive, files = candidate
    with zipfile.ZipFile(archive, "w") as z:
        for path in files[:2]: z.writestr(path, "new")
    stage_candidate(root, archive)
    assert [(root / p).read_text() for p in files] == ["new", "new", "old"]


def test_stage_reference_publications(candidate):
    root, archive, _ = candidate
    paths = ["Formalisation(shacl)/Reference/PiecesShape/hriref-dataset.ttl",
             "Formalisation(shacl)/Reference/ValidationShape/HRI-Reference-Datamodel-shapes.ttl",
             "dist/linkml/reference-shacl-manifest.json"]
    for path in paths:
        f = root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("old")
    subprocess.run(["git", "add", "--", *paths], cwd=root, check=True)
    with zipfile.ZipFile(archive, "w") as z:
        for path in paths:
            z.writestr(path, "new")
    stage_candidate(root, archive)
    assert [(root / path).read_text() for path in paths] == ["new"] * 3



@pytest.mark.parametrize("bad", ["schema/common.yaml", "../escape", "dist/linkml/unknown.yaml", "docs/src/property/untracked.html", ".github/workflows/ci.yml",
                                  "Formalisation(shacl)/Reference/PiecesShape/hriref-untracked.ttl",
                                  "Formalisation(shacl)/Reference/Properties.yaml",
                                  "dist/linkml/reference-shacl-manifest.json"])
def test_stage_rejects_before_any_write(candidate, bad):
    root, archive, files = candidate
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(files[0], "new")
        z.writestr(bad, "malicious")
    with pytest.raises(ValueError, match="Unauthorized"):
        stage_candidate(root, archive)
    assert (root / files[0]).read_text() == "old"


def test_stage_rejects_symlink(candidate):
    root, archive, files = candidate
    (root / files[1]).unlink()
    (root / files[1]).symlink_to(root / files[2])
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(files[0], "new")
        z.writestr(files[1], "malicious")
    with pytest.raises(ValueError, match="Unauthorized"):
        stage_candidate(root, archive)
    assert (root / files[0]).read_text() == "old"
    assert (root / files[2]).read_text() == "old"


def test_workflow_trust_split():
    workflows = Path(__file__).resolve().parents[1] / ".github/workflows"
    # BaseLoader retains the literal YAML 'on' key.
    configs = {p.name: yaml.load(p.read_text(), Loader=yaml.BaseLoader) for p in workflows.glob("*.yml")}
    for name in ("ci.yml", "regenerate.yml", "pr-regenerate.yml"):
        raw = (workflows / name).read_text()
        assert "LINKML_APP_PRIVATE_KEY" not in raw
        assert "permission-contents: write" not in raw
        assert "Health-RI/health-ri-metadata" in raw
    assert configs["pr-regenerate.yml"]["on"]["pull_request"]["branches"] == ["develop", BRANCH]
    writer = configs["writeback.yml"]
    assert "workflow_run" in writer["on"]
    assert writer["jobs"]["writeback"]["environment"] == "linkml-writeback"
    assert "LINKML_AUTOMATION_ENABLED == 'true'" in writer["jobs"]["authorize"]["if"]

    # Existing manual inputs retain their names and defaults. The added reusable
    # input is optional, so callers supplying only the legacy four still work.
    manual = configs["ci.yml"]["on"]["workflow_dispatch"]["inputs"]
    for selector in ("shacl", "excel", "uml", "html", "reference_shacl"):
        assert manual[selector]["type"] == "boolean"
        assert manual[selector]["default"] == ("false" if selector == "reference_shacl" else "true")
        assert configs["ci.yml"]["jobs"]["manual"]["with"][selector] == "${{ inputs." + selector + " }}"
        assert configs["pr-regenerate.yml"]["jobs"]["regenerate"]["with"][selector] == "true"
    new = configs["regenerate.yml"]["on"]["workflow_call"]["inputs"]["reference_shacl"]
    assert new == {"required": "false", "type": "boolean", "default": "false"}
    assert "selections+=(reference-shacl)" in (workflows / "regenerate.yml").read_text()
