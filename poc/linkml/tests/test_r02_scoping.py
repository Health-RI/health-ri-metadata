"""Category C: same predicate and vocabulary URL, different class policy."""
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.collection import Collection
from rdflib.namespace import SH

from poc.linkml.tests._support import (
    ACCESS, ACCESS_TERMS, DASH, SCHEMAS, copy_poc, frozen_workbook,
    property_shape, read_yaml, workbook_cells, write_yaml,
)
from scripts.linkml_migration.compose_profile import compose
from scripts.linkml_migration.generate_shacl import generate


def test_r02_class_scoping(tmp_path):
    root = copy_poc(tmp_path / "extended")
    profile_path = Path("profiles/fdp.yaml")
    vocab_path = Path("vocabularies/vocabularies.yaml")
    module_path = root / "schema/catalogue-model.yaml"
    module = read_yaml(module_path)
    cells = workbook_cells(frozen_workbook()["DataService"])
    row = next(k[1:] for k, v in cells.items() if k.startswith("C") and v == "dct:accessRights")
    module["classes"]["DataService"] = {
        "class_uri": "dcat:DataService",
        "title": "DataService",
        "annotations": {"sheet_name": "DataService", "source_class_uri": "hrishapes:DataService"},
        "slots": ["dct_access_rights"],
        "slot_usage": {"dct_access_rights": {
            "title": cells["A" + row],
            "description": cells["B" + row].strip(),
            "range": "uri", "required": True, "recommended": False,
            "multivalued": False, "minimum_cardinality": 1, "maximum_cardinality": 1,
            "annotations": {
                "property_curie": "dct:accessRights", "source_sheet": "DataService",
                "source_row": row, "source_cardinality": str(cells["H" + row]),
                "requirement_level": cells["F" + row], "conceptual_range": cells["G" + row],
                "conceptual_range_curie": cells["G" + row].removesuffix(" (IRI)"),
                "usage_note": cells["E" + row], "modelling_history": cells["I" + row],
                "constraint_source": cells["J" + row], "ckan_field": cells["K" + row],
            },
        }},
    }
    write_yaml(module_path, module)

    profile = read_yaml(root / profile_path)
    profile["classes"]["DataService"] = {
        "sheet_name": "DataService", "piece_filename": "hrishapes-dataservice.ttl",
        "node_shape_name": "DataServiceShape", "independent_fdp_class": True,
        "fdp_bundle_filename": "DataService.ttl",
    }
    profile["properties"]["DataService"] = {"dct:accessRights": {
        "dash:viewer": "dash:URIViewer", "dash:editor": "dash:URIEditor",
        "sh:node": None, "sh:nodeKind": "sh:IRI", "sh:datatype": None,
    }}
    write_yaml(root / profile_path, profile)

    vocab = read_yaml(root / vocab_path)
    dataset_access = vocab["entries"]["Dataset"]["dct:accessRights"]
    source_url = dataset_access["sources"][0]["url"]
    assert cells["D" + row] == source_url
    vocab["entries"]["DataService"] = {"dct:accessRights": {
        "mode": "recommended_external", "workbook_text": source_url,
        "sources": [{"label": source_url, "url": source_url}],
        "instructions": [], "guidance_status": "listed",
    }}
    write_yaml(root / vocab_path, vocab)
    output = tmp_path / "generated"
    _, derived = compose(root, profile_path, vocab_path, SCHEMAS, output)
    paths = generate(derived, root, profile_path, vocab_path, SCHEMAS, output / "PiecesShape")
    assert len(paths) == 5
    ds = Graph().parse(output / "PiecesShape/hrishapes-dataset.ttl")
    service = Graph().parse(output / "PiecesShape/hrishapes-dataservice.ttl")
    dshape = property_shape("Dataset", "dct:accessRights")
    sshape = property_shape("DataService", "dct:accessRights")
    (head,) = ds.objects(dshape, SH["in"])
    assert list(Collection(ds, head)) == [URIRef(ACCESS[v]) for v in ACCESS_TERMS]
    assert set(ds.objects(dshape, DASH.editor)) == {DASH.EnumSelectEditor}
    assert set(ds.objects(dshape, SH.nodeKind)) == {SH.IRI}
    assert not list(service.triples((None, SH["in"], None)))
    assert set(service.objects(sshape, DASH.editor)) == {DASH.URIEditor}
    assert set(service.objects(sshape, SH.nodeKind)) == {SH.IRI}
