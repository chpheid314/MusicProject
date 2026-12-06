from __future__ import annotations


class CompilerError(Exception):
    """모든 컴파일 단계 예외의 기본 클래스"""

    def __init__(self, message: str, line: int | None = None, column: int | None = None):
        self.message = message
        self.line = line
        self.column = column
        if line is not None and column is not None:
            location = f" at {line}:{column}"
        elif line is not None:
            location = f" at line {line}"
        else:
            location = ""
        super().__init__(f"{message}{location}")


class LexicalError(CompilerError):
    """어휘 분석(Lexer) 단계 오류"""


class ParseError(CompilerError):
    """구문 분석(Parser) 단계 오류"""


class SemanticError(CompilerError):
    """의미 분석(Semantic Analyzer) 단계 오류"""