import pytest
import threading
from lucidriver.main import assign_players, shutdown_engines
from lucidriver.custom_types import Job



def test_assign_players_creates_and_reuses_engines():
    engines = {}
    job: Job = {
        "white": "sf",
        "black": "lc0",
        "white_depth": 4,
        "white_nodes": None,
        "black_depth": None,
        "black_nodes": 100,
        "fen": "startpos",
    }
    shutdown_event = threading.Event()

    white1, black1 = assign_players(job, shutdown_event, engines)

    white2, black2 = assign_players(job, shutdown_event, engines)

    assert white1.engine is white2.engine
    assert black1.engine is black2.engine
    assert len(engines) == 2


def test_shutdown_engines_calls_quit_on_all_engines(mocker):
    e1 = mocker.Mock()
    e2 = mocker.Mock()

    engines = {"sf": e1, "lc0": e2}

    shutdown_engines(engines)

    e1.quit.assert_called_once()
    e2.quit.assert_called_once()
