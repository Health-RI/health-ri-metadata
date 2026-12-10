from pathlib import Path

import pytest
from rdflib import Graph, URIRef
from rdflib.namespace import DCAT, DCTERMS, RDF

TEST_DATA = Path(__file__).resolve().parent / "testdata"
DATASET = URIRef("http://www.example.com/test_dataset2")


@pytest.fixture
def canonical_dataset() -> tuple[Graph, URIRef]:
    """Return a fresh graph for the minimal Dataset and its supporting records."""
    source = Graph().parse(TEST_DATA / "knownGood.ttl", format="turtle")
    data = Graph()
    data += source.triples((DATASET, None, None))

    # Copy the supporting records without pulling in other resources that share them.
    for path in (DCTERMS.creator, DCTERMS.publisher, DCAT.contactPoint):
        for resource in source.objects(DATASET, path):
            data += source.triples((resource, None, None))

    assert set(data.subjects(RDF.type, DCAT.Dataset)) == {DATASET}
    return data, DATASET
