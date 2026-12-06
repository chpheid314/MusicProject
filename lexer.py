from collections.abc import Callable
import re
from tokens import TokenType, Token
from errors import LexicalError


# 예약어는 대소문자를 구분한다. 예: track은 예약어, Track은 식별자.
KEYWORDS = {
    "meta": TokenType.META,
    "title": TokenType.TITLE,
    "bpm": TokenType.BPM,
    "time": TokenType.TIME,
    "pattern": TokenType.PATTERN,
    "track": TokenType.TRACK,
    "instrument": TokenType.INSTRUMENT,
    "repeat": TokenType.REPEAT,
    "fine": TokenType.FINE,
    "dc": TokenType.DC,
}

DRUMS = {"KICK", "SNARE", "HIHAT", "CRASH"}
DYNAMICS = {"pp", "p", "mp", "mf", "f", "ff"}

# 예약어·드럼·셈여림·쉼표를 하나의 매핑으로 통합해 식별자 분류를 단순화한다.
WORD_TOKENS = {
    **KEYWORDS,
    **{drum: TokenType.DRUM for drum in DRUMS},
    **{dyn: TokenType.DYNAMIC for dyn in DYNAMICS},
    "R": TokenType.REST,
}

# 2글자 헤어핀 기호는 단일 기호('<', '>')보다 먼저 검사한다.
MULTI_SYMBOLS = {
    "<<": TokenType.DECRESC_OPEN,
    ">>": TokenType.DECRESC_CLOSE,
}

SYMBOLS = {
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "[": TokenType.LBRACKET,
    "]": TokenType.RBRACKET,
    ":": TokenType.COLON,
    ";": TokenType.SEMICOLON,
    "/": TokenType.SLASH,
    "=": TokenType.EQUAL,
    ",": TokenType.COMMA,
    "|": TokenType.BAR,
    "@": TokenType.AT,
    ".": TokenType.DOT,
    "!": TokenType.EXCLAMATION,
    "<": TokenType.CRESC_OPEN,
    ">": TokenType.CRESC_CLOSE,
}

# 문법상 뒤따르는 단어가 반드시 IDENTIFIER여야 하는 직전 토큰들 (예: pattern A1, track B2, @A1)
IDENTIFIER_CONTEXT_TOKENS = {
    TokenType.PATTERN,
    TokenType.TRACK,
    TokenType.AT,
}

# [A-G]: 음이름, [#b]?: 올림/내림표 0~1개, -?: 음수 옥타브 허용, [0-9]+: 옥타브 숫자
PITCH_PATTERN = re.compile(r"[A-G][#b]?-?[0-9]+(?![A-Za-z0-9_])")


class Lexer:
    def __init__(self, source: str):
        # Windows(CRLF), 오래된 CR 줄바꿈도 LF로 통일하여 위치를 일관되게 계산한다.
        self.source = source.replace("\r\n", "\n").replace("\r", "\n")
        self.position = 0  # 전체 문자열 인덱스: 0부터 시작
        self.line = 1
        self.column = 1
        self.tokens: list[Token] = []

    def is_at_end(self) -> bool:
        return self.position >= len(self.source)

    def peek(self, offset: int = 0) -> str:
        index = self.position + offset
        if not 0 <= index < len(self.source):
            return ""
        return self.source[index]

    def advance(self) -> str:
        if self.is_at_end():
            return ""
        char = self.source[self.position]
        self.position += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def add_token(self, token_type: TokenType, lexeme: str,
                  line: int, column: int) -> None:
        self.tokens.append(Token(token_type, lexeme, line, column))

    def _read_while(self, predicate: Callable[[str], bool]) -> tuple[str, int, int]:
        # 조건을 만족하는 동안 문자를 소비하고 (추출 문자열, 시작 줄, 시작 열)을 반환한다.
        start_line, start_column, start_pos = self.line, self.column, self.position
        while not self.is_at_end() and predicate(self.peek()):
            self.advance()
        return self.source[start_pos:self.position], start_line, start_column

    def scan_number(self) -> None:
        lexeme, line, col = self._read_while(lambda c: c.isascii() and c.isdigit())
        self.add_token(TokenType.INTEGER, lexeme, line, col)

    def scan_identifier(self) -> None:
        lexeme, line, col = self._read_while(
            lambda c: c.isascii() and (c.isalnum() or c == "_")
        )
        self.add_token(WORD_TOKENS.get(lexeme, TokenType.IDENTIFIER), lexeme, line, col)

    def scan_pitch(self) -> bool:
        # pattern/track 선언이나 @패턴 호출 직후에는 A1, B2 등을 음높이가 아닌 식별자로 처리한다.
        if self.tokens and self.tokens[-1].type in IDENTIFIER_CONTEXT_TOKENS:
            return False

        match = PITCH_PATTERN.match(self.source, self.position)
        if match is None:
            return False

        start_line, start_column = self.line, self.column
        lexeme = match.group()
        for _ in lexeme:
            self.advance()
        self.add_token(TokenType.PITCH, lexeme, start_line, start_column)
        return True

    def scan_string(self) -> None:
        start_line, start_column, start_pos = self.line, self.column, self.position
        self.advance()  # 여는 큰따옴표 소비

        while not self.is_at_end() and self.peek() != "\n":
            char = self.peek()
            if char == '"':
                self.advance()  # 닫는 큰따옴표 소비
                lexeme = self.source[start_pos:self.position]
                self.add_token(TokenType.STRING, lexeme, start_line, start_column)
                return
            if char == "\\":
                next_char = self.peek(1)
                if next_char in ("", "\n"):
                    break  # 이스케이프 도중 줄이 끝나거나 EOF에 도달하면 미종료 문자열로 처리
                if next_char not in ('"', "\\"):
                    raise LexicalError("Invalid escape sequence", self.line, self.column)
                self.advance()
            self.advance()

        raise LexicalError("Unterminated string", start_line, start_column)

    def skip_comment(self) -> None:
        self._read_while(lambda c: c != "\n")

    def tokenize(self) -> list[Token]:
        if self.tokens and self.tokens[-1].type == TokenType.EOF:
            return self.tokens

        while not self.is_at_end():
            char = self.peek()

            if char.isspace():
                self.advance()
            elif char == "/" and self.peek(1) == "/":
                self.skip_comment()
            elif char == '"':
                self.scan_string()
            elif char.isascii() and char.isdigit():
                self.scan_number()
            elif char.isascii() and (char.isalpha() or char == "_"):
                if not self.scan_pitch():
                    self.scan_identifier()
            elif self.source[self.position:self.position + 2] in MULTI_SYMBOLS:
                line, col = self.line, self.column
                lexeme = self.advance() + self.advance()
                self.add_token(MULTI_SYMBOLS[lexeme], lexeme, line, col)
            elif char in SYMBOLS:
                line, col = self.line, self.column
                self.add_token(SYMBOLS[char], self.advance(), line, col)
            else:
                raise LexicalError(f"Unexpected character {char!r}", self.line, self.column)

        self.add_token(TokenType.EOF, "", self.line, self.column)
        return self.tokens