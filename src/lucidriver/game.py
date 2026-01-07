# ----------------------------
# Game logic
# ----------------------------

def play_game(white,
              black,
              white_go,
              black_go,
              white_name,
              black_name,
              shutdown_event,
              start_fen=None):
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