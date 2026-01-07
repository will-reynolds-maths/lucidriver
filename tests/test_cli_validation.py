import pytest
from lucidriver.cli import parse_args


def test_white_and_black_are_required():
    with pytest.raises(SystemExit):
        parse_args([])


def test_white_required_black_missing():
    with pytest.raises(SystemExit):
        parse_args(["--fen", "8/8/8/8/8/8/8/8 w - - 0 1", "--white", "sf"])


def test_black_required_white_missing():
    with pytest.raises(SystemExit):
        parse_args(["--fen", "8/8/8/8/8/8/8/8 w - - 0 1", "--black", "lc0"])


def test_white_and_black_present_ok():
    args = parse_args([
        "--fen", "8/8/8/8/8/8/8/8 w - - 0 1",
        "--white", "sf",
        "--black", "lc0"
        ])
    assert args.white == "sf"
    assert args.black == "lc0"


def test_white_depth_and_nodes_mutually_exclusive():
    with pytest.raises(SystemExit):
        parse_args([
            "--fen", "8/8/8/8/8/8/8/8 w - - 0 1",
            "--white", "sf",
            "--black", "lc0",
            "--white-depth", "10",
            "--white-nodes", "1000",
        ])


def test_white_depth_only_ok():
    args = parse_args([
        "--fen", "8/8/8/8/8/8/8/8 w - - 0 1",
        "--white", "sf",
        "--black", "lc0",
        "--white-depth", "10",
    ])
    assert args.white_depth == 10
    assert args.white_nodes is None


