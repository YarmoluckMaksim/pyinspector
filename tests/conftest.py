import ast
import textwrap
from pathlib import Path

import pytest

from pyinspector.models import Config, Context


@pytest.fixture
def parse_tree():
    # Convert readable source-code strings into AST trees for rule tests.

    def _parse(source: str) -> ast.Module:
        # Remove common indentation added by triple-quoted test strings.
        return ast.parse(textwrap.dedent(source))

    return _parse


@pytest.fixture
def make_context():
    # Create a rule context with configurable limits and a test filename.

    def _make_context(**config_values) -> Context:
        # Omitted limits use the Config dataclass defaults.
        return Context(file="example.py", config=Config(**config_values))

    return _make_context


@pytest.fixture
def integration_project() -> Path:
    # Return the stored fixture project used by analyzer and CLI tests.

    # The fixture directory contains one valid and one intentionally invalid file.
    return Path(__file__).parent / "fixtures" / "integration_project"
