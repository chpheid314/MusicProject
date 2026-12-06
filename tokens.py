from enum import Enum, auto
from dataclasses import dataclass


class TokenType(Enum):
    # 예약어: Parser가 문법 구조를 쉽게 구분하도록 각각 정의한다.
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

    # 값 및 음악 요소
    INTEGER = auto()
    STRING = auto()
    IDENTIFIER = auto()
    PITCH = auto()
    DRUM = auto()
    REST = auto()
    DYNAMIC = auto()

    # 일반 구분 기호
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

    # 음악 관련 기호
    BAR = auto()
    AT = auto()
    DOT = auto()
    EXCLAMATION = auto()
    CRESC_OPEN = auto()
    CRESC_CLOSE = auto()
    DECRESC_OPEN = auto()
    DECRESC_CLOSE = auto()

    # 실제 소스에 없는 입력 종료 표시
    EOF = auto()


@dataclass(frozen=True)
class Token:
    # frozen=True: 생성한 토큰을 이후 단계에서 실수로 수정하지 못하게 한다.
    type: TokenType
    lexeme: str  # 원본 표기 그대로 저장 (문자열의 따옴표도 포함)
    line: int    # 토큰 시작 줄, 1부터 시작
    column: int  # 토큰 시작 열, 1부터 시작
