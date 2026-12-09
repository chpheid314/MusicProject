from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from lexer import Lexer, KEYWORDS, SYMBOLS, MULTI_SYMBOLS
from tokens import TokenType as T, Token
from errors import LexicalError


# Compare only token type and lexeme in tests that do not check source positions.
def pairs(source):
    return [(token.type, token.lexeme) for token in Lexer(source).tokenize()]


def test_peek():
    lexer = Lexer("C4:8")
    assert lexer.peek() == "C"
    assert lexer.peek(1) == "4"
    assert lexer.peek(4) == ""
    assert lexer.peek(-1) == ""
    assert lexer.position == 0


def test_advance():
    lexer = Lexer("C4")
    assert lexer.advance() == "C"
    assert (lexer.position, lexer.column) == (1, 2)
    assert lexer.advance() == "4"
    assert lexer.is_at_end()
    assert lexer.advance() == ""


def test_newline():
    lexer = Lexer("A\nB")
    lexer.advance()
    lexer.advance()
    assert (lexer.position, lexer.line, lexer.column) == (2, 2, 1)


def test_add_token():
    lexer = Lexer("120")
    lexer.add_token(T.INTEGER, "120", 1, 1)
    assert lexer.tokens == [Token(T.INTEGER, "120", 1, 1)]


def test_number():
    lexer = Lexer("120;")
    lexer.scan_number()
    assert lexer.tokens == [Token(T.INTEGER, "120", 1, 1)]
    assert lexer.peek() == ";"


def test_keywords():
    assert pairs(" ".join(KEYWORDS)) == [(kind, word) for word, kind in KEYWORDS.items()] + [(T.EOF, "")]


def test_identifiers():
    words = ["trackName", "drum_basic", "RightHand", "piano", "drum", "Track", "C4Theme", "mfTheme", "KICK2", "R2"]
    assert pairs(" ".join(words)) == [(T.IDENTIFIER, word) for word in words] + [(T.EOF, "")]
    # Pitch-like names (A1, B2) immediately following declaration/call tokens are tokenized as IDENTIFIER.
    assert pairs("pattern A1 track B2 @A1") == [
        (T.PATTERN, "pattern"), (T.IDENTIFIER, "A1"),
        (T.TRACK, "track"), (T.IDENTIFIER, "B2"),
        (T.AT, "@"), (T.IDENTIFIER, "A1"),
        (T.EOF, ""),
    ]


def test_pitches():
    words = ["C4", "C#4", "Bb4", "F#10", "C-1", "G99"]
    assert pairs(" ".join(words)) == [(T.PITCH, word) for word in words] + [(T.EOF, "")]


def test_music_elements():
    assert pairs("KICK SNARE HIHAT CRASH R pp p mp mf f ff") == [
        (T.DRUM, "KICK"), (T.DRUM, "SNARE"), (T.DRUM, "HIHAT"), (T.DRUM, "CRASH"), (T.REST, "R"),
        *[(T.DYNAMIC, word) for word in ("pp", "p", "mp", "mf", "f", "ff")], (T.EOF, "")]


def test_symbols():
    all_symbols = {**SYMBOLS, **MULTI_SYMBOLS}
    assert pairs(" ".join(all_symbols)) == [(kind, symbol) for symbol, kind in all_symbols.items()] + [(T.EOF, "")]
    assert pairs("<< C4:4 >>") == [(T.DECRESC_OPEN, "<<"), (T.PITCH, "C4"), (T.COLON, ":"), (T.INTEGER, "4"), (T.DECRESC_CLOSE, ">>"), (T.EOF, "")]


def test_note():
    assert pairs("| mf E4:4.! |") == [(T.BAR, "|"), (T.DYNAMIC, "mf"), (T.PITCH, "E4"), (T.COLON, ":"), (T.INTEGER, "4"), (T.DOT, "."), (T.EXCLAMATION, "!"), (T.BAR, "|"), (T.EOF, "")]


def test_string():
    for source in ('"Airplane"', '"Little Star"', '""', r'"say \"hi\""', r'"a\\b"', '"a//b"'):
        assert pairs(source) == [(T.STRING, source), (T.EOF, "")]


def test_comments_and_slash():
    assert Lexer("4/4 // comment\nC4//end").tokenize() == [
        Token(T.INTEGER, "4", 1, 1),
        Token(T.SLASH, "/", 1, 2),
        Token(T.INTEGER, "4", 1, 3),
        Token(T.PITCH, "C4", 2, 1),
        Token(T.EOF, "", 2, 8),
    ]

def test_whitespace_and_positions():
    assert Lexer(" \t\r\n  C#4\rR:4").tokenize() == [Token(T.PITCH, "C#4", 2, 3), Token(T.REST, "R", 3, 1), Token(T.COLON, ":", 3, 2), Token(T.INTEGER, "4", 3, 3), Token(T.EOF, "", 3, 4)]


def test_eof():
    lexer = Lexer("")
    assert lexer.tokenize() == [Token(T.EOF, "", 1, 1)]
    assert lexer.tokenize() == [Token(T.EOF, "", 1, 1)]
    assert pairs("// only comment") == [(T.EOF, "")]


def test_basic_errors():
    for source, message in [
        ("$", "Unexpected character"),
        ('"abc', "Unterminated string"),
        ('"a\nb"', "Unterminated string"),
        ('"abc\\', "Unterminated string"),
        (r'"a\q"', "Invalid escape"),
        ("１２", "Unexpected character"),
    ]:
        try:
            Lexer(source).tokenize()
        except LexicalError as error:
            assert message in str(error), str(error)
            assert error.line is not None and error.column is not None
        else:
            raise AssertionError(f"Expected LexicalError for {source!r}")


def check_example(path):
    # Tokenize full sample DSL files (without parser or semantic validation).
    tokens = Lexer(path.read_text(encoding="utf-8-sig")).tokenize()
    assert tokens[0].type == T.META
    assert tokens[-1].type == T.EOF
    assert sum(t.type == T.EOF for t in tokens) == 1
    assert any(t.type == T.PITCH for t in tokens)
    assert any(t.type == T.DRUM for t in tokens)
    print(f"{path.name}: PASS ({len(tokens)} tokens including EOF)")


def test_sample_examples():
    for filename in ("airplane.dsl", "star.dsl", "baby_shark.dsl"):
        check_example(ROOT_DIR / "examples" / filename)


if __name__ == "__main__":
    for test in (test_peek, test_advance, test_newline, test_add_token, test_number, test_keywords, test_identifiers, test_pitches, test_music_elements, test_symbols, test_note, test_string, test_comments_and_slash, test_whitespace_and_positions, test_eof, test_basic_errors):
        test()
        print(f"{test.__name__}: PASS")
    # Optionally pass DSL file paths as command-line arguments.
    for filename in sys.argv[1:]:
        check_example(Path(filename))
