from datetime import datetime
from pathlib import Path
from threading import Event
from lucidriver.cli import parse_args, validate_args
from lucidriver.custom_io import load_jobs, save_pgn
from lucidriver.custom_types import Job, Player
from lucidriver.engine import UCIEngine
from lucidriver.game import play_game
from lucidriver.runtime import shutdown_event, install_signal_handlers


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
    print(f"Loaded {len(jobs)} jobs from {source}")

    process_jobs(jobs, output_path, shutdown_event)

if __name__ == "__main__":
    main()
