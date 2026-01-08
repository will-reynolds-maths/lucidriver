from threading import Event
from chess import Board, WHITE, parse_square
from lucidriver.game import play_game

class FakeEngine:
    def __init__(self, name, moves):
        self.name = name
        self.moves = iter(moves)
        self.positions = []

    def set_position(self, board):
        self.positions.append(board.fen())

    def go(self, _):
        return next(self.moves)

class FakeEvent:
    def __init__(self, event):
        self.event = event
        self.counter = 0
    
    def set(self):
        self.event.set()
    
    def is_set(self):
        b = self.event.is_set()
        self.set()
        return b


def test_play_game_alternates_white_and_black():
    shutdown_event = Event()

    white = FakeEngine(
        name="WhiteEngine",
        moves=["e2e4", "g1f3", None]
    )
    black = FakeEngine(
        name="BlackEngine",
        moves=["e7e5", "b8c6"]
    )

    board = play_game(
        round_num=1,
        white=white,
        black=black,
        white_go="depth 1",
        black_go="depth 1",
        shutdown_event=shutdown_event,
        start_fen=None,
    )

    # Check board state is correct
    assert board.fullmove_number == 3
    assert board.piece_at(parse_square("e4")) is not None
    assert board.piece_at(parse_square("e5")) is not None

    # Check engines were alternated
    # Unwind the game and verify engine positions exactly
    board.pop()

    assert board.fen() == black.positions[1]
    board.pop()

    assert board.fen() == white.positions[1]
    board.pop()

    assert board.fen() == black.positions[0]
    board.pop()

    assert board.fen() == white.positions[0]

    assert board.move_stack == []


def test_game_stops_when_board_already_over():
    shutdown_event = Event()

    white = FakeEngine(
        name="WhiteEngine",
        moves=["e2e4", "g1f3"]
    )
    black = FakeEngine(
        name="WhiteEngine",
        moves=["e7e5", "b8c6"]
    )

    checkmate_fen = "kQK5/8/8/8/8/8/8/8 b - - 0 1"
    _ = play_game(
        round_num=1,
        white=white,
        black=black,
        white_go="depth 1",
        black_go="depth 1",
        shutdown_event=shutdown_event,
        start_fen=checkmate_fen
    )

    assert white.positions == []
    assert black.positions == []


def test_shutdown_event_stops_loop():
    shutdown_event = FakeEvent(Event())

    white = FakeEngine(
        name="WhiteEngine",
        moves=["e2e4", "g1f3"]
    )
    black = FakeEngine(
        name="WhiteEngine",
        moves=["e7e5", "b8c6"]
    )
    
    _ = play_game(
        round_num=1,
        white=white,
        black=black,
        white_go="depth 1",
        black_go="depth 1",
        shutdown_event=shutdown_event,
        start_fen=None,
    )

    assert list(white.moves) == ["g1f3"]
    assert list(black.moves) == ["e7e5", "b8c6"]

def test_invalid_move_terminates_game():
    shutdown_event = Event()

    white = FakeEngine(
        name="WhiteEngine",
        moves=["e2e4", "invalid_move"]
    )
    black = FakeEngine(
        name="WhiteEngine",
        moves=["e7e5", "b8c6"]
    )

    _ = play_game(
        round_num=1,
        white=white,
        black=black,
        white_go="depth 1",
        black_go="depth 1",
        shutdown_event=shutdown_event,
        start_fen=None
    )

    assert list(white.moves) == []
    assert list(black.moves) == ["b8c6"]

def test_illegal_move_terminates_game():
    shutdown_event = Event()

    white = FakeEngine(
        name="WhiteEngine",
        moves=["a1a2"]
    )
    black = FakeEngine(
        name="WhiteEngine",
        moves=["e7e5"]
    )

    _ = play_game(
        round_num=1,
        white=white,
        black=black,
        white_go="depth 1",
        black_go="depth 1",
        shutdown_event=shutdown_event,
        start_fen=None
    )

    assert list(white.moves) == []
    assert list(black.moves) == ["e7e5"]