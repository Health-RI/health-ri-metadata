"""Category D: independent negative controls and RDF list-cell safety."""
from pathlib import Path
import shutil

import pytest
from rdflib import BNode, Graph, URIRef
from rdflib.collection import Collection
from rdflib.namespace import RDF, SH

from poc.linkml.tests._support import (
    EX, GENERATED, HRI_SHAPES, SCHEMAS, copy_poc, read_yaml, write_yaml,
)
from scripts.linkml_migration.compose_profile import compose
from scripts.linkml_migration.generate_shacl import generate, strip_generator_extras

PROFILE = Path("profiles/fdp.yaml")
VOCAB = Path("vocabularies/vocabularies.yaml")
INVALID = [
    ("duplicate-profile", "Duplicate YAML key"),
    ("duplicate-vocabulary", "Duplicate YAML key"),
    ("unknown-profile-class", "fdp-profile.schema.json"),
    ("unknown-profile-property", "fdp-profile.schema.json"),
    ("unknown-vocab-class", "vocabularies.schema.json"),
    ("unknown-vocab-property", "vocabularies.schema.json"),
    ("missing-pair", "FDP pair mismatch"),
    ("required-zero-min", "fdp-profile.schema.json"),
    ("required-and-recommended", "fdp-profile.schema.json"),
    ("schema-prefix-drift", "prefix drift"),
    ("dct-prefix-drift", "prefix drift"),
    ("duplicate-pattern", "duplicate pattern ownership"),
    ("enum-editor-mismatch", "enum editor/registry mismatch"),
    ("missing-default", "missing profile default"),
]


def corrupt(root, derived, name):
    profile_path, vocab_path = root / PROFILE, root / VOCAB
    profile, vocab = read_yaml(profile_path), read_yaml(vocab_path)
    if name.startswith("duplicate-") and name != "duplicate-pattern":
        selected = profile_path if name == "duplicate-profile" else vocab_path
        with selected.open("a", encoding="utf-8") as handle:
            handle.write("scope: poc\n")
        return
    if name == "unknown-profile-class":
        profile["classes"]["Unknown"] = profile["classes"]["Kind"]
    elif name == "unknown-profile-property":
        profile["properties"]["Kind"]["vcard:unknown"] = profile["properties"]["Kind"]["vcard:fn"]
    elif name == "unknown-vocab-class":
        vocab["entries"]["Unknown"] = vocab["entries"]["Dataset"]
    elif name == "unknown-vocab-property":
        vocab["entries"]["Dataset"]["dct:unknown"] = vocab["entries"]["Dataset"]["dct:accessRights"]
    elif name == "missing-pair":
        del profile["properties"]["Kind"]["vcard:fn"]
    elif name == "required-zero-min":
        profile["properties"]["Catalog"]["dcat:dataset"]["cardinality_override"]["required"] = True
        profile["properties"]["Catalog"]["dcat:dataset"]["cardinality_override"]["recommended"] = False
    elif name == "required-and-recommended":
        profile["properties"]["Distribution"]["dct:title"]["cardinality_override"]["recommended"] = True
    elif name.endswith("prefix-drift"):
        prefix, iri = ("schema", "http://schema.org/") if name.startswith("schema") else ("dct", "https://example.org/dct/")
        for path in (root / "schema/health-ri-core.yaml", derived):
            model = read_yaml(path)
            if path == derived:
                model["prefixes"][prefix]["prefix_reference"] = iri
            else:
                model["prefixes"][prefix] = iri
            write_yaml(path, model)
    elif name == "duplicate-pattern":
        profile["properties"]["Dataset"]["hri:healthConditionOfInterest"]["sh:pattern"] = "^extra$"
    elif name == "enum-editor-mismatch":
        profile["properties"]["Dataset"]["dct:accessRights"]["dash:editor"] = "dash:URIEditor"
    elif name == "missing-default":
        assert vocab["entries"]["Dataset"]["dcat:theme"]["default_value_from_profile"] is True
        del profile["properties"]["Dataset"]["dcat:theme"]["sh:defaultValue"]
    else:
        raise AssertionError(name)
    write_yaml(profile_path, profile)
    write_yaml(vocab_path, vocab)


@pytest.mark.parametrize("operation", ["compose", "generate"])
@pytest.mark.parametrize(("invalid", "message"), INVALID, ids=[name for name, _ in INVALID])
def test_invalid_config_no_output(tmp_path, operation, invalid, message):
    root = copy_poc(tmp_path / "inputs")
    derived = tmp_path / "derived-fdp.yaml"
    shutil.copyfile(GENERATED / "derived-fdp.yaml", derived)
    schema_dir = tmp_path / "schemas"
    shutil.copytree(SCHEMAS, schema_dir)
    output = tmp_path / "output"
    corrupt(root, derived, invalid)
    with pytest.raises(ValueError, match=message):
        if operation == "compose":
            compose(root, PROFILE, VOCAB, schema_dir, output)
        else:
            generate(derived, root, PROFILE, VOCAB, schema_dir, output)
    assert not output.exists()


@pytest.mark.parametrize("shared_tail", [False, True], ids=["disjoint", "shared-tail"])
def test_strip_ignored_list_safety(shared_tail):
    graph = Graph()
    node, prop = HRI_SHAPES.DatasetShape, HRI_SHAPES["DatasetShape#dct:accessRights"]
    vocab_head = BNode()
    values = [EX.allowed1, EX.allowed2, EX.allowed3]
    Collection(graph, vocab_head, values)
    graph.add((prop, SH["in"], vocab_head))
    graph.add((node, SH.property, prop))
    vocab_tail = graph.value(vocab_head, RDF.rest, any=False)
    ignored_head = BNode()
    if shared_tail:
        graph.add((ignored_head, RDF.first, RDF.type))
        graph.add((ignored_head, RDF.rest, vocab_tail))
        orphan_cells = {ignored_head}
    else:
        Collection(graph, ignored_head, [RDF.type, EX.ignored])
        orphan_cells = {ignored_head, graph.value(ignored_head, RDF.rest, any=False)}
    graph.add((node, SH.ignoredProperties, ignored_head))
    # A third, unrelated RDF list must not be touched either.
    other = BNode()
    Collection(graph, other, [EX.other])
    graph.add((EX.unrelated, URIRef(EX.list), other))
    expected = {triple for triple in graph if triple[0] not in orphan_cells
                and triple != (node, SH.ignoredProperties, ignored_head)}
    strip_generator_extras(graph, {"Dataset": node}, {("Dataset", "dct:accessRights"): prop})
    assert set(graph) == expected
    assert not list(graph.triples((None, SH.ignoredProperties, None)))
    assert list(Collection(graph, vocab_head)) == values
