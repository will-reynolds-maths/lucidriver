import threading
import pytest
from chess import Board
from lucidriver.engine import UCIEngine


class FakeProcess:
    def __init__(self, stdout_lines):
        self.stdin = self
        self.stdout = stdout_lines
        self.writes = []
        self._terminated = False

    def write(self, data):
        self.writes.append(data.strip())

    def flush(self):
        pass

    def poll(self):
        return None if not self._terminated else 0

    def terminate(self):
        self._terminated = True


def stdout_gen(lines):
    for line in lines:
        yield line + "\n"


def make_engine(monkeypatch, stdout_lines):
    fake_proc = FakeProcess(stdout_gen(stdout_lines))

    def fake_popen(*args, **kwargs):
        return fake_proc

    monkeypatch.setattr("subprocess.Popen", fake_popen)

    shutdown_event = threading.Event()
    engine = UCIEngine("", ["fake-engine"], shutdown_event)
    return engine, fake_proc, shutdown_event


def test_uci_handshake(monkeypatch):
    engine, proc, _ = make_engine(
        monkeypatch,
        stdout_lines=["uciok", "readyok"]
    )

    assert "uci" in proc.writes
    assert "isready" in proc.writes


def test_set_position_sends_fen(monkeypatch):
    engine, proc, _ = make_engine(
        monkeypatch,
        stdout_lines=["uciok", "readyok"]
    )

    board = Board()
    engine.set_position(board)

    assert proc.writes[-1].startswith("position fen ")
    assert board.fen() in proc.writes[-1]


def test_go_returns_bestmove(monkeypatch):
    engine, proc, _ = make_engine(
        monkeypatch,
        stdout_lines=["uciok", "readyok", "bestmove e2e4"]
    )

    move = engine.go("depth 1")
    assert move == "e2e4"
    assert "go depth 1" in proc.writes


def test_go_shutdown_returns_none(monkeypatch):
    engine, proc, shutdown = make_engine(
        monkeypatch,
        stdout_lines=["uciok", "readyok"]
    )

    shutdown.set()
    move = engine.go("depth 1")

    assert move == "(none)"
    assert "stop" in proc.writes


def test_quit_terminates_process(monkeypatch):
    engine, proc, _ = make_engine(
        monkeypatch,
        stdout_lines=["uciok", "readyok"]
    )

    engine.quit()
    assert proc._terminated is True
