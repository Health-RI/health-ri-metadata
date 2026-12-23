"""Structural and fail-fast checks for the two generated Reference diagram sets."""
from collections import Counter
import json
from pathlib import Path
import shutil
import sys
from xml.etree import ElementTree as ET

import pytest
from linkml_runtime.utils.schemaview import SchemaView

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.linkml_migration import generate_diagrams as diagrams


@pytest.fixture(scope="module")
def model():
    return diagrams.extract(ROOT)


@pytest.fixture(scope="module")
def bundle():
    return ROOT / diagrams.DESTINATION


def test_source_inventory(model):
    sv = SchemaView(str(ROOT / diagrams.REFERENCE))
    assert set(model.classes) == set(sv.all_classes())
    expected = {}
    for owner in sv.all_classes():
        for slot in sv.class_induced_slots(owner):
            annotations = {k: slot.annotations[k].value for k in ("property_curie", "conceptual_range_curie", "source_cardinality", "requirement_level")}
            key = owner, annotations["property_curie"]
            expected[key] = (annotations["conceptual_range_curie"], annotations["source_cardinality"],
                             annotations["requirement_level"], slot.range if slot.range in sv.all_classes() else None)
    actual = {(p.owner, p.curie): (p.range_curie, p.cardinality, p.requirement, p.target)
              for p in model.properties}
    assert actual == expected
    if model.version == "2.1.0":
        assert (len(model.classes), len(actual)) == (19, 165)
        assert Counter(p.target is not None for p in model.properties) == {True: 40, False: 125}


def test_reference_not_fdp(model):
    pairs = {(p.owner, p.curie): p for p in model.properties}
    if model.version == "2.1.0":
        dataset = pairs["Catalog", "dcat:dataset"]
        title = pairs["Distribution", "dct:title"]
        assert (dataset.target, dataset.cardinality, dataset.requirement) == ("Dataset", "1..n", "Mandatory")
        assert (title.range_curie, title.cardinality, title.requirement) == ("rdfs:Literal", "0..n", "Recommended")
        assert pairs["Dataset", "dcat:hasVersion"].target == "Dataset"


def test_view_coverage(model):
    overview, detail, *focal = diagrams.views(model)
    edges = {p for p in model.properties if p.target is not None}
    rows = set(model.properties) - edges
    assert set(overview.nodes) == set(detail.nodes) == set(model.classes)
    assert set(overview.edges) == set(detail.edges) == edges
    assert not overview.rows and set(detail.rows) == rows
    assert {v.focal for v in focal} == set(model.classes)
    for view in focal:
        expected = {p for p in edges if view.focal in (p.owner, p.target)}
        assert set(view.edges) == expected and len(view.edges) == len(expected)
        assert set(view.nodes) == {view.focal} | {x for p in expected for x in (p.owner, p.target)}
        assert set(view.rows) == {p for p in rows if p.owner == view.focal}
    if model.version == "2.1.0":
        resource = next(v for v in focal if v.focal == "Resource")
        assert resource.nodes == ("Resource",) and not resource.edges and not resource.rows


@pytest.mark.parametrize("renderer", diagrams.RENDERERS)
def test_all_rendered_views(model, bundle, renderer):
    for view in diagrams.views(model):
        diagrams.assert_svg(bundle / renderer / view.path, model, view, renderer)


def test_manifest_and_exact_paths(model, bundle):
    raw = json.loads((bundle / "manifest.json").read_text())
    assert raw["model_version"] == model.version
    assert raw["reference"] == {"path": diagrams.REFERENCE.as_posix(),
                                "sha256": diagrams.sha((ROOT / diagrams.REFERENCE).read_bytes())}
    expected = {f"{renderer}/{view.path.as_posix()}": view
                for renderer in diagrams.RENDERERS for view in diagrams.views(model)}
    records = raw["generated_artifacts"]
    assert len(records) == len(expected)
    assert set(expected) == {item["path"] for item in records}
    assert set(expected) == {p.relative_to(bundle).as_posix() for p in bundle.rglob("*.svg")}
    for item in records:
        view = expected[item["path"]]
        data = (bundle / item["path"]).read_bytes()
        assert (item["size_bytes"], item["sha256"]) == (len(data), diagrams.sha(data))
        assert (item["classes"], item["attribute_rows"], item["relationship_labels"]) == (
            len(view.nodes), len(view.rows), len(view.edges))
    assert raw["toolchain"]["plantuml_jar_sha256"]


def test_rendered_relationship_mutation_rejected(model, bundle, tmp_path):
    view = diagrams.views(model)[0]
    target = tmp_path / "overview.svg"
    tree = ET.parse(bundle / "plantuml/overview.svg")
    labels = diagrams.groups(tree.getroot(), "link")
    labels[0].set("data-entity-2", "NotAClass")
    tree.write(target, encoding="utf-8")
    with pytest.raises(ValueError, match="relationship"):
        diagrams.assert_svg(target, model, view, "plantuml")


@pytest.mark.parametrize("change", ["missing", "extra", "modified", "manifest"])
def test_negative_drift(bundle, tmp_path, monkeypatch, change):
    destination = tmp_path / "local"
    shutil.copytree(bundle, destination)

    def fake_build(root, output, **kwargs):
        shutil.copytree(bundle, output)
        return json.loads((output / "manifest.json").read_text())

    monkeypatch.setattr(diagrams, "build", fake_build)
    svg = destination / "plantuml/overview.svg"
    if change == "missing":
        svg.unlink()
    elif change == "extra":
        (destination / "unexpected.svg").write_text("<svg/>")
    elif change == "modified":
        svg.write_bytes(svg.read_bytes() + b"\n")
    else:
        (destination / "manifest.json").write_text("{}")
    with pytest.raises(ValueError, match="drift|Unexpected"):
        diagrams.sync_diagrams(ROOT, write=False, output=destination,
                               jar=Path("unused"), mmdc=Path("unused"), puppeteer=Path("unused"))


def test_stale_reference_guard_first(tmp_path, monkeypatch):
    def reject(root, *, write, include_reference):
        assert not write and not include_reference
        raise ValueError("Reference export drift")

    monkeypatch.setattr(diagrams, "sync_model", reject)
    dest = tmp_path / "output"
    with pytest.raises(ValueError, match="Reference export drift"):
        diagrams.build(tmp_path, dest, jar=Path("unused"), mmdc=Path("unused"),
                       puppeteer=Path("unused"))
    assert not dest.exists()


def test_fdp_as_reference_rejected(tmp_path):
    shutil.copytree(ROOT / "schema", tmp_path / "schema")
    export = tmp_path / diagrams.REFERENCE
    export.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / "dist/linkml/derived-fdp.yaml", export)
    with pytest.raises(ValueError, match="modeled class range lost"):
        diagrams.extract(tmp_path)
