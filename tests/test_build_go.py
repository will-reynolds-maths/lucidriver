import pytest

from lucidriver.main import build_go
from lucidriver.custom_types import Job


def test_depth_only():
    job: Job = {"fen": None, 
                "white": "sf", 
                "black": "lc0", 
                "white_depth": 10, 
                "white_nodes": None, 
                "black_depth": None, 
                "black_nodes": None
                }
    assert build_go(job=job, side="white") == "depth 10"


def test_nodes_only():
    job: Job = {"fen": None, 
                "white": "sf", 
                "black": "lc0", 
                "white_depth": None, 
                "white_nodes": 50_000, 
                "black_depth": None, 
                "black_nodes": None
                }
    assert build_go(job=job, side="white") == "nodes 50000"


def test_neither_depth_nor_nodes_defaults_to_depth_1():
    job: Job = {"fen": None, 
                "white": "sf", 
                "black": "lc0", 
                "white_depth": None, 
                "white_nodes": None, 
                "black_depth": None, 
                "black_nodes": None
                }
    assert build_go(job=job, side="white") == "depth 1"


def test_depth_and_nodes_raises_error():
    job: Job = {"fen": None, 
                "white": "sf", 
                "black": "lc0", 
                "white_depth": 10, 
                "white_nodes": 50_000, 
                "black_depth": None, 
                "black_nodes": None
                }
    with pytest.raises(ValueError):
        build_go(job=job, side="white")
