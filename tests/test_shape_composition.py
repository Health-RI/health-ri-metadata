from collections.abc import Iterable
from pathlib import Path

import pytest
from rdflib import Graph
from rdflib.compare import graph_diff, isomorphic
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SH

CORE_SHAPES = Path(__file__).resolve().parents[1] / "Formalisation(shacl)" / "Core"
PIECES_DIR = CORE_SHAPES / "PiecesShape"
FDP_DIR = CORE_SHAPES / "FairDataPointShape"
COMBINED_SHAPE = CORE_SHAPES / "ValidationShape" / "HRI-Datamodel-shapes.ttl"

# Keep this table aligned with the schemas mapping in Core/Properties.yaml.
BUNDLE_PIECES = {
    "Resource": ("hrishapes-resource.ttl",),
    "Dataset": (
        "hrishapes-dataset.ttl",
        "hrishapes-kind.ttl",
        "hrishapes-agent.ttl",
        "hrishapes-adms_identifier.ttl",
        "hrishapes-provenancestatement.ttl",
        "hrishapes-attribution.ttl",
        "hrishapes-relationship.ttl",
        "hrishapes-qualitycertificate.ttl",
        "hrishapes-periodoftime.ttl",
        "hrishapes-activity.ttl",
    ),
    "Catalog": (
        "hrishapes-catalogue.ttl",
        "hrishapes-kind.ttl",
        "hrishapes-agent.ttl",
        "hrishapes-periodoftime.ttl",
    ),
    "Distribution": (
        "hrishapes-distribution.ttl",
        "hrishapes-checksum.ttl",
        "hrishapes-periodoftime.ttl",
    ),
    "DatasetSeries": (
        "hrishapes-datasetseries.ttl",
        "hrishapes-kind.ttl",
        "hrishapes-agent.ttl",
        "hrishapes-periodoftime.ttl",
    ),
    "DataService": (
        "hrishapes-dataservice.ttl",
        "hrishapes-kind.ttl",
        "hrishapes-agent.ttl",
        "hrishapes-adms_identifier.ttl",
    ),
    "TableGroup": (
        "hrishapes-tablegroup.ttl",
        "hrishapes-table.ttl",
        "hrishapes-column.ttl",
    ),
}


def _load_shapes(paths: Iterable[Path]) -> Graph:
    graph = Graph()
    for path in paths:
        assert path.is_file(), f"Missing SHACL file: {path.relative_to(CORE_SHAPES)}"
        graph.parse(path, format="turtle")
    return graph


def _remove_ontology_metadata(graph: Graph) -> None:
    """Remove only the descriptive ontology header fields that vary in FDP bundles."""
    for header in set(graph.subjects(RDF.type, OWL.Ontology)):
        graph.remove((header, RDF.type, OWL.Ontology))
        for field in (RDFS.label, RDFS.comment, DCTERMS.description, OWL.versionInfo):
            graph.remove((header, field, None))


def _assert_resolved_node_references(graph: Graph, label: str) -> None:
    declared = set(graph.subjects(RDF.type, SH.NodeShape)) | set(
        graph.subjects(RDF.type, SH.PropertyShape)
    )
    unresolved = set(graph.objects(None, SH.node)) - declared
    assert (
        not unresolved
    ), f"{label} references undeclared sh:node targets: {sorted(map(str, unresolved))}"


def _triple_examples(graph: Graph) -> str:
    return (
        "\n".join(
            sorted(" ".join(term.n3() for term in triple) for triple in graph)[:5]
        )
        or "(none)"
    )


def _assert_composed_from(pieces: Graph, output: Graph, label: str) -> None:
    _assert_resolved_node_references(pieces, f"{label} input pieces")
    _assert_resolved_node_references(output, label)
    if not isomorphic(pieces, output):
        _, missing, unexpected = graph_diff(pieces, output)
        pytest.fail(
            f"{label} differs from its input pieces.\n"
            f"Missing triples ({len(missing)}, up to 5 shown):\n{_triple_examples(missing)}\n"
            f"Unexpected triples ({len(unexpected)}, up to 5 shown):\n{_triple_examples(unexpected)}"
        )


def test_combined_shape_matches_all_pieces():
    paths = sorted(PIECES_DIR.rglob("*.ttl"))
    assert paths, "No Turtle files found in PiecesShape"
    _assert_composed_from(
        _load_shapes(paths), _load_shapes([COMBINED_SHAPE]), COMBINED_SHAPE.name
    )


@pytest.mark.parametrize("bundle,pieces", BUNDLE_PIECES.items(), ids=BUNDLE_PIECES)
def test_fdp_bundle_matches_configured_pieces(bundle, pieces):
    expected = _load_shapes(PIECES_DIR / name for name in pieces)
    output = _load_shapes([FDP_DIR / f"{bundle}.ttl"])
    _remove_ontology_metadata(expected)
    _remove_ontology_metadata(output)
    _assert_composed_from(expected, output, f"FDP bundle {bundle}")
