from __future__ import annotations


class CompilerError(Exception):
    """Base exception for all compilation phases."""

    def __init__(
        self,
        message: str,
        line: int | None = None,
        column: int | None = None,
        code: str = "ERR000",
    ):
        self.message = message
        self.line = line
        self.column = column
        self.code = code
        if line is not None and column is not None:
            location = f" at {line}:{column}"
        elif line is not None:
            location = f" at line {line}"
        else:
            location = ""
        super().__init__(f"{message}{location}")

    def format_cli(self, filename: str) -> str:
        line = self.line if self.line is not None else 1
        col = self.column if self.column is not None else 1
        return f"{filename}:{line}:{col}: error [{self.code}]: {self.message}"


class LexicalError(CompilerError):
    """Lexical analysis phase error."""


class ParseError(CompilerError):
    """Syntax analysis phase error."""


class SemanticError(CompilerError):
    """Semantic analysis phase error."""