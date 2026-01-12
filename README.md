# Lucid River

Lucid River is a small command-line tool for running automated chess games between UCI engines and exporting the results as PGN files.

It supports:
- Running a single game from a given FEN
- Running many games defined in a CSV file
- Reusing engine processes efficiently across games
- Clean shutdown via Ctrl+C
- Deterministic, testable game orchestration using `python-chess`

Intended primarily for chess players looking to automate exploratory analysis of new or obscure opening variations. Not intended for serious engine tournaments or as a general-purpose chess UI.

---

## High-level overview

At a high level, Lucid River works as follows:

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
   - Multiple players may share the same underlying engine process within and across games
4. **Game execution**
   - Each game is played move-by-move using `python-chess`
   - Engines are queried via UCI
   - The board acts as the sole referee for legality and termination
5. **Output**
   - Completed games are written to a PGN file
   - Game results are derived from `board.outcome()`
6. **Shutdown**
   - All engine processes are terminated cleanly on exit or Ctrl+C

---

## Package structure

```

lucidriver/
| └src/
|  └lucidriver/
|   ├── main.py             # Engine and job orchestration
|   ├── cli.py              # Input handling
|   ├── runtime.py          # Signal handling and shutdown event
|   ├── engine.py           # UCIEngine subprocess wrapper
|   ├── engines_registry.py # Config file management
|   ├── game.py             # Game loop logic
|   ├── custom_io.py        # CSV loading and PGN generation and saving
|   └── custom_types.py     # Typed dicts and lightweight domain objects
└── tests/                  # Unit tests

```

---

## Installation and setup

Lucid River is currently intended to be run directly from its source tree.

### Requirements

- Python 3.10+
- `python-chess`
- One or more UCI-compatible chess engines (e.g. Stockfish, Lc0)

### Installing Lucid River

It is recommended to use a virtual environment:

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install python-chess
```

(Additional dependencies may be added over time.)

Clone the repository:

```bash
git clone https://github.com/yourname/lucidriver.git
cd lucidriver
```

Because the project is run as a module (`python -m lucidriver`), no separate installation step should be required.

To make `lucidriver` available from any directory:

```bash
cd lucidriver
pip install -e .
```

### UCI engines

Lucid River does not ship with chess engines. UCI engines must be downloaded separately and made accessible to Lucid River by adding one or more UCI engines to the registry before running games. The registry is stored in a project-local `config.json` file at the repository root, created the first time an entry is added.

For example:

```bash
python -m lucidriver engines add sf /path/to/stockfish
```

The `add` command takes the following inputs:
- a **name** (in this case, `"sf"`)
- a **path** leading to the engine binary (in this case, `"/path/to/stockfish"`)
- optionally, a list of options with which the engine will always be run when referenced with the given name

Any engine option beginning with `-` must be prefixed with `!` so it is not interpreted as a Lucid River flag. For example:

```bash
python -m lucidriver engines add lc0 /path/to/lc0 !--weights=/path/to/network.pb.gz
```

After running the above commands, the contents of `config.json` become:

```json
{
   "sf": [
      "/path/to/stockfish"
   ],
   "lc0": [
      "/path/to/lc0",
      "--weights=/path/to/network.pb.gz"
   ]
}
```

The current contents of the registry may be printed to the console via the `list` command:

```bash
python -m lucidriver engines list
```

Engines can be removed from the registry via the `remove` command, which looks up the engine via its `name`:

```bash
python -m lucidriver engines remove <name>
```

---

## Running Lucid River

### Run a single game from a FEN

```bash
python -m lucidriver run --white sf --white_depth 22 --black lc0 --black_nodes 50000 --fen "r1bqkb1r/pppp1ppp/2n2n2/4N3/4P3/8/PPPP1PPP/RNBQKB1R w KQkq - 1 4"
```

### Run multiple games from CSV

```bash
python -m lucidriver run --csv path/to/jobs.csv
```

Each row in the CSV file must include at least:

* `fen`
* `white`
* `black`

Optional columns: `white_depth`, `white_nodes`, `black_depth`, `black_nodes`.

If `white_depth` and `white_nodes` are both missing in a row, the default is `white_depth=1` (and same for black). Providing _both_ `white_depth` and `white_nodes` raises a `ValueError` (and same for black).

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
  - a shutdown is requested, or
  - an invalid move is returned

The function returns the final `Board`, which is then used to generate PGN output in standard algebraic notation.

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
* Signal handling behavior is tested via controlled shutdown events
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