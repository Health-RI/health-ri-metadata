from pathlib import Path

import pytest
from pyshacl.entrypoints import meta_validate
from rdflib import Graph
from rdflib.namespace import RDF, SH
from rdflib.plugins.parsers.notation3 import BadSyntax

SHACL_ROOT = Path(__file__).resolve().parents[1] / "Formalisation(shacl)"
# Only Health-RI-authored shape files; reused community standards are reference materials.
SHAPE_PATTERNS = (
    "Core/PiecesShape/**/*.ttl",
    "Core/FairDataPointShape/**/*.ttl",
    "Core/ValidationShape/**/*.ttl",
    "Modules(Leaves_Petals)/**/*.shape.ttl",
)
SHAPE_FILES = sorted(
    {path for pattern in SHAPE_PATTERNS for path in SHACL_ROOT.glob(pattern) if path.is_file()}
)


def test_shape_files_discovered():
    for pattern in SHAPE_PATTERNS:
        assert any(path.is_file() for path in SHACL_ROOT.glob(pattern)), (
            f"No SHACL files found for {pattern} under {SHACL_ROOT}"
        )


@pytest.mark.parametrize(
    "shape_path",
    SHAPE_FILES,
    ids=[path.relative_to(SHACL_ROOT).as_posix() for path in SHAPE_FILES],
)
def test_shape_integrity(shape_path):
    try:
        shapes = Graph().parse(shape_path, format="turtle")
    except BadSyntax as exc:
        pytest.fail(f"{shape_path}: invalid Turtle syntax: {exc}")

    # Health-RI shape files explicitly declare at least one node or property shape.
    assert (None, RDF.type, SH.NodeShape) in shapes or (None, RDF.type, SH.PropertyShape) in shapes, (
        f"{shape_path}: no SHACL node or property shape declarations found"
    )

    # Validate the shapes graph itself, without requiring example metadata.
    conforms, _, result_text = meta_validate(shapes, inference="none", allow_warnings=False)
    assert conforms, f"{shape_path}: Meta-SHACL validation failed:\n{result_text}"
