import chess
from lucidriver.custom_io import make_pgn

def test_make_pgn_startpos_basic_game():
    moves = ["e2e4", "e7e5", "g1f3", "b8c6"]

    pgn = make_pgn(
        moves=moves,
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
    moves = ["e2e1q"]

    pgn = make_pgn(
        moves=moves,
        round_num=1,
        white_plyr="sf at depth 1",
        black_plyr="sf at depth 1",
        start_fen=fen,
    )

    assert f'[FEN "{fen}"]' in pgn

def test_make_pgn_no_moves():
    pgn = make_pgn(
        moves=[],
        round_num=1,
        white_plyr="sf",
        black_plyr="lc0",
    )

    assert "1. " not in pgn
