# /// script
# requires-python = ">=3.13"
# dependencies = ["python-chess"]
# ///

import subprocess
import threading
import queue
import signal
from datetime import datetime
import argparse
import chess # type: ignore
import chess.pgn # type: ignore

SF_DATA = ["./stockfish/stockfish-windows-x86-64-avx2.exe"]
LC0_DATA = ["./lc0/lc0.exe", "--weights=./lc0/791556.pb.gz"]

SF_DEPTH = 24
LC0_NODES = 128_000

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

def play_game(sf, lc0, sf_depth, lc0_nodes, start_fen=None):
    moves = []
    engines = [sf, lc0]
    names = ["Stockfish", "Lc0"]
    turn = 0

    while not shutdown_event.is_set():
        engine = engines[turn]
        name = names[turn]
        move_number = len(moves) // 2 + 1

        engine.set_position(moves, start_fen)
        print(f"\rMove {move_number}, {name} thinking...", end="", flush=True)

        if engine is sf:
            move = engine.go(f"depth {sf_depth}")
        else:
            move = engine.go(f"nodes {lc0_nodes}")

        if shutdown_event.is_set() or move in ("0000", "(none)"):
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
             round_num=1, white="Stockfish", black="Lc0", start_fen=None):
    game = chess.pgn.Game()
        
    date = datetime.now().strftime("%Y.%m.%d")

    result = "*"
    if moves and moves[-1] in ["0000", "(none)", "a1a1"]:
        result = "1-0" if len(moves) % 2 == 0 else "0-1"

    game.headers["Event"] = event
    game.headers["Site"] = site
    game.headers["Date"] = date
    game.headers["Round"] = round_num
    game.headers["White"] = white
    game.headers["Black"] = black
    game.headers["Result"] = result

    if start_fen:
        game.headers["FEN"] = start_fen
        game.setup(chess.Board(start_fen))

    while moves[-1] in ["0000", "(none)", "a1a1"]:
        moves.pop()

    node = game
    for move in moves:
        node = node.add_variation(chess.Move.from_uci(move))

    exporter = chess.pgn.StringExporter(headers=True, variations=False, comments=False)
    pgn_string = game.accept(exporter)
    with open(filename, "a") as f:
        f.write(pgn_string)

# ----------------------------
# Argument parser
# ----------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description="Run Stockfish vs Lc0 from the command line"
    )

    parser.add_argument(
        "--fen",
        type=str,
        default="startpos",
        help="Starting position in FEN (default: startpos)"
    )

    parser.add_argument(
        "--sf-depth",
        type=int,
        default=SF_DEPTH,
        help=f"Stockfish search depth (default: {SF_DEPTH})"
    )

    parser.add_argument(
        "--lc0-nodes",
        type=int,
        default=LC0_NODES,
        help=f"Lc0 node limit per move (default: {LC0_NODES})"
    )

    return parser.parse_args()

# ----------------------------
# Main entry point
# ----------------------------

def main():
    args = parse_args()

    sf = None
    lc0 = None
    try:
        sf = UCIEngine(SF_DATA)
        lc0 = UCIEngine(LC0_DATA)

        sf_depth = args.sf_depth
        lc0_nodes = args.lc0_nodes
        starting_positions = [args.fen]

        for round_num, fen in enumerate(starting_positions, start=1):
            if shutdown_event.is_set():
                break
            moves = play_game(
                sf,
                lc0,
                sf_depth,
                lc0_nodes,
                None if fen == "startpos" else fen
            )
            if not shutdown_event.is_set():
                pgn_file = datetime.now().strftime("%Y-%m-%d_%H%M%S_") + "sf_vs_lc0.pgn"
                save_pgn(
                    pgn_file,
                    moves,
                    round_num=round_num,
                    start_fen=None if fen == "startpos" else fen
                )

    finally:
        print("\nShutting down engines...")
        if sf:
            sf.quit()
        if lc0:
            lc0.quit()

if __name__ == "__main__":
    main()
