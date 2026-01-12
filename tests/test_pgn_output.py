from chess import Board, Move

from lucidriver.custom_io import make_pgn
from lucidriver.main import make_filename
from lucidriver.cli import parse_args


def test_make_pgn_startpos_basic_game():
    board = Board()
    moves = ["e2e4", "e7e5", "g1f3", "b8c6"]
    for uci_string in moves:
        board.push(Move.from_uci(uci_string))

    pgn = make_pgn(
        board = board,
        round_num=1,
        white_plyr="sf at depth 8",
        black_plyr="lc0 at nodes 1000",
    )

    assert '[White "sf at depth 8"]' in pgn
    assert '[Black "lc0 at nodes 1000"]' in pgn
    assert '[Round "1"]' in pgn
    assert '[FEN' not in pgn

    assert "1. e4 e5 2. Nf3 Nc6" in pgn

def test_make_pgn_includes_fen_header():
    fen = "8/8/8/8/8/8/4K3/4k3 w - - 0 1"
    board = Board(fen)
    moves = ["e2e1q"]
    for uci_string in moves:
        board.push(Move.from_uci(uci_string))

    pgn = make_pgn(
        board = board,
        round_num=1,
        white_plyr="sf at depth 1",
        black_plyr="sf at depth 1",
        start_fen=fen,
    )

    assert f'[FEN "{fen}"]' in pgn

def test_make_pgn_no_moves():
    board = Board()

    pgn = make_pgn(
        board=board,
        round_num=1,
        white_plyr="sf",
        black_plyr="lc0",
    )

    assert "1. " not in pgn


def test_filename_includes_pgn_extension():
    args1 = parse_args(["run", "--fen", "8/8/8/8/8/8/8/8 w - 0 1"])
    args2 = parse_args(["run", "--csv", "test.csv"])

    file1 = make_filename(args1)
    file2 = make_filename(args2)

    assert file1.suffix == ".pgn"
    assert file2.suffix == ".pgn"