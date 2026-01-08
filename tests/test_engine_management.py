import pytest
import threading
from lucidriver.main import refresh_engines_cache, shutdown_engines
from lucidriver.custom_types import Job



def test_load_engines_creates_and_reuses():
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

    white1, _, black1, _ = refresh_engines_cache(engines, job, shutdown_event)

    white2, _, black2, _ = refresh_engines_cache(engines, job, shutdown_event)

    assert white1 is white2
    assert black1 is black2
    assert len(engines) == 2


def test_shutdown_engines_calls_quit_on_all_engines(mocker):
    e1 = mocker.Mock()
    e2 = mocker.Mock()

    engines = {"sf": e1, "lc0": e2}

    shutdown_engines(engines)

    e1.quit.assert_called_once()
    e2.quit.assert_called_once()
