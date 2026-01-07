# /// script
# requires-python = ">=3.13"
# dependencies = ["python-chess"]
# ///

import subprocess, threading, queue, signal, argparse, csv
from datetime import datetime
import chess, chess.pgn # type: ignore

SF_CMD = ["./stockfish/stockfish-windows-x86-64-avx2.exe"]
LC0_CMD = ["./lc0/lc0.exe", "--weights=./lc0/791556.pb.gz"]
ENGINE_CMDS = {"sf": SF_CMD, "lc0": LC0_CMD}

SF_DEPTH_DEFAULT = 24
LC0_NODES_DEFAULT = 128_000

# ----------------------------
# Global shutdown coordination
# ----------------------------

shutdown_event = threading.Event()

def handle_sigint(signum, frame):
    shutdown_event.set()

signal.signal(signal.SIGINT, handle_sigint)

# ----------------------------
# UCI Engine wrapper
# ----------------------------

class UCIEngine:
    def __init__(self, cmd):
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1
        )
        self.q = queue.Queue()
        self.reader = threading.Thread(target=self._reader, daemon=True)
        self.reader.start()
        self._handshake()

    def _reader(self):
        for line in self.proc.stdout: # type: ignore
            self.q.put(line.strip())

    def send(self, cmd):
        if self.proc.poll() is None:
            self.proc.stdin.write(cmd + "\n") # type: ignore
            self.proc.stdin.flush() # type: ignore

    def _handshake(self):
        self.send("uci")
        while not shutdown_event.is_set():
            if self.q.get() == "uciok":
                break
        self.send("isready")
        while not shutdown_event.is_set():
            if self.q.get() == "readyok":
                break

    def set_position(self, moves, fen=None):
        if fen:
            self.send(f"position fen {fen} moves {' '.join(moves)}")
        else:
            self.send(f"position startpos moves {' '.join(moves)}")

    def go(self, limit_cmd):
        self.send(f"go {limit_cmd}")
        while not shutdown_event.is_set():
            try:
                line = self.q.get(timeout=0.1)
            except queue.Empty:
                continue
            if line.startswith("bestmove"):
                return line.split()[1]

        # Cooperative cancellation
        self.send("stop")
        return "(none)"

    def quit(self):
        try:
            self.send("quit")
        finally:
            if self.proc.poll() is None:
                self.proc.terminate()

# ----------------------------
# Game logic
# ----------------------------

def play_game(white, black, white_go, black_go, white_name, black_name, start_fen=None):
    moves = []
    engines = [white, black]
    names = [white_name, black_name]

    if start_fen:
        turn = 0 if start_fen.split()[1] == "w" else 1
    else:
        turn = 0

    while not shutdown_event.is_set():
        engine = engines[turn]
        name = names[turn]
        move_number = len(moves) // 2 + 1

        engine.set_position(moves, start_fen)
        print(f"\rMove {move_number}, {name} thinking...", end="", flush=True)

        move = engine.go(white_go if turn == 0 else black_go)

        if shutdown_event.is_set() or move in ["0000", "(none)", "a1a1"]:
            print("\nGame terminated.")
            break

        moves.append(move)
        print(f"\rMove {move_number}, {name} played: {move}          ")

        turn ^= 1

    return moves


# ----------------------------
# PGN output
# ----------------------------

def save_pgn(filename, moves, event="Engine Match", site="Local",
             round_num=1, white_plyr="NN", black_plyr="NN", start_fen=None):
    game = chess.pgn.Game()

    if start_fen:
        game.headers["FEN"] = start_fen
        game.setup(chess.Board(start_fen))

    node = game
    for move in moves:
        node = node.add_variation(chess.Move.from_uci(move))
    
    result = "*"
    if moves and node.san()[-1] == "#":
        result = "1-0" if len(moves) % 2 == 1 else "0-1"

    game.headers["Event"] = event
    game.headers["Site"] = site
    game.headers["Date"] = datetime.now().strftime("%Y.%m.%d")
    game.headers["Round"] = round_num
    game.headers["White"] = white_plyr
    game.headers["Black"] = black_plyr
    game.headers["Result"] = result

    exporter = chess.pgn.StringExporter(headers=True, variations=False, comments=False)
    pgn_string = game.accept(exporter) + '\n\n\n'
    with open(filename, "a") as f:
        f.write(pgn_string)

# ----------------------------
# Argument parsing
# ----------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description="Run Stockfish vs Lc0 from the command line"
    )

    input_mode = parser.add_mutually_exclusive_group(required=True)

    input_mode.add_argument(
        "--fen",
        type=str,
        help="Single starting position (FEN or 'startpos')"
    )

    input_mode.add_argument(
        "--csv",
        type=str,
        help="Path to CSV file with one game per row"
    )


    parser.add_argument("--white", choices=["sf", "lc0"])
    parser.add_argument("--black", choices=["sf", "lc0"])

    white_limit = parser.add_mutually_exclusive_group()
    white_limit.add_argument("--white-depth", type=int)
    white_limit.add_argument("--white-nodes", type=int)

    black_limit = parser.add_mutually_exclusive_group()
    black_limit.add_argument("--black-depth", type=int)
    black_limit.add_argument("--black-nodes", type=int)


    return parser.parse_args()

# ----------------------------
# Main entry point
# ----------------------------

def build_go(depth, nodes):
    if nodes is not None:
        return f"nodes {nodes}"
    return f"depth {depth}"

def load_jobs_from_csv(csv_path):
    jobs = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            jobs.append({
                "fen": row["fen"].strip(),
                "white": row["white"].strip(),
                "black": row["black"].strip(),
                "white_depth": int(row["white_depth"]) if row["white_depth"] else None,
                "white_nodes": int(row["white_nodes"]) if row["white_nodes"] else None,
                "black_depth": int(row["black_depth"]) if row["black_depth"] else None,
                "black_nodes": int(row["black_nodes"]) if row["black_nodes"] else None,
            })
    if not jobs:
        raise ValueError("CSV file contains no jobs")
    return jobs

def job_from_args(args):
    return {
        "fen": args.fen,
        "white": args.white,
        "black": args.black,
        "white_depth": args.white_depth,
        "white_nodes": args.white_nodes,
        "black_depth": args.black_depth,
        "black_nodes": args.black_nodes,
    }

def load_jobs(args):
    if args.csv:
        return load_jobs_from_csv(args.csv)
    else:
        return [job_from_args(args)]

def main():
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
                engines[white_key] = UCIEngine(ENGINE_CMDS[white_key])
            if black_key not in engines:
                engines[black_key] = UCIEngine(ENGINE_CMDS[black_key])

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
