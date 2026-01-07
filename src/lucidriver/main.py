from datetime import datetime
from lucidriver.cli import parse_args
from lucidriver.custom_io import load_jobs, save_pgn
from lucidriver.engine import UCIEngine
from lucidriver.game import play_game
from lucidriver.runtime import shutdown_event, install_signal_handlers


SF_CMD = ["./stockfish/stockfish-windows-x86-64-avx2.exe"]
LC0_CMD = ["./lc0/lc0.exe", "--weights=./lc0/791556.pb.gz"]
ENGINE_CMDS = {"sf": SF_CMD, "lc0": LC0_CMD}

def build_go(depth, nodes, side):
    if nodes and depth:
        raise ValueError("Both depth and nodes specified for one side")
    elif nodes is not None:
        return f"nodes {nodes}"
    elif depth is not None:
        return f"depth {depth}"
    else:
        print(f"Warning: no limit specified for {side}; defaulting to depth 1")
        return "depth 1"

def main():
    install_signal_handlers()
    
    args = parse_args()
    if args.csv is None:
        # single-job mode
        if args.white is None or args.black is None:
            raise SystemExit(
                "error: --white and --black are required unless --csv is used"
            )
    jobs = load_jobs(args)

    engines = {}
    try:
        pgn_file = (
            "./outs/"
            + datetime.now().strftime("%Y-%m-%d_%H%M%S_")
            + "engine_games.pgn"
        )

        for round_num, job in enumerate(jobs, start=1):
            white_key = job["white"]
            black_key = job["black"]

            if white_key not in engines:
                engines[white_key] = UCIEngine(ENGINE_CMDS[white_key], shutdown_event=shutdown_event)
            if black_key not in engines:
                engines[black_key] = UCIEngine(ENGINE_CMDS[black_key], shutdown_event=shutdown_event)

            white = engines[white_key]
            black = engines[black_key]

            white_go = build_go(job["white_depth"], job["white_nodes"], "White")
            black_go = build_go(job["black_depth"], job["black_nodes"], "Black")

            board = play_game(
                round_num,
                white,
                black,
                white_go,
                black_go,
                white_key,
                black_key,
                shutdown_event,
                job["fen"] if job["fen"] else None
            )

            save_pgn(
                pgn_file,
                board,
                round_num=round_num,
                white_plyr=f"{white_key} at {white_go}",
                black_plyr=f"{black_key} at {black_go}",
                start_fen=job["fen"] if job["fen"] else None,
            )

    finally:
        for engine in engines.values():
            engine.quit()


if __name__ == "__main__":
    main()
