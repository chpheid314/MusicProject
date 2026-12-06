from pathlib import Path
import sys

# Add project root to sys.path before importing lexer, parser, etc.
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
EXAMPLES_DIR = ROOT_DIR / "examples"

from lexer import Lexer
from parser import Parser
from errors import ParseError
from ast_nodes import NoteEventNode, PatternCallNode, RepeatBlockNode, MeasureNode, DcNode


def parse_source(source: str):
    tokens = Lexer(source).tokenize()
    return Parser(tokens).parse()


def test_airplane_example():
    # Load sample file relative to EXAMPLES_DIR
    source = (EXAMPLES_DIR / "airplane.dsl").read_text(encoding="utf-8-sig")
    prog = parse_source(source)
    assert len(prog.metas) == 1
    assert len(prog.patterns) == 1
    assert prog.patterns[0].name == "drum_groove"
    assert len(prog.tracks) == 2
    assert prog.tracks[0].name == "RightHand"
    assert len(prog.tracks[0].elements) == 8


def test_star_example():
    # Load sample file relative to EXAMPLES_DIR
    source = (EXAMPLES_DIR / "star.dsl").read_text(encoding="utf-8-sig")
    prog = parse_source(source)
    right_hand = prog.tracks[0]
    assert isinstance(right_hand.elements[3], MeasureNode)
    assert right_hand.elements[3].fine is True
    assert isinstance(right_hand.elements[4], RepeatBlockNode)
    assert len(right_hand.elements[4].measures) == 2
    assert isinstance(right_hand.elements[5], DcNode)


def test_decrescendo_and_chords_and_mixed_pattern():
    source = """
    meta { title: "Test"; bpm: 100; time: 4/4; }
    pattern half_pat { C4:4 D4:4 }
    track Piano (instrument = piano) {
        | << [C4, E4, G4]:4. F4:8 >> @half_pat |
    }
    """
    prog = parse_source(source)
    measure = prog.tracks[0].elements[0]
    assert isinstance(measure, MeasureNode)
    assert len(measure.items) == 3

    chord_note, second_note, pat_call = measure.items
    assert isinstance(chord_note, NoteEventNode)
    assert chord_note.is_chord is True
    assert chord_note.pitches == ["C4", "E4", "G4"]
    assert chord_note.dots == 1
    assert chord_note.hairpin_start == "decresc_start"

    assert isinstance(second_note, NoteEventNode)
    assert second_note.hairpin_end == "decresc_end"

    assert isinstance(pat_call, PatternCallNode)
    assert pat_call.pattern_name == "half_pat"


def test_pattern_call_with_modifiers():
    source = """
    meta { title: "PatternMod"; bpm: 132; time: 3/4; }
    pattern waltz_arp { A3:8 E4:8 A4:8 C5:8 }
    pattern whole_pat { G4:2. }
    track Piano (instrument = piano) {
        | mp @waltz_arp [B4, E5]:4 |
        | < @waltz_arp [B4, E5]:4 > |
        | << @waltz_arp >> R:4 |
        | f < @whole_pat > |
    }
    """
    prog = parse_source(source)
    m1, m2, m3, m4 = prog.tracks[0].elements

    call1 = m1.items[0]
    assert isinstance(call1, PatternCallNode)
    assert call1.pattern_name == "waltz_arp"
    assert call1.dynamic == "mp"
    assert call1.hairpin_start is None
    assert call1.hairpin_end is None

    call2, end_chord2 = m2.items
    assert isinstance(call2, PatternCallNode)
    assert call2.hairpin_start == "cresc_start"
    assert call2.hairpin_end is None
    assert isinstance(end_chord2, NoteEventNode)
    assert end_chord2.hairpin_end == "cresc_end"

    call3, _ = m3.items
    assert isinstance(call3, PatternCallNode)
    assert call3.hairpin_start == "decresc_start"
    assert call3.hairpin_end == "decresc_end"

    call4 = m4.items[0]
    assert isinstance(call4, PatternCallNode)
    assert call4.pattern_name == "whole_pat"
    assert call4.dynamic == "f"
    assert call4.hairpin_start == "cresc_start"
    assert call4.hairpin_end == "cresc_end"


def test_pattern_call_invalid_modifiers_raise_parse_error():
    invalid_cases = [
        (
            """
            meta { title: "Bad"; bpm: 120; time: 4/4; }
            pattern p1 { C4:1 }
            track Piano (instrument = piano) { | @p1! | }
            """,
            "Staccato '!'",
        ),
        (
            """
            meta { title: "Bad"; bpm: 120; time: 4/4; }
            pattern p1 { C4:1 }
            track Piano (instrument = piano) { | mp f @p1 | }
            """,
            "Duplicate dynamic",
        ),
        (
            """
            meta { title: "Bad"; bpm: 120; time: 4/4; }
            pattern p1 { C4:1 }
            track Piano (instrument = piano) { | < << @p1 >> | }
            """,
            "Duplicate hairpin start",
        ),
        (
            """
            meta { title: "Bad"; bpm: 120; time: 4/4; }
            pattern p1 { C4:1 }
            track Piano (instrument = piano) { | < @p1 > >> | }
            """,
            "Duplicate hairpin end",
        ),
    ]

    for source, expected_msg in invalid_cases:
        try:
            parse_source(source)
        except ParseError as err:
            assert expected_msg in str(err), f"Expected {expected_msg!r} in {err!r}"
        else:
            raise AssertionError(f"Expected ParseError ({expected_msg!r}) for:\n{source}")


def test_nested_repeat_raises_parse_error():
    source = """
    meta { title: "Bad"; bpm: 120; time: 4/4; }
    track Piano (instrument = piano) {
        repeat {
            repeat {
                | C4:1 |
            }
        }
    }
    """
    try:
        parse_source(source)
    except ParseError as err:
        assert "Nested 'repeat'" in str(err)
    else:
        raise AssertionError("Expected ParseError for nested repeat")


if __name__ == "__main__":
    for test in (
        test_airplane_example,
        test_star_example,
        test_decrescendo_and_chords_and_mixed_pattern,
        test_pattern_call_with_modifiers,
        test_pattern_call_invalid_modifiers_raise_parse_error,
        test_nested_repeat_raises_parse_error,
    ):
        test()
        print(f"{test.__name__}: PASS")