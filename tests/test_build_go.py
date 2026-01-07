import pytest
from lucidriver.main import build_go


def test_depth_only():
    assert build_go(depth=10, nodes=None, side="White") == "depth 10"


def test_nodes_only():
    assert build_go(depth=None, nodes=50000, side="White") == "nodes 50000"


def test_neither_depth_nor_nodes_defaults_to_depth_1():
    assert build_go(depth=None, nodes=None, side="White") == "depth 1"


def test_depth_and_nodes_raises_error():
    with pytest.raises(ValueError):
        build_go(depth=10, nodes=50000, side="White")
