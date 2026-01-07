from chess import Board, Move, WHITE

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
    uci_strings = []
    board = Board(start_fen) if start_fen else Board()

    while not shutdown_event.is_set():
        if board.is_game_over(claim_draw=True):
            reason = board.outcome(claim_draw=True)
            if reason:
                print(f"\nGame terminated. Result: {reason.result()}")
            else:
                print(f"\nGame terminated.")
            
            break

        if board.turn == WHITE:
            engine = white
            go_cmd = white_go
            name = white_name
        else:
            engine = black
            go_cmd = black_go
            name = black_name
        move_number = len(uci_strings) // 2 + 1

        engine.set_position(uci_strings, start_fen)
        print(f"\rMove {move_number}, {name} thinking...", end="", flush=True)
        uci_string = engine.go(go_cmd)

        if shutdown_event.is_set():
            print("\nGame terminated.")
            break

        if uci_string is None:
            print("\nEngine did not return a move.")
            break

        try:
            move = Move.from_uci(uci_string)
        except ValueError:
            print(f"\nInvalid UCI move received: {uci_string!r}")
            break

        if move not in board.legal_moves:
            print(f"\nIllegal move received: {uci_string!r}")
            break

        print(f"\rMove {move_number}, {name} played: {board.san(move)}          ")
        board.push(move)
        uci_strings.append(uci_string)

    return uci_strings