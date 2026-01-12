import argparse
from typing import Sequence
from argparse import ArgumentParser, Namespace


# ----------------------------
# Argument parsing
# ----------------------------

def parse_args(argv: Sequence[str] | None = None) -> Namespace:
    parser = ArgumentParser(prog="lucidriver")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # run subcommand
    run_parser = subparsers.add_parser("run", help="Run games")
    add_run_args(run_parser)

    # engines subcommand group
    engines_parser = subparsers.add_parser("engines", help="Manage engines")
    engines_subparsers = engines_parser.add_subparsers(dest="verb", required=True)

    add_engine_add(engines_subparsers)
    add_engine_list(engines_subparsers)
    add_engine_remove(engines_subparsers)

    return parser.parse_args(argv)


def validate_args(args: Namespace) -> None:
    if args.csv is None:
        # single-job mode
        if args.white is None or args.black is None:
            raise SystemExit(
                "error: --white and --black are required unless --csv is used"
            )
        
# ----------------------------
# Mode `run`: flags
# ----------------------------

def add_run_args(subparser: ArgumentParser) -> None:
    input_mode = subparser.add_mutually_exclusive_group(required=False)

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

    subparser.add_argument("--white", type=str)
    subparser.add_argument("--black", type=str)

    white_limit = subparser.add_mutually_exclusive_group()
    white_limit.add_argument("--white_depth", type=int)
    white_limit.add_argument("--white_nodes", type=int)

    black_limit = subparser.add_mutually_exclusive_group()
    black_limit.add_argument("--black_depth", type=int)
    black_limit.add_argument("--black_nodes", type=int)

# ----------------------------
# Mode `engines`: subcommands
# ----------------------------

def add_engine_add(subparsers) -> None:
    p = subparsers.add_parser("add", help="Add or update an engine")
    p.add_argument("name", type=str)
    p.add_argument("path", type=str)
    p.add_argument("options", nargs="*", default=[])

def add_engine_list(subparsers) -> None:
    p = subparsers.add_parser("list", help="List configured engines")

def add_engine_remove(subparsers) -> None:
    p = subparsers.add_parser("remove", help="Remove an engine")
    p.add_argument("name", type=str)