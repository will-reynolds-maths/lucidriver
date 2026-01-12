'''
Docstring for lucidriver.main

If this is your first time here:
- start by reading `main()`
- then read `run_games()`
- then `process_jobs()`
- then `play_game()` in `game.py`
- and finally `save_pgn()` in `custom_io.py`

High-level control flow
----------------------

`main()` is a thin dispatcher. It parses command-line arguments and routes execution
into one of two modes:

- `run` mode: play one or more games
- `engines` mode: manage the engine registry (add, remove, list)

This docstring describes the `run` mode flow.

General data flow in run mode
-----------------------------

1. Command-line arguments are parsed in `cli.py`. Subcommands determine whether the
   user is running games (`run`) or managing engines (`engines`).

2. In `run` mode, arguments are validated and passed to `run_games()`.

3. `run_games()`:
   - installs signal handlers and creates a `shutdown_event`
   - loads the engine registry from `config.json`
   - loads all requested jobs via `load_jobs()`
   - delegates execution to `process_jobs()`

4. Input jobs:
   - If CSV input is provided, each row is compiled into a `Job`
     (`TypedDict`, see `custom_types.py`).
   - If a single FEN is provided, it is compiled into a single `Job`.

5. Inside `process_jobs()`, for each `Job`:
   - `assign_players()` reads the job data and engine registry
   - engine processes (`UCIEngine`, see `engine.py`) are started if needed
   - engine processes are cached and reused where possible
   - each engine is paired with a name and a limit command to form a `Player`

   Note:
   Engine processes are reused across games and are only terminated when all jobs
   have finished or execution is interrupted.

6. `process_jobs()` passes:
   - the two `Player` objects
   - the starting position (`start_fen`, if any)
   to `play_game()`.

7. `play_game()`:
   - orchestrates a game between the two `Player` objects
   - uses a `python_chess.Board` to track game state and history
   - alternates moves until the game ends or execution is interrupted

8. When the game ends, `play_game()` returns the `Board`, containing:
   - the full move list
   - the final result

9. `process_jobs()` passes the `Board`, along with output metadata, to `save_pgn()`.

10. `save_pgn()`:
    - converts the `Board` into PGN via `make_pgn()`
    - appends the PGN to the output file

11. Once all jobs are processed, `process_jobs()` ensures that all engine processes
    are cleanly shut down via a `finally` block.

Shutdown and interruption
-------------------------

At any time, execution can be interrupted via Ctrl+C (or the equivalent on other
systems). Signal handlers set a shared `shutdown_event` (see `runtime.py`), which is
checked cooperatively throughout the codebase to ensure clean termination.
'''


from argparse import Namespace
from datetime import datetime
from pathlib import Path
from threading import Event

from lucidriver.cli import parse_args, validate_args
from lucidriver.custom_io import load_jobs, save_pgn
from lucidriver.custom_types import Job, Player
from lucidriver.engine import UCIEngine
from lucidriver.engines_registry import handle_engines_command, load_engines_registry
from lucidriver.game import play_game
from lucidriver.runtime import install_signal_handlers


def make_filename(args: Namespace):
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S_")
    out_dir = Path("outs")

    if args.csv:
        csv_path = Path(args.csv)
        base_name = csv_path.stem
    else:
        base_name = "games_from_fen"

    filename = timestamp + base_name
    return (out_dir / filename).with_suffix(".pgn")

def build_go(job: Job, side: str):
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
                   registry: dict[str, list[str]],
                   shutdown_event: Event,
                   cache: dict[str, UCIEngine]
                   ) -> tuple[Player, Player]:
    white_key = job["white"]
    black_key = job["black"]
    white_go = build_go(job, "white")
    black_go = build_go(job, "black")

    if white_key not in cache:
        cache[white_key] = UCIEngine(
            registry[white_key],
            shutdown_event=shutdown_event,
        )

    if black_key not in cache:
        cache[black_key] = UCIEngine(
            registry[black_key],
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

def process_jobs(jobs: list[Job],
                 registry: dict[str, list[str]],
                 output_path: Path,
                 shutdown_event: Event,
                 engines_cache={}
                 ) -> None:
    try:
        for round_num, job in enumerate(jobs, start=1):
            white, black = assign_players(job, registry, shutdown_event, engines_cache)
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


def run_games(registry_path: Path, args: Namespace) -> None:
    shutdown_event = install_signal_handlers()
    
    validate_args(args)
    output_path = make_filename(args)
    
    registry = load_engines_registry(registry_path)
    names = list(registry.keys())
    jobs = load_jobs(args, names)
    source = "CSV" if args.csv else "FEN"
    print(f"\nLoaded {len(jobs)} jobs from {source}.\n")

    process_jobs(jobs, registry, output_path, shutdown_event)


def main() -> None:
    try:
        args = parse_args()
        registry_path = Path("config.json")

        if args.command == "run":
            run_games(registry_path, args)
        elif args.command == "engines":
            handle_engines_command(registry_path, args)
        else:
            raise RuntimeError(f"Unhandled command: {args.command}")
    except RuntimeError as e:
        raise SystemExit(
            f"\nError: {e}"
        )


if __name__ == "__main__":
    main()
