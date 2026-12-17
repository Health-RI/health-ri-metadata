"""Fixtures for the isolated PoC suite; no dependency on top-level tests."""
from pathlib import Path
import sys

import pytest

# Works with both console-script pytest and python -m pytest.
repo = Path(__file__).resolve().parents[3]
if str(repo) not in sys.path:
    sys.path.insert(0, str(repo))

from poc.linkml.tests._support import (  # noqa: E402
    POC, SCHEMAS, SELECTION, frozen_piece, generated_piece, union,
)
from scripts.linkml_migration.compose_profile import compose  # noqa: E402
from scripts.linkml_migration.generate_shacl import generate  # noqa: E402


@pytest.fixture(scope="session")
def regenerated(tmp_path_factory):
    directory = tmp_path_factory.mktemp("regenerated")
    _, derived = compose(POC, Path("profiles/fdp.yaml"), Path("vocabularies/vocabularies.yaml"),
                           SCHEMAS, directory)
    generate(derived, POC, Path("profiles/fdp.yaml"), Path("vocabularies/vocabularies.yaml"),
             SCHEMAS, directory / "PiecesShape")
    return directory


@pytest.fixture(scope="session")
def gen_shapes():
    return union(generated_piece(name) for name in SELECTION)


@pytest.fixture(scope="session")
def base_shapes():
    return union(frozen_piece(name) for name in SELECTION)
