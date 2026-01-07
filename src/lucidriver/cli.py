import argparse

# ----------------------------
# Argument parsing
# ----------------------------

def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="CLI to batch chess engine games with asymmetric per-move limitation"
    )

    input_mode = parser.add_mutually_exclusive_group(required=False)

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


    parser.add_argument("--white", choices=["sf", "lc0"], required=True)
    parser.add_argument("--black", choices=["sf", "lc0"], required=True)

    white_limit = parser.add_mutually_exclusive_group()
    white_limit.add_argument("--white-depth", type=int)
    white_limit.add_argument("--white-nodes", type=int)

    black_limit = parser.add_mutually_exclusive_group()
    black_limit.add_argument("--black-depth", type=int)
    black_limit.add_argument("--black-nodes", type=int)


    return parser.parse_args(argv)