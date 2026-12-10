from pathlib import Path

import pytest
from rdflib import Graph, URIRef
from rdflib.namespace import DCAT, DCTERMS, RDF

TEST_DATA = Path(__file__).resolve().parent / "testdata"
DATASET = URIRef("http://www.example.com/test_dataset2")


@pytest.fixture
def known_good() -> Graph:
    return Graph().parse(TEST_DATA / "knownGood.ttl", format="turtle")


@pytest.fixture
def known_bad() -> Graph:
    return Graph().parse(TEST_DATA / "knownBad.ttl", format="turtle")


@pytest.fixture
def canonical_dataset(known_good: Graph) -> tuple[Graph, URIRef]:
    """Return a fresh graph for the minimal Dataset and its supporting records."""
    data = Graph()
    data += known_good.triples((DATASET, None, None))

    # Copy the supporting records without pulling in other resources that share them.
    for path in (DCTERMS.creator, DCTERMS.publisher, DCAT.contactPoint):
        for resource in known_good.objects(DATASET, path):
            data += known_good.triples((resource, None, None))

    assert set(data.subjects(RDF.type, DCAT.Dataset)) == {DATASET}
    return data, DATASET
