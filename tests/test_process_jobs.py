import pytest

from pathlib import Path
from threading import Event

from lucidriver.custom_types import Job
from lucidriver.main import process_jobs


class FakePlayer:
    def __init__(self, name, limit):
        self.name = name
        self.limit = limit


def test_shutdown_engines_called_after_process_jobs(mocker):
    engines_cache = {"lc0": False}

    fake_shutdown_engines = mocker.Mock()
    
    job: Job = {"fen": None, 
                "white": "sf", 
                "black": "sf", 
                "white_depth": 10, 
                "white_nodes": None, 
                "black_depth": 10, 
                "black_nodes": None
                }
    jobs = [job]
    registry = {"sf": ["./stockfish"]}

    def fake_assign_players(job, registry, shutdown_event, engines_cache):
        return (
            FakePlayer("white", "depth 10"),
            FakePlayer("black", "depth 10")
        )
    
    def fake_play_game(round_num, white, black, shutdown_event, start_fen):
        return "board"
    
    def fake_save_pgn(*args, **kwargs):
        return None
    
    mocker.patch("lucidriver.main.assign_players", fake_assign_players)
    mocker.patch("lucidriver.main.play_game", fake_play_game)
    mocker.patch("lucidriver.main.save_pgn", fake_save_pgn)
    mocker.patch("lucidriver.main.shutdown_engines", fake_shutdown_engines)

    process_jobs(jobs, registry, Path("."), Event(), engines_cache)  

    fake_shutdown_engines.assert_called_once_with(engines_cache)


def test_process_jobs_shuts_down_engines_despite_exception(mocker):
    engines_cache = {"lc0": False}

    fake_shutdown_engines = mocker.Mock()
    
    job: Job = {"fen": None, 
                "white": "sf", 
                "black": "sf", 
                "white_depth": 10, 
                "white_nodes": None, 
                "black_depth": 10, 
                "black_nodes": None
                }
    jobs = [job]
    registry = {"sf": ["./stockfish"]}

    def fake_assign_players(job, registry, shutdown_event, engines_cache):
        return (
            FakePlayer("white", "depth 10"),
            FakePlayer("black", "depth 10")
        )
    
    def fake_play_game(round_num, white, black, shutdown_event, start_fen):
        raise RuntimeError("boom")
    
    def fake_save_pgn(*args, **kwargs):
        return None
    
    mocker.patch("lucidriver.main.assign_players", fake_assign_players)
    mocker.patch("lucidriver.main.play_game", fake_play_game)
    mocker.patch("lucidriver.main.save_pgn", fake_save_pgn)
    mocker.patch("lucidriver.main.shutdown_engines", fake_shutdown_engines)

    with pytest.raises(RuntimeError):
        process_jobs(jobs, registry, Path("."), Event(), engines_cache)  

    fake_shutdown_engines.assert_called_once_with(engines_cache)