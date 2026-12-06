from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
EXAMPLES_DIR = ROOT_DIR / "examples"

from lexer import Lexer
from parser import Parser
from semantic import SemanticAnalyzer
from errors import SemanticError


def analyze_source(source: str) -> None:
    tokens = Lexer(source).tokenize()
    ast = Parser(tokens).parse()
    SemanticAnalyzer().analyze(ast)


def assert_semantic_error(source: str, expected_substring: str) -> None:
    try:
        analyze_source(source)
    except SemanticError as err:
        assert expected_substring in str(err), f"Expected {expected_substring!r} in {err!r}"
        assert err.line is not None and err.column is not None
    else:
        raise AssertionError(f"Expected SemanticError ({expected_substring!r}) for:\n{source}")


def test_examples_pass():
    for filename in ("airplane.dsl", "star.dsl", "baby_shark.dsl"):
        src = (EXAMPLES_DIR / filename).read_text(encoding="utf-8-sig")
        analyze_source(src)


def test_pattern_call_modifiers_valid():
    # 일반 패턴에 dynamic, hairpin 시작/끝 결합 및 1음표 패턴에 시작·끝 동시 적용
    source = """
    meta { title: "PatternValid"; bpm: 132; time: 3/4; }
    pattern waltz_arp { A3:8 E4:8 A4:8 C5:8 }
    pattern single_note { G4:2. }
    pattern mid_dyn_pat { C4:4 f D4:4 }
    track Piano (instrument = piano) {
        | mp @waltz_arp [B4, E5]:4 |
        | < @waltz_arp [B4, E5]:4 > |
        | << @waltz_arp >> R:4 |
        | f < @single_note > |
        | p @mid_dyn_pat C4:4 |
    }
    """
    analyze_source(source)


def test_pattern_call_modifier_conflicts_and_hairpin_errors():
    # 호출부 dynamic과 패턴 첫 음표 dynamic 충돌
    assert_semantic_error(
        """
        meta { title: "ConflictDyn"; bpm: 120; time: 4/4; }
        pattern p_dyn { p C4:2 D4:2 }
        track P (instrument = piano) { | f @p_dyn | }
        """,
        "Conflicting dynamic marking",
    )
    # 호출부 hairpin_start와 패턴 첫 음표 hairpin_start 충돌
    assert_semantic_error(
        """
        meta { title: "ConflictStart"; bpm: 120; time: 4/4; }
        pattern p_start { < C4:2 D4:2 > }
        track P (instrument = piano) { | < @p_start | }
        """,
        "Conflicting hairpin start marking",
    )
    # 호출부 hairpin_end와 패턴 마지막 음표 hairpin_end 충돌
    assert_semantic_error(
        """
        meta { title: "ConflictEnd"; bpm: 120; time: 4/4; }
        pattern p_end { < C4:2 D4:2 > }
        track P (instrument = piano) { | @p_end > | }
        """,
        "Conflicting hairpin end marking",
    )
    # @pattern에 적용된 헤어핀 짝 불일치 (< 로 열고 >> 로 닫음)
    assert_semantic_error(
        """
        meta { title: "BadHairpinPair"; bpm: 120; time: 4/4; }
        pattern p_plain { C4:2 D4:2 }
        track P (instrument = piano) { | < @p_plain >> | }
        """,
        "Mismatched hairpin end",
    )
    # @pattern에서 시작한 헤어핀 미종료
    assert_semantic_error(
        """
        meta { title: "UnclosedPatHairpin"; bpm: 120; time: 4/4; }
        pattern p_plain { C4:2 D4:2 }
        track P (instrument = piano) { | < @p_plain | }
        """,
        "Unclosed hairpin",
    )


def test_meta_errors():
    # meta 누락
    assert_semantic_error(
        'track P (instrument = piano) { | C4:1 | }',
        "Missing required 'meta'",
    )
    # 필수 속성(time) 누락
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; } track P (instrument = piano) { | C4:1 | }',
        "Missing required 'time'",
    )
    # 중복 속성
    assert_semantic_error(
        'meta { title: "A"; title: "B"; bpm: 120; time: 4/4; } track P (instrument = piano) { | C4:1 | }',
        "Duplicate 'title'",
    )
    # bpm <= 0
    assert_semantic_error(
        'meta { title: "A"; bpm: 0; time: 4/4; } track P (instrument = piano) { | C4:1 | }',
        "'bpm' must be greater than 0",
    )
    # 2의 거듭제곱이 아닌 박자 분모
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/3; } track P (instrument = piano) { | C4:1 | }',
        "power of 2",
    )


def test_symbol_and_instrument_errors():
    # 미선언 패턴
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | @unknown | }',
        "Undefined pattern",
    )
    # 순환 참조 패턴
    assert_semantic_error(
        """
        meta { title: "A"; bpm: 120; time: 4/4; }
        pattern a { @b }
        pattern b { @a }
        track P (instrument = piano) { | @a | }
        """,
        "Cyclic pattern reference",
    )
    # 지원하지 않는 악기
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track G (instrument = guitar) { | C4:1 | }',
        "Unsupported instrument",
    )
    # 피아노 트랙에 드럼 토큰 사용
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | KICK:1 | }',
        "Drum token",
    )
    # 드럼 트랙에 일반 음높이 사용
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track D (instrument = drum) { | C4:1 | }',
        "Pitch token",
    )
    # MIDI 범위(0~127, C-1~G9) 초과
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | G#9:1 | }',
        "out of supported MIDI range",
    )


def test_measure_and_hairpin_and_dc_errors():
    # 한 마디 박자 합 불일치 (4/4에 3박만 입력)
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | C4:4 D4:2 | }',
        "Measure duration mismatch",
    )
    # 트랙 간 마디 수 불일치
    assert_semantic_error(
        """
        meta { title: "A"; bpm: 120; time: 4/4; }
        track P1 (instrument = piano) { | C4:1 | | D4:1 | }
        track P2 (instrument = piano) { | E4:1 | }
        """,
        "measures, expected",
    )
    # 헤어핀 중첩
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | < C4:4 < D4:4 > E4:2 > | }',
        "Nested hairpin",
    )
    # 헤어핀 짝 불일치 (< 로 열고 >> 로 닫음)
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | < C4:4 D4:4 >> E4:2 | }',
        "Mismatched hairpin end",
    )
    # fine 없는 dc
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | C4:1 | dc }',
        "without a 'fine'",
    )


if __name__ == "__main__":
    for test in (
        test_examples_pass,
        test_pattern_call_modifiers_valid,
        test_pattern_call_modifier_conflicts_and_hairpin_errors,
        test_meta_errors,
        test_symbol_and_instrument_errors,
        test_measure_and_hairpin_and_dc_errors,
    ):
        test()
        print(f"{test.__name__}: PASS")