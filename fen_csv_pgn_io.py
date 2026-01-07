import csv
import chess, chess.pgn # type: ignore
from datetime import datetime

# ----------------------------
# FEN/CSV input
# ----------------------------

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

# ----------------------------
# PGN output
# ----------------------------

def save_pgn(filename,
             moves,
             event="Engine Match",
             site="Local",
             round_num=1,
             white_plyr="NN",
             black_plyr="NN",
             start_fen=None):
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