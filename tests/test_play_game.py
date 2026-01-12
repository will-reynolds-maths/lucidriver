from threading import Event
from chess import parse_square

from lucidriver.game import play_game
from lucidriver.custom_types import Player


class FakeEngine:
    def __init__(self, moves: list[str]):
        self.moves = iter(moves)
        self.positions = []

    def set_position(self, board):
        self.positions.append(board.fen())

    def go(self, limit: str) -> str:
        return next(self.moves)
    
    def quit(self):
        ...

class EventDriver:
    def __init__(self, event):
        self.event = event
    
    def set(self):
        self.event.set()
    
    def is_set(self):
        b = self.event.is_set()
        self.set()
        return b


def test_game_stops_when_board_already_over():
    shutdown_event = Event()

    white_engine = FakeEngine(moves=["e2e4", "g1f3"])
    black_engine = FakeEngine(moves=["e7e5", "b8c6"])

    white = Player(
        name="white",
        engine=white_engine,
        limit="depth 1"
    )
    black = Player(
        name="black",
        engine=black_engine,
        limit="depth 1"
    )

    checkmate_fen = "kQK5/8/8/8/8/8/8/8 b - - 0 1"
    _ = play_game(
        round_num=1,
        white=white,
        black=black,
        shutdown_event=shutdown_event,
        start_fen=checkmate_fen
    )

    assert white_engine.positions == []
    assert black_engine.positions == []


def test_shutdown_event_stops_loop():
    shutdown_event = EventDriver(Event())

    white_engine = FakeEngine(moves=["e2e4", "g1f3"])
    black_engine = FakeEngine(moves=["e7e5", "b8c6"])

    white = Player(
        name="white",
        engine=white_engine,
        limit="depth 1"
    )
    black = Player(
        name="black",
        engine=black_engine,
        limit="depth 1"
    )
    
    _ = play_game(
        round_num=1,
        white=white,
        black=black,
        shutdown_event=shutdown_event, # type: ignore[arg-type]
        start_fen=None,
    )

    assert list(white_engine.moves) == ["g1f3"]
    assert list(black_engine.moves) == ["e7e5", "b8c6"]


def test_invalid_move_terminates_game():
    shutdown_event = Event()

    white_engine = FakeEngine(moves=["e2e4", "invalid_move"])
    black_engine = FakeEngine(moves=["e7e5", "b8c6"])

    white = Player(
        name="white",
        engine=white_engine,
        limit="depth 1"
    )
    black = Player(
        name="black",
        engine=black_engine,
        limit="depth 1"
    )

    _ = play_game(
        round_num=1,
        white=white,
        black=black,
        shutdown_event=shutdown_event,
        start_fen=None
    )

    assert list(white_engine.moves) == []
    assert list(black_engine.moves) == ["b8c6"]


def test_illegal_move_terminates_game():
    shutdown_event = Event()

    white_engine = FakeEngine(moves=["a1a2"])
    black_engine = FakeEngine(moves=["e7e5"])

    white = Player(
        name="white",
        engine=white_engine,
        limit="depth 1"
    )
    black = Player(
        name="black",
        engine=black_engine,
        limit="depth 1"
    )

    _ = play_game(
        round_num=1,
        white=white,
        black=black,
        shutdown_event=shutdown_event,
        start_fen=None
    )

    assert list(white_engine.moves) == []
    assert list(black_engine.moves) == ["e7e5"]


def test_play_game_alternates_white_and_black():
    shutdown_event = Event()

    white_engine = FakeEngine(moves=["b7a6", "b2c3"])
    black_engine = FakeEngine(moves=["c7c3", "f8a3"])

    white = Player(
        name="white",
        engine=white_engine,
        limit="depth 1"
    )
    black = Player(
        name="black",
        engine=black_engine,
        limit="depth 1"
    )

    # Set up mate-in-2
    board = play_game(
        round_num=1,
        white=white,
        black=black,
        shutdown_event=shutdown_event,
        start_fen="Q4b2/1Brk1p2/4ppb1/3p4/3P1q2/2P4p/PP1N1P2/2KR4 w - - 0 1",
    )

    # Check board state is correct
    assert board.fullmove_number == 3
    assert board.piece_at(parse_square("a6")) is not None
    assert board.piece_at(parse_square("a3")) is not None

    # Check engines were alternated
    # Unwind the game and verify engine positions exactly
    board.pop()

    assert board.fen() == black_engine.positions[1]
    board.pop()

    assert board.fen() == white_engine.positions[1]
    board.pop()

    assert board.fen() == black_engine.positions[0]
    board.pop()

    assert board.fen() == white_engine.positions[0]

    assert board.move_stack == []