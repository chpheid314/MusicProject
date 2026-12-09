from collections.abc import Callable
import re
from tokens import TokenType, Token
from errors import LexicalError


# Keywords are case-sensitive (e.g., 'track' is a keyword, 'Track' is an identifier).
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

WORD_TOKENS = {
    **KEYWORDS,
    **{drum: TokenType.DRUM for drum in DRUMS},
    **{dyn: TokenType.DYNAMIC for dyn in DYNAMICS},
    "R": TokenType.REST,
}

# Two-character hairpin symbols must be matched before '<' and '>'.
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

# Tokens after which a pitch-like name (e.g., A1, B2) must be scanned as an IDENTIFIER.
IDENTIFIER_CONTEXT_TOKENS = {
    TokenType.PATTERN,
    TokenType.TRACK,
    TokenType.AT,
}

# [A-G]: note letter, [#b]?: optional accidental, -?: optional negative octave, [0-9]+: octave
PITCH_PATTERN = re.compile(r"[A-G][#b]?-?[0-9]+(?![A-Za-z0-9_])")

MAX_INTEGER_DIGITS = 9

class Lexer:
    def __init__(self, source: str):
        # Normalize CRLF and CR newlines to LF for consistent line/column tracking.
        self.source = source.replace("\r\n", "\n").replace("\r", "\n")
        self.position = 0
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

    def add_token(self, token_type: TokenType, lexeme: str, line: int, column: int) -> None:
        self.tokens.append(Token(token_type, lexeme, line, column))

    def _read_while(self, predicate: Callable[[str], bool]) -> tuple[str, int, int]:
        start_line, start_column, start_pos = self.line, self.column, self.position
        while not self.is_at_end() and predicate(self.peek()):
            self.advance()
        return self.source[start_pos:self.position], start_line, start_column

    def scan_number(self) -> None:
        lexeme, line, col = self._read_while(lambda c: c.isascii() and c.isdigit())
        if len(lexeme) > MAX_INTEGER_DIGITS:
            raise LexicalError(
                f"Integer literal exceeds maximum length of {MAX_INTEGER_DIGITS} digits",
                line,
                col,
                code="LEX006",
            )
        self.add_token(TokenType.INTEGER, lexeme, line, col)

    def scan_identifier(self) -> None:
        lexeme, line, col = self._read_while(
            lambda c: c.isascii() and (c.isalnum() or c == "_")
        )
        self.add_token(WORD_TOKENS.get(lexeme, TokenType.IDENTIFIER), lexeme, line, col)

    def scan_pitch(self) -> bool:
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
        self.advance()  # Consume opening quote

        while not self.is_at_end() and self.peek() != "\n":
            char = self.peek()
            if char == '"':
                self.advance()  # Consume closing quote
                lexeme = self.source[start_pos:self.position]
                self.add_token(TokenType.STRING, lexeme, start_line, start_column)
                return
            if char == "\\":
                next_char = self.peek(1)
                if next_char in ("", "\n"):
                    break
                if next_char not in ('"', "\\"):
                    raise LexicalError(
                        f"Invalid escape sequence '\\{next_char}'",
                        self.line,
                        self.column,
                        code="LEX003",
                    )
                self.advance()
            self.advance()

        raise LexicalError("Unterminated string literal", start_line, start_column, code="LEX004")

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
                raise LexicalError(
                    f"Unexpected character {char!r}",
                    self.line,
                    self.column,
                    code="LEX005",
                )

        self.add_token(TokenType.EOF, "", self.line, self.column)
        return self.tokens