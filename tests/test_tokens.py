from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from dataclasses import FrozenInstanceError
from tokens import TokenType, Token


def test_token_fields():
    token = Token(TokenType.PITCH, "C4", 5, 9)
    assert (token.type, token.lexeme, token.line, token.column) == (TokenType.PITCH, "C4", 5, 9)


def test_token_equality():
    # dataclass automatically generates __eq__ comparing all field values.
    assert Token(TokenType.INTEGER, "120", 1, 6) == Token(TokenType.INTEGER, "120", 1, 6)
    assert Token(TokenType.INTEGER, "120", 1, 6) != Token(TokenType.INTEGER, "120", 2, 6)


def test_token_frozen():
    token = Token(TokenType.PITCH, "C4", 1, 1)
    try:
        token.lexeme = "D4"
    except FrozenInstanceError:
        return
    raise AssertionError("Token must be immutable")


def test_enum_unique():
    # __members__ includes aliases, allowing detection of accidentally duplicated Enum values.
    values = [member.value for member in TokenType.__members__.values()]
    assert len(values) == len(set(values)) == 37


if __name__ == "__main__":
    for test in (test_token_fields, test_token_equality, test_token_frozen, test_enum_unique):
        test()
        print(f"{test.__name__}: PASS")