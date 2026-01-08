from threading import Event
from chess import Board, Move, WHITE
from lucidriver.custom_types import Player

# ----------------------------
# Game logic
# ----------------------------

def play_game(round_num: int,
              white: Player,
              black: Player,
              shutdown_event: Event,
              start_fen: str | None =None
              ) -> Board:
    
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
            player = white
        else:
            player = black

        player.set_position(board)
        print(f"\rGame {round_num}: move {board.fullmove_number}. "
              f"{player.name} thinking... ", end="")
        uci = player.go()

        if shutdown_event.is_set():
            print(f"\nGame {round_num} terminated.")
            break

        try:
            move = Move.from_uci(uci)
        except ValueError:
            print(f"\nGame {round_num}: move {board.fullmove_number}. "
                  f"{player.name} returned invalid UCI move: {uci!r}")
            break

        if move not in board.legal_moves:
            print(f"\nGame {round_num}: move {board.fullmove_number}. "
                  f"{player.name} returned illegal move: {board.san(move)!r}")
            break

        board.push(move)

    return board