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


def assert_semantic_error(
    source: str, expected_substring: str, *, expected_code: str | None = None
) -> None:
    try:
        analyze_source(source)
    except SemanticError as err:
        assert expected_substring in str(err), f"Expected {expected_substring!r} in {err!r}"
        if expected_code is not None:
            assert err.code == expected_code, f"Expected {expected_code}, got {err.code}"
        assert err.line is not None and err.column is not None
    else:
        raise AssertionError(f"Expected SemanticError ({expected_substring!r}) for:\n{source}")


def test_examples_pass():
    for filename in ("airplane.dsl", "star.dsl", "baby_shark.dsl"):
        src = (EXAMPLES_DIR / filename).read_text(encoding="utf-8-sig")
        analyze_source(src)


def test_pattern_call_modifiers_valid():
    # Combine dynamic and hairpin start/end with patterns, including simultaneous start/end on a single-note pattern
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
    # Conflict between call-site dynamic and pattern's first note dynamic
    assert_semantic_error(
        """
        meta { title: "ConflictDyn"; bpm: 120; time: 4/4; }
        pattern p_dyn { p C4:2 D4:2 }
        track P (instrument = piano) { | f @p_dyn | }
        """,
        "Conflicting dynamic marking",
    )
    # Conflict between call-site hairpin_start and pattern's first note hairpin_start
    assert_semantic_error(
        """
        meta { title: "ConflictStart"; bpm: 120; time: 4/4; }
        pattern p_start { < C4:2 D4:2 > }
        track P (instrument = piano) { | < @p_start | }
        """,
        "Conflicting hairpin start marking",
    )
    # Conflict between call-site hairpin_end and pattern's last note hairpin_end
    assert_semantic_error(
        """
        meta { title: "ConflictEnd"; bpm: 120; time: 4/4; }
        pattern p_end { < C4:2 D4:2 > }
        track P (instrument = piano) { | @p_end > | }
        """,
        "Conflicting hairpin end marking",
    )
    # Mismatched hairpin pair on @pattern call (opened with '<', closed with '>>')
    assert_semantic_error(
        """
        meta { title: "BadHairpinPair"; bpm: 120; time: 4/4; }
        pattern p_plain { C4:2 D4:2 }
        track P (instrument = piano) { | < @p_plain >> | }
        """,
        "Mismatched hairpin end",
    )
    # Unclosed hairpin opened on @pattern call
    assert_semantic_error(
        """
        meta { title: "UnclosedPatHairpin"; bpm: 120; time: 4/4; }
        pattern p_plain { C4:2 D4:2 }
        track P (instrument = piano) { | < @p_plain | }
        """,
        "Unclosed hairpin",
    )


def test_meta_errors():
    # Missing meta block
    assert_semantic_error(
        'track P (instrument = piano) { | C4:1 | }',
        "Missing required 'meta'",
    )
    # Missing required property ('time')
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; } track P (instrument = piano) { | C4:1 | }',
        "Missing required 'time'",
    )
    # Duplicate property
    assert_semantic_error(
        'meta { title: "A"; title: "B"; bpm: 120; time: 4/4; } track P (instrument = piano) { | C4:1 | }',
        "Duplicate 'title'",
    )
    # Non-positive bpm (bpm <= 0)
    assert_semantic_error(
        'meta { title: "A"; bpm: 0; time: 4/4; } track P (instrument = piano) { | C4:1 | }',
        "'bpm' must be greater than 0",
    )
    # Time signature denominators must be one of 1, 2, 4, 8, 16, 32, 64.
    # Reject both a non-power of two and a power of two above the supported range.
    for denom in (3, 128):
        assert_semantic_error(
            f'meta {{ title: "A"; bpm: 120; time: 4/{denom}; }} '
            'track P (instrument = piano) { | C4:1 | }',
            "Unsupported time signature denominator",
            expected_code="SEM006",
        )


def test_symbol_and_instrument_errors():
    # Undefined pattern reference
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | @unknown | }',
        "Undefined pattern",
    )
    # Cyclic pattern reference
    assert_semantic_error(
        """
        meta { title: "A"; bpm: 120; time: 4/4; }
        pattern a { @b }
        pattern b { @a }
        track P (instrument = piano) { | @a | }
        """,
        "Cyclic pattern reference",
    )
    # Unsupported instrument
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track G (instrument = guitar) { | C4:1 | }',
        "Unsupported instrument",
    )
    # Drum token used in a piano track
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | KICK:1 | }',
        "Drum token",
    )
    # Musical pitch token used in a drum track
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track D (instrument = drum) { | C4:1 | }',
        "Pitch token",
    )
    # Pitch outside supported MIDI range (0..127, C-1..G9)
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | G#9:1 | }',
        "out of supported MIDI range",
    )


def test_measure_and_hairpin_and_dc_errors():
    # Measure duration mismatch (only 3 beats in 4/4 time)
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | C4:4 D4:2 | }',
        "Measure duration mismatch",
    )
    # Measure count mismatch across tracks
    assert_semantic_error(
        """
        meta { title: "A"; bpm: 120; time: 4/4; }
        track P1 (instrument = piano) { | C4:1 | | D4:1 | }
        track P2 (instrument = piano) { | E4:1 | }
        """,
        "measures, expected",
    )
    # Nested hairpin
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | < C4:4 < D4:4 > E4:2 > | }',
        "Nested hairpin",
    )
    # Mismatched hairpin end (opened with '<', closed with '>>')
    assert_semantic_error(
        'meta { title: "A"; bpm: 120; time: 4/4; } track P (instrument = piano) { | < C4:4 D4:4 >> E4:2 | }',
        "Mismatched hairpin end",
    )
    # 'dc' directive without a 'fine' marking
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
