from enum import Enum, auto
from dataclasses import dataclass


class TokenType(Enum):
    # Keywords: defined individually so the parser can easily distinguish syntax structures.
    META = auto()
    TITLE = auto()
    BPM = auto()
    TIME = auto()
    PATTERN = auto()
    TRACK = auto()
    INSTRUMENT = auto()
    REPEAT = auto()
    FINE = auto()
    DC = auto()

    # Literals and musical elements
    INTEGER = auto()
    STRING = auto()
    IDENTIFIER = auto()
    PITCH = auto()
    DRUM = auto()
    REST = auto()
    DYNAMIC = auto()

    # General delimiters
    LBRACE = auto()
    RBRACE = auto()
    LPAREN = auto()
    RPAREN = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    COLON = auto()
    SEMICOLON = auto()
    SLASH = auto()
    EQUAL = auto()
    COMMA = auto()

    # Musical symbols
    BAR = auto()
    AT = auto()
    DOT = auto()
    EXCLAMATION = auto()
    CRESC_OPEN = auto()
    CRESC_CLOSE = auto()
    DECRESC_OPEN = auto()
    DECRESC_CLOSE = auto()

    # Virtual end-of-input marker
    EOF = auto()


@dataclass(frozen=True)
class Token:
    # frozen=True prevents accidental mutation in later compilation phases.
    type: TokenType
    lexeme: str  # Raw source text as written (including quotes for string literals)
    line: int    # 1-based starting line number
    column: int  # 1-based starting column number