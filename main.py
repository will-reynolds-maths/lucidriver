# /// script
# requires-python = ">=3.13"
# dependencies = ["python-chess"]
# ///

from datetime import datetime
from cli import parse_args
from fen_csv_pgn_io import load_jobs, save_pgn
from engine import UCIEngine
from game import play_game
from runtime import shutdown_event, install_signal_handlers

SF_CMD = ["./stockfish/stockfish-windows-x86-64-avx2.exe"]
LC0_CMD = ["./lc0/lc0.exe", "--weights=./lc0/791556.pb.gz"]
ENGINE_CMDS = {"sf": SF_CMD, "lc0": LC0_CMD}

def build_go(depth, nodes):
    if nodes is not None:
        return f"nodes {nodes}"
    return f"depth {depth}"

def main():
    install_signal_handlers()

    args = parse_args()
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

            white_go = build_go(job["white_depth"], job["white_nodes"])
            black_go = build_go(job["black_depth"], job["black_nodes"])

            moves = play_game(
                white,
                black,
                white_go,
                black_go,
                white_key,
                black_key,
                shutdown_event,
                job["fen"]
            )

            save_pgn(
                pgn_file,
                moves,
                round_num=round_num,
                white_plyr=f"{white_key} at {white_go}",
                black_plyr=f"{black_key} at {black_go}",
                start_fen=None if job["fen"] == "startpos" else job["fen"],
            )

    finally:
        for engine in engines.values():
            engine.quit()


if __name__ == "__main__":
    main()
