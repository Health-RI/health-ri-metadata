"""Independent checks of the generated, review-only Reference workbook."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from linkml_runtime.utils.schemaview import SchemaView
from openpyxl import Workbook, load_workbook
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.linkml_migration.generate_excel import generate_excel, write_row
from scripts.linkml_migration.compose_profile import load_config

EXCEL = ROOT / "dist/excel/Health-RI_Reference.xlsx"
REFERENCE = ROOT / "dist/linkml/consolidated-reference.yaml"
VOCAB = ROOT / "vocabularies/vocabularies.yaml"
PROFILE = ROOT / "profiles/fdp.yaml"
CONTRACTS = ROOT / "Documents/linkml-migration/schemas"
CLASS_HEADERS = ("Property label", "Definition", "Property URI", "Controlled vocabulary (if applicable)",
                 "Usage note", "Requirement level", "Range", "Cardinality", "History",
                 "Source of constraint", "CKAN dataset field")


def loaded(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def ann(element, key):
    return str(element.annotations[key].value) if key in element.annotations else None


@pytest.fixture(scope="module")
def workbook():
    return load_workbook(EXCEL)


def test_reference_workbook_all_classes_and_properties(workbook):
    # Resolve the modular authority independently; never use the exporter as the oracle.
    view = SchemaView(str(ROOT / "schema/health-ri-core.yaml"))
    profile = loaded(PROFILE)
    vocab = loaded(VOCAB)["entries"]
    expected_sheets = [ann(view.get_class(c), "sheet_name") for c in profile["classes"]]
    assert workbook.sheetnames == ["Info", "prefixes", "classes", *expected_sheets, "Vocabulary guidance"]
    registry = list(workbook["classes"].values)[1:]
    assert len(registry) == len(view.all_classes()) == 19
    assert {row[0] for row in registry} == set(expected_sheets)
    counts = Counter()
    pairs = {}
    for name in profile["classes"]:
        cls = view.get_class(name)
        sheet = workbook[ann(cls, "sheet_name")]
        row = next(r for r in registry if r[0] == sheet.title)
        assert row == (sheet.title, cls.description, ann(cls, "source_class_uri"), cls.class_uri)
        assert sheet.freeze_panes == "B2" and sheet.auto_filter.ref == sheet.dimensions
        assert tuple(c.value for c in sheet[1]) == CLASS_HEADERS
        actual = list(sheet.values)[1:]
        induced = sorted(view.class_induced_slots(name), key=lambda s: (int(ann(s, "source_row")), ann(s, "property_curie")))
        assert len(actual) == len(induced)
        for index, (row, slot) in enumerate(zip(actual, induced, strict=True), 2):
            curie = ann(slot, "property_curie")
            entry = vocab.get(name, {}).get(curie)
            vocabulary = entry["workbook_text"] if entry else "NA"
            if entry and entry["guidance_status"] == "listed" and vocabulary in (None, "", "NA"):
                vocabulary = "See Vocabulary guidance"
            minimum = 1 if slot.required else 0
            maximum = "n" if slot.multivalued else "1"
            cardinality = f"{minimum}..{maximum}"
            if cardinality == "1..1" and ann(slot, "source_cardinality") == "1":
                cardinality = "1"
            assert ann(slot, "source_cardinality") == cardinality
            expected = (slot.title, slot.description, curie, vocabulary, ann(slot, "usage_note"),
                        "Mandatory" if slot.required else "Recommended", ann(slot, "conceptual_range"),
                        cardinality, ann(slot, "modelling_history"), ann(slot, "constraint_source"),
                        ann(slot, "ckan_field"))
            assert row == expected, (name, curie)
            assert (name, curie) not in pairs
            pairs[name, curie] = row
            for col in (4, 8, 9, 10):
                counts[col] += row[col] is not None
            for field, metadata in json.loads(ann(slot, "source_links") or "{}").items():
                if field in CLASS_HEADERS:
                    cell = sheet.cell(index, CLASS_HEADERS.index(field) + 1)
                    target = metadata.get("target")
                    if target and metadata.get("location"):
                        target += "#" + metadata["location"]
                    assert cell.hyperlink.target == target
    assert len(pairs) == 165
    assert counts == {4: 149, 8: 162, 9: 157, 10: 96}
    assert workbook["Resource"].max_row == 1
    assert pairs["Catalog", "dcat:dataset"][5:8] == ("Mandatory", "dcat:Dataset", "1..n")
    assert pairs["Distribution", "dct:title"][5:8] == ("Recommended", "rdfs:Literal", "0..n")
    assert pairs["Dataset", "dcat:hasVersion"][6] == "dcat:Dataset"


def test_prefixes_and_provenance(workbook):
    common = loaded(ROOT / "schema/common.yaml")
    prefixes = {k: v for k, v in common["prefixes"].items() if k != "linkml"}
    sheet = workbook["prefixes"]
    assert dict(list(sheet.values)[1:]) == prefixes
    assert len(prefixes) == 25 and prefixes["schema"] == "https://schema.org/"
    links = json.loads(common["annotations"]["prefix_links"])
    for row in list(sheet.rows)[1:]:
        if row[0].value in links:
            assert row[1].hyperlink.target == links[row[0].value]["target"]
    info = dict(list(workbook["Info"].values)[1:])
    assert info["Model version"] == "2.1.0"
    assert "authoritative" in info["Status"]
    assert info["Reference SHA-256"] == hashlib.sha256(REFERENCE.read_bytes()).hexdigest()
    assert info["Vocabulary SHA-256"] == hashlib.sha256(VOCAB.read_bytes()).hexdigest()


def test_all_vocabulary_guidance_and_links(workbook):
    vocab = loaded(VOCAB)["entries"]
    view = SchemaView(str(ROOT / "schema/health-ri-core.yaml"))
    guidance = workbook["Vocabulary guidance"]
    rows = list(guidance.values)[1:]
    assert Counter(row[0] for row in rows) == {"Assignment": 49, "Source": 60, "Instruction": 37}
    actual_instructions = {row[9]: (index, row) for index, row in enumerate(rows, 2) if row[0] == "Instruction"}
    assert set(actual_instructions) == set(range(2, 39))
    actual_sources = Counter(row[1:6] for row in rows if row[0] == "Source")
    expected_sources = Counter()
    actual_assignments = {(row[1], row[3]): row for row in rows if row[0] == "Assignment"}
    for name, entries in vocab.items():
        sheet_name = ann(view.get_class(name), "sheet_name")
        slots = {ann(slot, "property_curie"): slot for slot in view.class_induced_slots(name)}
        for curie, entry in entries.items():
            label = slots[curie].title
            row = actual_assignments[sheet_name, curie]
            assert row[2:5] == (label, curie, entry["workbook_text"])
            if "tsv" in entry:
                assert entry["tsv"]["path"] in row[5]
            for source in entry["sources"]:
                expected_sources[(sheet_name, label, curie, source["label"], source["url"])] += 1
            for item in entry["instructions"]:
                index, instruction = actual_instructions[item["row"]]
                fields = ("vocabulary", "description", "example", "rdf_example", "alternative_view")
                assert instruction == ("Instruction", item["class_label"], item["property_label"],
                                       item["property_curie"], *(item[field] for field in fields), item["row"])
                for col, field in enumerate(fields, 5):
                    if field in item.get("hyperlinks", {}):
                        assert guidance.cell(index, col).hyperlink.target == item["hyperlinks"][field]
    assert actual_sources == expected_sources
    for index, row in enumerate(rows, 2):
        if row[0] == "Source":
            assert guidance.cell(index, 5).hyperlink.target == row[5]
            assert guidance.cell(index, 6).hyperlink.target == row[5]
    assert ("Dataset", "dct:accessRights") in actual_assignments
    assert ("DataService", "dct:accessRights") in actual_assignments
    assert all("http://13.81.34.152:1101/" not in str(row) for row in rows)


def test_workbook_literal_text_and_deterministic_zip(workbook):
    assert all(cell.data_type != "f" for sheet in workbook for row in sheet.rows for cell in row)
    sheet = Workbook().active
    write_row(sheet, ("=1+1",), (12,))
    assert sheet["A1"].value == "=1+1" and sheet["A1"].data_type == "s"
    with ZipFile(EXCEL) as zipped:
        assert zipped.testzip() is None
        assert zipped.namelist() == sorted(zipped.namelist())
        assert all(item.date_time == (1980, 1, 1, 0, 0, 0) for item in zipped.infolist())
        assert zipped.read("docProps/core.xml").count(b"2000-01-01T00:00:00Z") == 2
        assert not any("externalLinks/" in name or name.endswith(".bin") for name in zipped.namelist())


def test_reject_derived_fdp_before_output(tmp_path):
    profile, vocab, contract = load_config(ROOT, PROFILE, VOCAB, CONTRACTS)
    output = tmp_path / "wrong.xlsx"
    with pytest.raises(ValueError, match="Not a validated Reference schema"):
        generate_excel(ROOT / "dist/linkml/derived-fdp.yaml", ROOT, profile, vocab, contract, output)
    assert not output.exists()


def test_excel_cli_from_external_directory(tmp_path):
    result = subprocess.run([sys.executable, str(ROOT / "scripts/linkml_migration/generate_excel.py"),
                             "--root", str(ROOT), "--output-dir", str(tmp_path / "output")],
                            cwd=tmp_path, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "output" / EXCEL.name).read_bytes() == EXCEL.read_bytes()
