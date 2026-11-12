from dataclasses import dataclass
from enum import Enum

from language.errors import Location


class TokenType(Enum):
    NUMBER = "number"
    TEXT = "text"
    KEYWORD = "keyword"
    IDENTIFIER = "identifier"
    SYMBOL = "symbol"
    NEWLINE = "newline"
    END = "end"


@dataclass(frozen=True)
class Token:
    type: TokenType
    value: str
    location: Location

    def __str__(self) -> str:
        return f"{self.type.name:<10} {self.value!r:<12} {self.location}"
