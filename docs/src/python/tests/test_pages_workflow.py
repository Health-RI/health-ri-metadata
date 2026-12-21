"""Verify publication gates and the exact source checks without a live Pages deployment."""
from pathlib import Path
import os
import subprocess

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[4]
WORKFLOW = ROOT / ".github/workflows/publish-documentation.yml"
SHA = "a" * 40


@pytest.fixture
def workflow():
    return yaml.load(WORKFLOW.read_text(), Loader=yaml.BaseLoader)


def test_pages_preview_and_deployment_are_separate(workflow):
    triggers = workflow["on"]
    assert triggers["push"]["branches"] == ["develop", "feat/linkml-ssot-migration"]
    assert "workflow_dispatch" in triggers
    assert triggers["workflow_run"] == {
        "workflows": ["Automated SHACL validation testing"], "types": ["completed"]
    }
    assert set(triggers) == {"push", "workflow_dispatch", "workflow_run"}
    build, deploy = (workflow["jobs"][job] for job in ("build", "deploy"))
    assert workflow["permissions"] == {"contents": "read"}
    assert build["permissions"] == {"contents": "read", "actions": "read"}
    assert deploy["permissions"] == {"contents": "read", "pages": "write", "id-token": "write"}
    assert deploy["needs"] == "build"
    assert deploy["environment"]["name"] == "github-pages"
    assert deploy["concurrency"] == {"group": "github-pages", "cancel-in-progress": "false"}
    for condition in (
        "github.event_name == 'workflow_run'",
        "vars.LINKML_PAGES_ENABLED == 'true'",
        "vars.LINKML_PAGES_BRANCH != ''",
        "github.event.workflow_run.event == 'push'",
        "github.event.workflow_run.conclusion == 'success'",
        "github.event.workflow_run.head_repository.full_name == github.repository",
        "github.event.workflow_run.head_branch == vars.LINKML_PAGES_BRANCH",
    ):
        assert condition in build["if"] and condition in deploy["if"]
    assert "github.event_name != 'workflow_run'" in build["if"]
    assert "github.event_name != 'workflow_run'" not in deploy["if"]
    for job in (build, deploy):
        assert "pedropaulofb/health-ri-metadata" in job["if"]
        assert "Health-RI/health-ri-metadata" in job["if"]
    # The privileged job does not check out or execute candidate code.
    assert [s.get("uses") for s in deploy["steps"]] == [None, "actions/deploy-pages@v4"]
    build_steps = build["steps"]
    checkout = next(s for s in build_steps if s.get("uses") == "actions/checkout@v4")
    assert checkout["with"] == {"ref": "${{ env.SOURCE_SHA }}", "persist-credentials": "false"}
    preview = next(s for s in build_steps if s.get("uses") == "actions/upload-artifact@v4")
    pages = next(s for s in build_steps if s.get("uses") == "actions/upload-pages-artifact@v3")
    assert preview["with"]["name"] == "metadata-site-preview"
    assert preview["with"]["path"] == pages["with"]["path"] == "${{ runner.temp }}/metadata-site"


@pytest.fixture
def environment(tmp_path):
    # Exercise the actual shell checks against deterministic mock API results.
    gh = tmp_path / "gh"
    gh.write_text(
        '#!/bin/sh\n'
        'case "$2" in\n'
        '  */actions/workflows/ci.yml) printf "%s\\n" "$MOCK_WORKFLOW_ID" ;;\n'
        '  */git/ref/heads/*) printf "%s\\n" "$MOCK_HEAD_SHA" ;;\n'
        '  *) exit 99 ;;\n'
        'esac\n'
    )
    gh.chmod(0o755)
    return {
        **os.environ,
        "PATH": f"{tmp_path}:{os.environ['PATH']}",
        "GITHUB_REPOSITORY": "pedropaulofb/health-ri-metadata",
        "SOURCE_BRANCH": "develop", "APPROVED_BRANCH": "develop",
        "SOURCE_SHA": SHA, "MOCK_HEAD_SHA": SHA,
        "CI_WORKFLOW_ID": "123", "MOCK_WORKFLOW_ID": "123",
    }


@pytest.mark.parametrize("job,step", [
    ("build", "Verify approved CI source"),
    ("deploy", "Require unchanged approved source"),
])
@pytest.mark.parametrize("mutation", [
    {}, {"APPROVED_BRANCH": ""}, {"APPROVED_BRANCH": "other"},
    {"SOURCE_SHA": "invalid"}, {"MOCK_HEAD_SHA": "b" * 40},
])
def test_current_approved_source_required(workflow, environment, job, step, mutation):
    script = next(s["run"] for s in workflow["jobs"][job]["steps"] if s.get("name") == step)
    result = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", script],
                            env={**environment, **mutation}, capture_output=True)
    assert (result.returncode == 0) is (not mutation)


def test_wrong_originating_workflow_is_rejected(workflow, environment):
    script = workflow["jobs"]["build"]["steps"][0]["run"]
    result = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", script],
                            env={**environment, "MOCK_WORKFLOW_ID": "456"}, capture_output=True)
    assert result.returncode != 0
