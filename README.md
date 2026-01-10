# LUCIDriver

LUCIDriver is a small command-line tool for running automated chess games between UCI engines and exporting the results as PGN files.

It supports:
- Running a single game from a given FEN
- Running many games defined in a CSV file
- Reusing engine processes efficiently across games
- Clean shutdown via Ctrl+C
- Deterministic, testable game orchestration using `python-chess`

Intended primarily for chess players looking for a way to gain middlegame insights about new or obscure opening variations. Not intended for serious engine tournaments or as a general-purpose chess UI.

---

## High-level overview

At a high level, LUCIDriver works as follows:

1. **Input**
   - The user provides either:
     - a single FEN via the CLI, or
     - a CSV file describing multiple jobs
2. **Job loading**
   - Each job specifies:
     - the starting position (FEN)
     - the white and black engines (by key)
     - optional search limits (depth or nodes)
3. **Engine assignment**
   - Engine processes are created lazily and cached
   - Multiple players may share the same underlying engine process
4. **Game execution**
   - Each game is played move-by-move using `python-chess`
   - Engines are queried via UCI
   - The board acts as the sole referee for legality and termination
5. **Output**
   - Completed games are written to a PGN file
   - Termination results are derived from `board.outcome()`
6. **Shutdown**
   - All engine processes are terminated cleanly on exit or Ctrl+C

---

## Project structure

```

lucidriver/
|└src/
| └lucidriver/
|  ├── main.py            # Engine and job orchestration
|  ├── cli.py             # Input handling
|  ├── runtime.py         # Signal handling and shutdown event
|  ├── engine.py          # UCIEngine subprocess wrapper
|  ├── game.py            # Game loop logic
|  ├── custom_io.py       # CSV loading and PGN generation and saving
|  └── custom_types.py    # Typed dicts and lightweight domain objects
└── tests/                # Unit tests

```

---

## Installation and setup

LUCIDriver is currently intended to be run directly from its source tree.

### Requirements

- Python 3.10+
- `python-chess`
- One or more UCI-compatible chess engines (e.g. Stockfish, Lc0)

### Installing Python dependencies

It is recommended to use a virtual environment:

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install python-chess
```

(Additional dependencies may be added over time.)

### Running LUCIDriver

Clone the repository and run it from the project root:

```bash
git clone https://github.com/yourname/lucidriver.git
cd lucidriver
python -m lucidriver --csv path/to/jobs.csv
```

Because the project is run as a module (`python -m lucidriver`), no separate installation step should be required.

To make `lucidriver` available from any directory:

```bash
cd lucidriver
pip install -e .
```

### UCI engines

UCI engines must be downloaded separately and made accessible according to the configuration used by the project (for example, via absolute paths or predefined engine keys).

---

## Core concepts

### Jobs

A **Job** represents a single game to be played. Jobs are typically loaded from a CSV file, but a single job can also be constructed from CLI arguments.

A job contains:
- `fen`: starting position
- `white`, `black`: engine keys
- optional depth or node limits for each side

---

### Engines and Players

- `UCIEngine` represents a running UCI engine subprocess
- Engines are cached and reused across games
- A `Player` combines:
  - a human-readable name
  - a search limit
  - a reference to a `UCIEngine`

Multiple `Player` instances may safely share the same engine process.

---

### Game execution

Games are played by `play_game()`:

- A `chess.Board` is created (optionally from a FEN)
- On each turn:
  - the appropriate engine is queried
  - the returned move is validated and applied
- The game ends when:
  - the board reports a terminal condition, or
  - an invalid move is returned, or
  - a shutdown is requested

The function returns the final `Board`, which is then used to generate PGN output in standard algebraic notation.

---

## Command-line usage

### Run a single game from a FEN

```bash
python -m lucidriver.main --white sf --white_depth 22 --black lc0 --black_nodes 50000 --fen "r1bqkb1r/pppp1ppp/2n2n2/4N3/4P3/8/PPPP1PPP/RNBQKB1R w KQkq - 1 4"
```

### Run multiple games from CSV

```bash
python -m lucidriver.main --csv path/to/jobs.csv
```

Each row in the CSV file must include at least:

* `fen`
* `white`
* `black`

Optional columns: `white_depth`, `white_nodes`, `black_depth`, `black_nodes`.

If `white_depth` and `white_nodes` are both missing in a row, the default is `white_depth=1` (and same for black). Providing _both_ `white_depth` and `white_nodes` raises a `ValueError` (and same for black).

---

## Output

* Games are written to a timestamped PGN file
* Output currently defaults to the `outs/` directory
* PGN headers include engine names, limits, and round number
* Results are derived from `python-chess` game outcomes

---

## Testing philosophy

The test suite focuses on **behavior and contracts**, not implementation details.

In particular:

* Engines are mocked where subprocesses would be expensive
* Game logic is tested using deterministic fake engines
* Signal handling is tested by intercepting handler registration
* Coverage is prioritized for orchestration logic rather than third-party libraries

---

## Design notes

Some deliberate design choices:

* `python-chess` is treated as a trusted authority for rules and termination
* Engine processes are reused aggressively for performance
* Logging is not tested; behavior is
* State is passed explicitly where possible
* Global state is limited to shutdown coordination

The code favors clarity and testability over premature abstraction.

---

## Future ideas

Possible future extensions include:

* A formal `EnginePool` abstraction
* Configurable output directories
* Parallel game execution
* Time controls
* Richer PGN annotations

None of these are required for the current use case.

---

## License

This project is licensed under the terms of the MIT license.