import pytest

from lucidriver.cli import parse_args, validate_args


def test_fen_flag_white_and_black_are_required():
    args = parse_args(["run", "--fen", "8/8/8/8/8/8/8/8 w - - 0 1"])
    with pytest.raises(SystemExit):
        validate_args(args)


def test_fen_mode_white_required_black_missing():
    args = parse_args(["run", "--fen", "8/8/8/8/8/8/8/8 w - - 0 1", "--white", "sf"])
    with pytest.raises(SystemExit):
        validate_args(args)


def test_fen_mode_black_required_white_missing():
    args = parse_args(["run", "--fen", "8/8/8/8/8/8/8/8 w - - 0 1", "--black", "lc0"])
    with pytest.raises(SystemExit):
        validate_args(args)


def test_white_and_black_present_ok():
    args = parse_args([
        "run",
        "--fen", "8/8/8/8/8/8/8/8 w - - 0 1",
        "--white", "sf",
        "--black", "lc0"
        ])
    assert args.white == "sf"
    assert args.black == "lc0"


def test_white_depth_and_nodes_mutually_exclusive():
    with pytest.raises(SystemExit):
        parse_args([
            "run",
            "--fen", "8/8/8/8/8/8/8/8 w - - 0 1",
            "--white", "sf",
            "--black", "lc0",
            "--white_depth", "10",
            "--white_nodes", "1000",
        ])


def test_white_depth_only_ok():
    args = parse_args([
        "run",
        "--fen", "8/8/8/8/8/8/8/8 w - - 0 1",
        "--white", "sf",
        "--black", "lc0",
        "--white_depth", "10",
    ])
    assert args.white_depth == 10
    assert args.white_nodes is None


