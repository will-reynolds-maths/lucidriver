from datetime import datetime
from lucidriver.cli import parse_args, validate_args
from lucidriver.custom_io import load_jobs, save_pgn
from lucidriver.custom_types import Job
from lucidriver.engine import UCIEngine
from lucidriver.game import play_game
from lucidriver.runtime import shutdown_event, install_signal_handlers


SF_PATHS = ["./stockfish/stockfish-windows-x86-64-avx2.exe"]
LC0_PATHS = ["./lc0/lc0.exe", "--weights=./lc0/791556.pb.gz"]
ENGINE_PATHS = {"sf": SF_PATHS, "lc0": LC0_PATHS}

def build_go(depth, nodes, side):
    if nodes and depth:
        raise ValueError(f"Both depth {depth} and nodes {nodes} specified for {side}")
    elif nodes is not None:
        return f"nodes {nodes}"
    elif depth is not None:
        return f"depth {depth}"
    else:
        print(f"Warning: no limit specified for {side}; defaulting to depth 1")
        return "depth 1"

def refresh_engines_cache(
    engines: dict[str, UCIEngine],
    job: Job,
    shutdown_event,
) -> tuple[UCIEngine, str, UCIEngine, str]:
    white_key = job["white"]
    black_key = job["black"]

    if white_key not in engines:
        engines[white_key] = UCIEngine(
            white_key,
            ENGINE_PATHS[white_key],
            shutdown_event=shutdown_event,
        )

    if black_key not in engines:
        engines[black_key] = UCIEngine(
            black_key,
            ENGINE_PATHS[black_key],
            shutdown_event=shutdown_event,
        )

    white_engine = engines[white_key]
    black_engine = engines[black_key]

    white_go = build_go(job["white_depth"], job["white_nodes"], "White")
    black_go = build_go(job["black_depth"], job["black_nodes"], "Black")

    return white_engine, white_go, black_engine, black_go

def shutdown_engines(cache: dict[str, UCIEngine]) -> None:
    for engine in cache.values():
        engine.quit()



def main():
    install_signal_handlers()
    
    args = parse_args()
    validate_args(args)
    jobs = load_jobs(args)

    engines_cache = {}
    try:
        pgn_file = (
            "./outs/"
            + datetime.now().strftime("%Y-%m-%d_%H%M%S_")
            + "engine_games.pgn"
        )

        for round_num, job in enumerate(jobs, start=1):
            white, white_go, black, black_go = refresh_engines_cache(engines_cache,
                                                                     job,
                                                                     shutdown_event)

            board = play_game(
                round_num,
                white,
                black,
                white_go,
                black_go,
                shutdown_event,
                job["fen"] if job["fen"] else None
            )

            save_pgn(
                pgn_file,
                board,
                round_num=round_num,
                white_plyr=f"{white.name} at {white_go}",
                black_plyr=f"{black.name} at {black_go}",
                start_fen=job["fen"] if job["fen"] else None,
            )

    finally:
        shutdown_engines(engines_cache)


if __name__ == "__main__":
    main()
