from argparse import Namespace
import csv
from chess import Board, Termination
from chess.pgn import Game, StringExporter
from datetime import datetime
from pathlib import Path

from lucidriver.custom_types import Job


# ----------------------------
# FEN/CSV input
# ----------------------------

def parse_engine_name(value: str, *, field: str, names:list[str]) -> str:
    value = value.strip()
    if value not in names:
        raise ValueError(f"Invalid engine name for {field}: {value!r}")
    return value

def _job_from_csv_row(row: dict[str, str], names: list[str]) -> Job:
    return {
        "fen": row.get("fen", "").strip() or None,
        "white": parse_engine_name(row["white"], field="white", names=names),
        "black": parse_engine_name(row["black"], field="black", names=names),
        "white_depth": int(row["white_depth"]) if row.get("white_depth") else None,
        "white_nodes": int(row["white_nodes"]) if row.get("white_nodes") else None,
        "black_depth": int(row["black_depth"]) if row.get("black_depth") else None,
        "black_nodes": int(row["black_nodes"]) if row.get("black_nodes") else None,
    }

def load_jobs_from_csv(path: str, names: list[str]) -> list[Job]:
    with open(path, newline="") as f:
        reader = csv.DictReader(f)

        required = {"white", "black"}
        missing = required - set(reader.fieldnames or [])

        if missing:
            raise ValueError(f"CSV missing required columns: {', '.join(sorted(missing))}")

        jobs: list[Job] = []

        for row in reader:
            jobs.append(_job_from_csv_row(row, names))

    return jobs


def job_from_args(args: Namespace, names: list[str]) -> Job:
    return {
        "fen": args.fen,
        "white": parse_engine_name(args.white, field="white", names=names),
        "black": parse_engine_name(args.black, field="black", names=names),
        "white_depth": args.white_depth,
        "white_nodes": args.white_nodes,
        "black_depth": args.black_depth,
        "black_nodes": args.black_nodes,
    }

def load_jobs(args: Namespace, names: list[str]) -> list[Job]:
    if args.csv:
        return load_jobs_from_csv(args.csv, names)
    else:
        return [job_from_args(args, names)]

# ----------------------------
# PGN output
# ----------------------------

def make_pgn(board: Board,
             event: str = "Engine Match",
             site: str = "Local",
             round_num: int = 1,
             white_plyr: str = "NN",
             black_plyr: str = "NN",
             start_fen: str | None = None
             ) -> str:
    game = Game().from_board(board)
    outcome = board.outcome(claim_draw=True)

    if outcome is not None:
        termination = outcome.termination

        comment_map = {
            Termination.CHECKMATE: "Checkmate",
            Termination.STALEMATE: "Stalemate",
            Termination.INSUFFICIENT_MATERIAL: "Draw by insufficient material",
            Termination.THREEFOLD_REPETITION: "Draw by threefold repetition",
            Termination.FIFTY_MOVES: "Draw by fifty-move rule",
            Termination.SEVENTYFIVE_MOVES: "Draw by seventy-five-move rule",
        }

        comment = comment_map.get(termination)
        if comment:
            game.end().comment = comment

    if start_fen:
        game.headers["FEN"] = start_fen

    game.headers["Event"] = event
    game.headers["Site"] = site
    game.headers["Date"] = datetime.now().strftime("%Y.%m.%d")
    game.headers["Round"] = str(round_num)
    game.headers["White"] = white_plyr
    game.headers["Black"] = black_plyr
    if outcome is not None:
        game.headers["Result"] = outcome.result()

    exporter = StringExporter(headers=True, variations=False, comments=True)
    pgn = game.accept(exporter) + '\n\n\n'
    return pgn

def write_pgn(path: Path, pgn: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(pgn)

def save_pgn(path: Path | str, *args, **kwargs) -> None:
    path = Path(path)
    pgn = make_pgn(*args, **kwargs)
    write_pgn(path, pgn)