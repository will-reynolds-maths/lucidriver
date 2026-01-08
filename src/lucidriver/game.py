from chess import Board, Move, WHITE

# ----------------------------
# Game logic
# ----------------------------

def play_game(round_num,
              white,
              black,
              white_go,
              black_go,
              white_name,
              black_name,
              shutdown_event,
              start_fen=None):
    board = Board(start_fen) if start_fen else Board()

    while not shutdown_event.is_set():
        if board.is_game_over(claim_draw=True):
            reason = board.outcome(claim_draw=True)

            if reason:
                print(f"\rGame {round_num}: {reason.result()} after {board.fullmove_number} moves.        ")
            else:
                print(f"\nGame {round_num} terminated.")
            
            break

        if board.turn == WHITE:
            engine = white
            go_cmd = white_go
            name = white_name
        else:
            engine = black
            go_cmd = black_go
            name = black_name

        engine.set_position(board)
        print(f"\rGame {round_num}: move {board.fullmove_number}. "
              f"{name} thinking... ", end="")
        uci = engine.go(go_cmd)

        if shutdown_event.is_set():
            print(f"\nGame {round_num} terminated.")
            break

        if uci is None:
            print(f"\nGame {round_num}: move {board.fullmove_number}. "
                  f"{name} did not return a move.")
            break

        try:
            move = Move.from_uci(uci)
        except ValueError:
            print(f"\nGame {round_num}: move {board.fullmove_number}. "
                  f"{name} returned invalid UCI move: {uci!r}")
            break

        if move not in board.legal_moves:
            print(f"\nGame {round_num}: move {board.fullmove_number}. "
                  f"{name} returned illegal move: {board.san(move)!r}")
            break

        board.push(move)

    return board