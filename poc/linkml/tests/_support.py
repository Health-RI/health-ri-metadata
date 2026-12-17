"""Independent frozen-PoC fixtures and helpers (not production adapter logic)."""
from pathlib import Path
import json
import shutil
import subprocess
import sys

import yaml
from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import RDF, SH

REPO = Path(__file__).resolve().parents[3]
POC = REPO / "poc/linkml"
DOCS = REPO / "Documents/linkml-migration"
SCHEMAS = DOCS / "schemas"
BASELINE = REPO / "Formalisation(shacl)/Core/PiecesShape"
GENERATED = POC / "generated"
HRI_SHAPES = Namespace("http://data.health-ri.nl/core/p2/")
DASH = Namespace("http://datashapes.org/dash#")
ADMS = Namespace("http://www.w3.org/ns/adms#")
VCARD = Namespace("http://www.w3.org/2006/vcard/ns#")
HRI = Namespace("https://w3id.org/health-ri/metadata-vocabulary#")
EX = Namespace("https://example.org/poc/")
ACCESS = Namespace("http://publications.europa.eu/resource/authority/access-right/")
STATUS = Namespace("http://publications.europa.eu/resource/authority/distribution-status/")
THEME = Namespace("http://publications.europa.eu/resource/authority/data-theme/")
ACCESS_TERMS = ("PUBLIC", "RESTRICTED", "NON_PUBLIC")
STATUS_TERMS = ("COMPLETED", "DEVELOP", "WITHDRAWN", "PLANNED", "ARCHIVE",
                "ONGOING", "REQUIRED", "OP_DATPRO", "DEPRECATED")

# Explicit selection is independent of the profile being tested.
SELECTION = {
    "Catalog": ("hrishapes-catalogue.ttl", ("dcat:dataset",), 10),
    "Dataset": ("hrishapes-dataset.ttl", ("dct:title", "dct:accessRights",
                "dcat:contactPoint", "dcat:hasVersion", "dct:modified",
                "hri:healthConditionOfInterest", "dcat:theme"), 71),
    "Distribution": ("hrishapes-distribution.ttl", ("dct:title", "adms:status"), 39),
    "Kind": ("hrishapes-kind.ttl", ("vcard:hasURL", "vcard:hasEmail", "vcard:fn"), 29),
}


def frozen_workbook():
    inventory = json.loads((DOCS / "phase-1-workbook-inventory.json").read_text(encoding="utf-8"))
    return inventory["workbooks"]["Health-RI_v2.1.0.xlsx"]["sheets"]


def workbook_cells(sheet):
    return {entry["cell"]: entry["value"] for entry in sheet["nonempty_cells"]}


def published_prefixes():
    cells = workbook_cells(frozen_workbook()["prefixes"])
    return {cells[f"A{i}"]: cells[f"B{i}"] for i in range(2, 27)}


def property_shape(class_name, curie):
    return HRI_SHAPES[f"{class_name}Shape#{curie}"]


def list_nodes(graph, head):
    seen = set()
    while head != RDF.nil:
        assert head not in seen, "Cyclic list"
        seen.add(head)
        assert len(list(graph.objects(head, RDF.first))) == 1
        (head,) = graph.objects(head, RDF.rest)
    return seen


def frozen_piece(class_name):
    filename, curies, count = SELECTION[class_name]
    source = Graph().parse(BASELINE / filename)
    node = HRI_SHAPES[f"{class_name}Shape"]
    props = {property_shape(class_name, curie) for curie in curies}
    assert (node, RDF.type, SH.NodeShape) in source
    assert props <= set(source.objects(node, SH.property))
    result = Graph()
    for triple in source.triples((node, None, None)):
        if triple[1] != SH.property or triple[2] in props:
            result.add(triple)
    for prop in props:
        for triple in source.triples((prop, None, None)):
            result.add(triple)
        for head in source.objects(prop, SH["in"]):
            for cell in list_nodes(source, head):
                for triple in source.triples((cell, None, None)):
                    result.add(triple)
    assert len(result) == count
    return result


def generated_piece(class_name, directory=GENERATED / "PiecesShape"):
    return Graph().parse(directory / SELECTION[class_name][0])


def union(pieces):
    result = Graph()
    for piece in pieces:
        result += piece
    return result


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def write_yaml(path, document):
    path.write_text(yaml.safe_dump(document, sort_keys=False, allow_unicode=True), encoding="utf-8")


def copy_poc(directory):
    # Only authoring inputs are copied; tests and existing generated artifacts stay untouched.
    directory.mkdir()
    for name in ("schema", "profiles", "vocabularies"):
        shutil.copytree(POC / name, directory / name)
    return directory


def linkml_cli(*args):
    executable = Path(sys.executable).parent / ("linkml.exe" if sys.platform == "win32" else "linkml")
    return subprocess.run([str(executable), *map(str, args)], cwd=REPO,
                          capture_output=True, text=True, check=False)
