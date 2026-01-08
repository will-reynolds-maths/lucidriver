from typing import Literal, Optional, Protocol, TypedDict
from chess import Board

EngineName = Literal["sf", "lc0"]


class Job(TypedDict):
    fen: Optional[str]

    white: EngineName
    black: EngineName

    white_depth: Optional[int]
    white_nodes: Optional[int]

    black_depth: Optional[int]
    black_nodes: Optional[int]


class Engine(Protocol):
    def set_position(self, board: Board) -> None: ...
    def go(self, limit: str) -> str: ...
    def quit(self) -> None: ...


class Player:
    def __init__(self, name: str, engine: Engine, limit: str):
        self.name = name
        self.engine = engine
        self.limit = limit
    
    def set_position(self, board: Board) -> None:
        self.engine.set_position(board)
    
    def go(self) -> str:
        return self.engine.go(self.limit)
