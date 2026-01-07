# /// script
# requires-python = ">=3.13"
# dependencies = ["python-chess"]
# ///

import subprocess, threading, queue, signal, argparse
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

    fen_input = parser.add_mutually_exclusive_group(required=True)

    fen_input.add_argument(
        "--fen",
        type=str,
        help="Single starting position (FEN or 'startpos')"
    )

    fen_input.add_argument(
        "--fen-file",
        type=str,
        help="Path to text file containing one FEN per line"
    )


    parser.add_argument("--white", choices=["sf", "lc0"], required=True)
    parser.add_argument("--black", choices=["sf", "lc0"], required=True)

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

def load_fens(args):
    if args.fen is not None:
        return [args.fen]

    with open(args.fen_file, "r", encoding="utf-8") as f:
        fens = [
            line.strip()
            for line in f
            if line.strip() and not line.lstrip().startswith("#")
        ]

    if not fens:
        raise ValueError("FEN file is empty")

    return fens

def main():
    args = parse_args()


    white = None
    black = None
    try:
        white = UCIEngine(ENGINE_CMDS[args.white])
        black = UCIEngine(ENGINE_CMDS[args.black])
        white_name = args.white
        black_name = args.black

        white_depth, white_nodes = args.white_depth, args.white_nodes
        if white_depth is None and white_nodes is None:
            white_depth = 1
            print("Warning: no limit specified for White; defaulting to depth 1")

        black_depth, black_nodes = args.black_depth, args.black_nodes
        if black_depth is None and black_nodes is None:
            black_depth = 1
            print("Warning: no limit specified for Black; defaulting to depth 1")

        starting_positions = load_fens(args)
        pgn_file = "./outs/" + datetime.now().strftime("%Y-%m-%d_%H%M%S_") \
                            + "sf_vs_lc0.pgn"

        for round_num, fen in enumerate(starting_positions, start=1):
            if shutdown_event.is_set():
                break
            white_go = build_go(args.white_depth, args.white_nodes)
            black_go = build_go(args.black_depth, args.black_nodes)
            moves = play_game(
                white,
                black,
                white_go,
                black_go,
                white_name,
                black_name,
                None if fen == "startpos" else fen
            )
            if not shutdown_event.is_set():
                save_pgn(
                    pgn_file,
                    moves,
                    round_num=round_num,
                    white_plyr=white_name + " at " + white_go,
                    black_plyr=black_name + " at " + black_go,
                    start_fen=None if fen == "startpos" else fen
                )

    finally:
        print("\nShutting down engines...")
        if white:
            white.quit()
        if black:
            black.quit()

if __name__ == "__main__":
    main()
