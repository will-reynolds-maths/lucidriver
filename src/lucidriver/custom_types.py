from typing import TypedDict, Optional, Literal


EngineName = Literal["sf", "lc0"]


class Job(TypedDict):
    fen: Optional[str]

    white: EngineName
    black: EngineName

    white_depth: Optional[int]
    white_nodes: Optional[int]

    black_depth: Optional[int]
    black_nodes: Optional[int]
