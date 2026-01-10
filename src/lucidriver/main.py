'''
Docstring for lucidriver.main

If this is your first time here: start by reading `main()`, then go to `process_jobs()`,
then read `play_game()` in `game.py`, and then read `save_pgn()` in `custom_io.py`.

The general flow of data is as follows:
 1. Input is taken from the command line; `parse_args()` in `cli.py` determines whether
 FEN or CSV has been given.
 2. If CSV, each row of the CSV is compiled into a `Job` (`TypedDict`, see 
 `custom_types.py`). If FEN, it is compiled into a single `Job` by itself.
 3. Within `process_jobs()`, for each `Job`, `assign_players()` reads the data and, if
 necessary, starts an engine process (`UCIEngine`, see `engine.py`). It  then bundles 
 the appropriate engine process with a name and a limit command into a `Player` object.
    3a. Note that `assign_players()` re-uses live engine processes if possible. Engine 
    processes are currently only terminated when the main loop has finished.
 4. `process_jobs()` passes the `Player` objects and the starting position (`start_fen`)
 to `play_game()`.
 5. `play_game()` orchestrates a game between the two `Player` objects, and uses a 
 `python_chess` `Board` to keep track of game state and history.
 6. When the game is over, `play_game()` returns the `Board` object, containing the full
 game: all the moves and the result.
 7. `process_jobs()` then passes the `Board`, along with an output path and some game
 metadata, to `save_pgn()`.
 8. `save_pgn()` passes the `Board` to `make_pgn()` which constructs the string, and
 passes that string with the output path to `write_pgn()`.
 9. `main()` then restarts the loop by moving onto the next `Job`.
 10. Once all `Job` objects have been processed, the last thing that happens in `main()`
 is the execution of a `finally` statement, which calls the `quit()` method of all the
 engine processes that were started.

At any time the process can be interrupted via `Ctrl+C` (or the equivalent on other
systems). This is ensured by passing around a `shutdown_event`; see `runtime.py`.
'''


from datetime import datetime
from pathlib import Path
from threading import Event
from lucidriver.cli import parse_args, validate_args
from lucidriver.custom_io import load_jobs, save_pgn
from lucidriver.custom_types import Job, Player
from lucidriver.engine import UCIEngine
from lucidriver.game import play_game
from lucidriver.runtime import install_signal_handlers


SF_PATHS = ["./stockfish/stockfish-windows-x86-64-avx2.exe"]
LC0_PATHS = ["./lc0/lc0.exe", "--weights=./lc0/791556.pb.gz"]
ENGINE_PATHS = {"sf": SF_PATHS, "lc0": LC0_PATHS}

def make_filename(args):
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S_")
    out_dir = Path("outs")

    if args.csv:
        csv_path = Path(args.csv)
        base_name = csv_path.stem
    else:
        base_name = "games_from_fen"

    filename = timestamp + base_name
    return (out_dir / filename).with_suffix(".pgn")



def build_go(job: Job, side):
    depth = job[side.lower() + "_depth"]
    nodes = job[side.lower() + "_nodes"]

    if nodes and depth:
        raise ValueError(f"Both depth {depth} and nodes {nodes} specified for {side}")
    elif nodes is not None:
        return f"nodes {nodes}"
    elif depth is not None:
        return f"depth {depth}"
    else:
        print(f"Warning: no limit specified for {side}; defaulting to depth 1")
        return "depth 1"

def assign_players(job: Job,
                   shutdown_event: Event,
                   cache: dict[str, UCIEngine]
                   ) -> tuple[Player, Player]:
    white_key = job["white"]
    black_key = job["black"]
    white_go = build_go(job, "white")
    black_go = build_go(job, "black")

    if white_key not in cache:
        cache[white_key] = UCIEngine(
            ENGINE_PATHS[white_key],
            shutdown_event=shutdown_event,
        )

    if black_key not in cache:
        cache[black_key] = UCIEngine(
            ENGINE_PATHS[black_key],
            shutdown_event=shutdown_event,
        )

    white = Player(name=white_key, 
                   engine=cache[white_key],
                   limit=white_go
                   )
    black = Player(name=black_key, 
                   engine=cache[black_key],
                   limit=black_go
                   )

    return white, black

def shutdown_engines(cache: dict[str, UCIEngine]) -> None:
    for engine in cache.values():
        engine.quit()

def process_jobs(jobs, output_path, shutdown_event) -> None:
    engines_cache = {}
    try:
        for round_num, job in enumerate(jobs, start=1):
            white, black = assign_players(job, shutdown_event, engines_cache)
            start_fen = job["fen"] or None

            board = play_game(
                round_num=round_num,
                white=white,
                black=black,
                shutdown_event=shutdown_event,
                start_fen=start_fen
            )

            save_pgn(
                path=output_path,
                board=board,
                round_num=round_num,
                white_plyr=f"{white.name} at {white.limit}",
                black_plyr=f"{black.name} at {black.limit}",
                start_fen=start_fen
            )

    finally:
        shutdown_engines(engines_cache)


def main() -> None:
    shutdown_event = install_signal_handlers()
    
    args = parse_args()
    validate_args(args)
    output_path = make_filename(args)
    
    jobs = load_jobs(args)
    source = "CSV" if args.csv else "FEN"
    print(f"\nLoaded {len(jobs)} jobs from {source}.\n")

    process_jobs(jobs, output_path, shutdown_event)

if __name__ == "__main__":
    main()
