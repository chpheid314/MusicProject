from __future__ import annotations
from dataclasses import dataclass, replace
from errors import SemanticError
from ast_nodes import (
    ProgramNode,
    MetaNode,
    PatternNode,
    TrackNode,
    MeasureNode,
    RepeatBlockNode,
    DcNode,
    NoteEventNode,
    PatternCallNode,
    MeasureItem,
)

VALID_INSTRUMENTS = {"piano", "drum"}
DRUM_NAMES = {"KICK", "SNARE", "HIHAT", "CRASH"}

NOTE_SEMITONES = {
    "C": 0,
    "D": 2,
    "E": 4,
    "F": 5,
    "G": 7,
    "A": 9,
    "B": 11,
}

HAIRPIN_PAIRS = {
    "cresc_start": "cresc_end",
    "decresc_start": "decresc_end",
}


@dataclass
class ExpandedMeasure:
    measure_num: int
    repeat_start: bool
    repeat_end: bool
    fine: bool
    dc: bool
    notes: list[NoteEventNode]
    line: int = 0
    column: int = 0


def is_power_of_two(value: int) -> bool:
    return value > 0 and (value & (value - 1)) == 0


def pitch_to_midi(pitch_str: str) -> int:
    """음높이 문자열(예: 'C4', 'C#4', 'Bb3', 'C-1')을 MIDI 번호(0~127)로 변환한다."""
    if not pitch_str or pitch_str[0] not in NOTE_SEMITONES:
        raise ValueError(f"Invalid pitch string: {pitch_str!r}")
    note_char = pitch_str[0]
    idx = 1
    accidental = 0
    if idx < len(pitch_str) and pitch_str[idx] in ("#", "b"):
        accidental = 1 if pitch_str[idx] == "#" else -1
        idx += 1
    octave_part = pitch_str[idx:]
    if not octave_part:
        raise ValueError(f"Missing octave in pitch string: {pitch_str!r}")
    octave = int(octave_part)
    return (octave + 1) * 12 + NOTE_SEMITONES[note_char] + accidental


def calc_duration_beats(duration_denom: int, dots: int = 0) -> float:
    """4분음표 = 1.0박 기준으로 박자 분모와 부점 개수를 실수 박자로 환산한다."""
    if not is_power_of_two(duration_denom):
        raise ValueError(f"Duration denominator must be a power of 2 (got {duration_denom})")
    if dots < 0:
        raise ValueError(f"Dots count cannot be negative (got {dots})")
    base = 4.0 / duration_denom
    return base * (2.0 - (0.5 ** dots))


def _apply_pattern_call_modifiers(
    call: PatternCallNode,
    notes: list[NoteEventNode],
) -> list[NoteEventNode]:
    """패턴 호출부의 수식어(dynamic, hairpin_start, hairpin_end)를 전개된 첫/마지막 음표에 병합한다."""
    if not notes:
        return notes

    result = list(notes)
    first = result[0]

    if call.dynamic is not None and first.dynamic is not None:
        raise SemanticError(
            f"Conflicting dynamic marking '{call.dynamic}' on '@{call.pattern_name}': "
            f"pattern already defines '{first.dynamic}' on its first note",
            call.line,
            call.column,
        )
    if call.hairpin_start is not None and first.hairpin_start is not None:
        raise SemanticError(
            f"Conflicting hairpin start marking on '@{call.pattern_name}': "
            f"pattern already defines hairpin start on its first note",
            call.line,
            call.column,
        )

    if call.dynamic is not None or call.hairpin_start is not None:
        result[0] = replace(
            first,
            dynamic=call.dynamic if call.dynamic is not None else first.dynamic,
            hairpin_start=call.hairpin_start if call.hairpin_start is not None else first.hairpin_start,
        )

    last = result[-1]
    if call.hairpin_end is not None and last.hairpin_end is not None:
        raise SemanticError(
            f"Conflicting hairpin end marking on '@{call.pattern_name}': "
            f"pattern already defines hairpin end on its last note",
            call.line,
            call.column,
        )

    if call.hairpin_end is not None:
        result[-1] = replace(last, hairpin_end=call.hairpin_end)

    return result


def expand_measure_items(
    items: list[MeasureItem],
    patterns: dict[str, PatternNode],
    visiting: set[str] | None = None,
) -> list[NoteEventNode]:
    """@pattern 호출을 재귀적으로 NoteEventNode 리스트로 전개하며 참조 유효성을 검사한다."""
    active = visiting or set()
    expanded: list[NoteEventNode] = []

    for item in items:
        if isinstance(item, NoteEventNode):
            if not is_power_of_two(item.duration_denom):
                raise SemanticError(
                    f"Note duration denominator must be a power of 2 (got {item.duration_denom})",
                    item.line,
                    item.column,
                )
            if item.dots < 0:
                raise SemanticError(
                    f"Note dots count cannot be negative (got {item.dots})",
                    item.line,
                    item.column,
                )
            expanded.append(item)
        elif isinstance(item, PatternCallNode):
            if item.pattern_name not in patterns:
                raise SemanticError(
                    f"Undefined pattern '@{item.pattern_name}'",
                    item.line,
                    item.column,
                )
            if item.pattern_name in active:
                raise SemanticError(
                    f"Cyclic pattern reference '@{item.pattern_name}'",
                    item.line,
                    item.column,
                )
            target_pat = patterns[item.pattern_name]
            pat_notes = expand_measure_items(
                target_pat.items,
                patterns,
                visiting=active | {item.pattern_name},
            )
            expanded.extend(_apply_pattern_call_modifiers(item, pat_notes))

    return expanded


def flatten_track_measures(
    track: TrackNode,
    patterns: dict[str, PatternNode],
) -> list[ExpandedMeasure]:
    """트랙 요소를 마디 단위로 평탄화하고 repeat/fine/dc의 구조적 배치를 검증한다."""
    measures: list[ExpandedMeasure] = []
    has_dc = False

    for idx, elem in enumerate(track.elements):
        if isinstance(elem, DcNode):
            if len(measures) == 0:
                raise SemanticError(
                    "'dc' must appear after at least one measure",
                    elem.line,
                    elem.column,
                )
            if has_dc:
                raise SemanticError(
                    "Duplicate 'dc' directive in track",
                    elem.line,
                    elem.column,
                )
            if idx != len(track.elements) - 1:
                raise SemanticError(
                    "'dc' must be the final element in a track",
                    elem.line,
                    elem.column,
                )
            measures[-1].dc = True
            has_dc = True
            continue

        is_repeat = isinstance(elem, RepeatBlockNode)
        if is_repeat and len(elem.measures) == 0:
            raise SemanticError(
                "'repeat' block must contain at least one measure",
                elem.line,
                elem.column,
            )

        block = elem.measures if is_repeat else [elem]
        for m_idx, m in enumerate(block):
            if is_repeat and m.fine:
                raise SemanticError(
                    "'fine' cannot be placed inside a 'repeat' block",
                    m.line,
                    m.column,
                )
            measures.append(
                ExpandedMeasure(
                    measure_num=len(measures) + 1,
                    repeat_start=is_repeat and (m_idx == 0),
                    repeat_end=is_repeat and (m_idx == len(block) - 1),
                    fine=m.fine,
                    dc=False,
                    notes=expand_measure_items(m.items, patterns),
                    line=m.line,
                    column=m.column,
                )
            )

    return measures


def unroll_playback_notes(
    measures: list[ExpandedMeasure],
) -> list[tuple[NoteEventNode, bool]]:
    """도돌이표(repeat)와 D.C. al Fine 흐름을 따라 실제 연주될 (음표, 점프 경계 여부) 시퀀스를 전개한다."""
    unrolled: list[tuple[NoteEventNode, bool]] = []
    repeated_starts: set[int] = set()
    dc_triggered = False
    idx = 0

    while idx < len(measures):
        m = measures[idx]
        jumped = False
        next_idx = idx + 1

        if dc_triggered and m.fine:
            jumped = True
            next_idx = len(measures)
        elif m.repeat_end:
            start_idx = idx
            while start_idx > 0 and not measures[start_idx].repeat_start:
                start_idx -= 1
            if start_idx not in repeated_starts:
                repeated_starts.add(start_idx)
                jumped = True
                next_idx = start_idx

        if not jumped and m.dc and not dc_triggered:
            dc_triggered = True
            jumped = True
            next_idx = 0

        for n_idx, note_ev in enumerate(m.notes):
            is_jump_boundary = jumped and (n_idx == len(m.notes) - 1)
            unrolled.append((note_ev, is_jump_boundary))

        idx = next_idx

    return unrolled


class SemanticAnalyzer:
    def __init__(self) -> None:
        self.patterns: dict[str, PatternNode] = {}
        self.expected_measure_beats: float = 4.0

    def analyze(self, program: ProgramNode) -> None:
        self.patterns.clear()
        self._validate_meta(program)
        self._validate_patterns(program)
        self._validate_tracks(program)

    def _validate_meta(self, program: ProgramNode) -> None:
        if len(program.metas) == 0:
            raise SemanticError("Missing required 'meta' block", program.line, program.column)
        if len(program.metas) > 1:
            dup = program.metas[1]
            raise SemanticError("Duplicate 'meta' block", dup.line, dup.column)

        meta: MetaNode = program.metas[0]
        seen_keys: set[str] = set()
        time_sig: tuple[int, int] | None = None

        for entry in meta.entries:
            if entry.key in seen_keys:
                raise SemanticError(
                    f"Duplicate '{entry.key}' property in 'meta' block",
                    entry.line,
                    entry.column,
                )
            seen_keys.add(entry.key)

            if entry.key == "bpm":
                assert isinstance(entry.value, int)
                if entry.value <= 0:
                    raise SemanticError("'bpm' must be greater than 0", entry.line, entry.column)
            elif entry.key == "time":
                assert isinstance(entry.value, tuple)
                num, denom = entry.value
                if num <= 0:
                    raise SemanticError(
                        "Time signature numerator must be greater than 0",
                        entry.line,
                        entry.column,
                    )
                if not is_power_of_two(denom):
                    raise SemanticError(
                        f"Time signature denominator must be a power of 2 (got {denom})",
                        entry.line,
                        entry.column,
                    )
                time_sig = (num, denom)

        for required_key in ("title", "bpm", "time"):
            if required_key not in seen_keys:
                raise SemanticError(
                    f"Missing required '{required_key}' property in 'meta' block",
                    meta.line,
                    meta.column,
                )

        assert time_sig is not None
        self.expected_measure_beats = time_sig[0] * (4.0 / time_sig[1])

    def _validate_patterns(self, program: ProgramNode) -> None:
        for pat in program.patterns:
            if pat.name in self.patterns:
                raise SemanticError(
                    f"Duplicate pattern name {pat.name!r}",
                    pat.line,
                    pat.column,
                )
            self.patterns[pat.name] = pat

        # 미사용 패턴을 포함한 모든 패턴의 순환 참조, 박자 분모, 음표 유효성 검사
        for pat in program.patterns:
            expanded_notes = expand_measure_items(pat.items, self.patterns, visiting={pat.name})
            for note_ev in expanded_notes:
                self._validate_note_pitches(note_ev, instrument=None)

    def _validate_tracks(self, program: ProgramNode) -> None:
        if len(program.tracks) == 0:
            raise SemanticError("At least one 'track' block is required", program.line, program.column)

        seen_tracks: set[str] = set()
        expected_measure_count: int | None = None
        expected_flow_sig: list[tuple[bool, bool, bool, bool]] | None = None

        for track in program.tracks:
            if track.name in seen_tracks:
                raise SemanticError(
                    f"Duplicate track name {track.name!r}",
                    track.line,
                    track.column,
                )
            seen_tracks.add(track.name)

            if track.instrument not in VALID_INSTRUMENTS:
                raise SemanticError(
                    f"Unsupported instrument {track.instrument!r} (expected 'piano' or 'drum')",
                    track.line,
                    track.column,
                )

            measures = flatten_track_measures(track, self.patterns)
            self._validate_single_track(track, measures)

            flow_sig = [(m.repeat_start, m.repeat_end, m.fine, m.dc) for m in measures]
            if expected_measure_count is None:
                expected_measure_count = len(measures)
                expected_flow_sig = flow_sig
            else:
                if len(measures) != expected_measure_count:
                    raise SemanticError(
                        f"Track {track.name!r} has {len(measures)} measures, expected {expected_measure_count}",
                        track.line,
                        track.column,
                    )
                if flow_sig != expected_flow_sig:
                    raise SemanticError(
                        f"Track {track.name!r} has mismatched repeat/fine/dc control flow with other tracks",
                        track.line,
                        track.column,
                    )

    def _validate_single_track(
        self,
        track: TrackNode,
        measures: list[ExpandedMeasure],
    ) -> None:
        fine_count = sum(1 for m in measures if m.fine)
        has_dc = any(m.dc for m in measures)

        if fine_count > 1:
            raise SemanticError(
                f"Track {track.name!r} cannot have multiple 'fine' markings",
                track.line,
                track.column,
            )
        if has_dc and fine_count == 0:
            raise SemanticError(
                f"Track {track.name!r} uses 'dc' without a 'fine' marking",
                track.line,
                track.column,
            )

        expected_end: str | None = None

        for measure in measures:
            if measure.repeat_start and expected_end is not None:
                raise SemanticError(
                    "Hairpin ('<' or '<<') cannot cross into a 'repeat' block",
                    measure.line,
                    measure.column,
                )

            measure_beats = 0.0
            for note_ev in measure.notes:
                measure_beats += calc_duration_beats(note_ev.duration_denom, note_ev.dots)
                self._validate_note_pitches(note_ev, track.instrument)
                expected_end = self._step_hairpin_state(note_ev, expected_end)

            if abs(measure_beats - self.expected_measure_beats) > 1e-6:
                raise SemanticError(
                    f"Measure duration mismatch: got {measure_beats:g} beats, expected {self.expected_measure_beats:g} beats",
                    measure.line,
                    measure.column,
                )

            if measure.repeat_end and expected_end is not None:
                raise SemanticError(
                    "Hairpin opened inside a 'repeat' block must close before the block ends",
                    measure.line,
                    measure.column,
                )

        if expected_end is not None:
            raise SemanticError(
                f"Unclosed hairpin in track {track.name!r}",
                track.line,
                track.column,
            )

        # D.C. al Fine 조기 종료 시 헤어핀이 열린 채 끝나지 않는지 실제 연주 순서로 검증
        unrolled_end: str | None = None
        for note_ev, _ in unroll_playback_notes(measures):
            unrolled_end = self._step_hairpin_state(note_ev, unrolled_end)
        if unrolled_end is not None:
            raise SemanticError(
                f"Unclosed hairpin in track {track.name!r} upon 'D.C. al Fine' termination",
                track.line,
                track.column,
            )

    @staticmethod
    def _step_hairpin_state(
        note_ev: NoteEventNode,
        expected_end: str | None,
    ) -> str | None:
        if note_ev.hairpin_start is not None:
            if expected_end is not None:
                raise SemanticError(
                    "Nested hairpin ('<' or '<<') is not allowed",
                    note_ev.line,
                    note_ev.column,
                )
            expected_end = HAIRPIN_PAIRS[note_ev.hairpin_start]

        if note_ev.hairpin_end is not None:
            if expected_end is None:
                raise SemanticError(
                    "Unmatched hairpin end ('>' or '>>')",
                    note_ev.line,
                    note_ev.column,
                )
            if note_ev.hairpin_end != expected_end:
                raise SemanticError(
                    f"Mismatched hairpin end: expected {expected_end!r}, got {note_ev.hairpin_end!r}",
                    note_ev.line,
                    note_ev.column,
                )
            expected_end = None

        return expected_end

    def _validate_note_pitches(
        self,
        note_ev: NoteEventNode,
        instrument: str | None,
    ) -> None:
        if note_ev.is_rest:
            return

        if len(note_ev.pitches) == 0:
            raise SemanticError(
                "Non-rest note event must contain at least one pitch",
                note_ev.line,
                note_ev.column,
            )
        if note_ev.is_chord and len(note_ev.pitches) < 2:
            raise SemanticError(
                f"Chord must contain at least 2 pitches (got {note_ev.pitches})",
                note_ev.line,
                note_ev.column,
            )
        if len(set(note_ev.pitches)) != len(note_ev.pitches):
            raise SemanticError(
                f"Duplicate pitch in chord {note_ev.pitches}",
                note_ev.line,
                note_ev.column,
            )

        has_drum = any(p in DRUM_NAMES for p in note_ev.pitches)
        has_pitch = any(p not in DRUM_NAMES for p in note_ev.pitches)
        if has_drum and has_pitch:
            raise SemanticError(
                f"Cannot mix drum tokens and musical pitches in {note_ev.pitches}",
                note_ev.line,
                note_ev.column,
            )

        for p in note_ev.pitches:
            if p in DRUM_NAMES:
                if instrument == "piano":
                    raise SemanticError(
                        f"Drum token {p!r} is not allowed in a piano track",
                        note_ev.line,
                        note_ev.column,
                    )
            else:
                if instrument == "drum":
                    raise SemanticError(
                        f"Pitch token {p!r} is not allowed in a drum track",
                        note_ev.line,
                        note_ev.column,
                    )
                try:
                    midi_num = pitch_to_midi(p)
                except ValueError as exc:
                    raise SemanticError(str(exc), note_ev.line, note_ev.column) from exc
                if not (0 <= midi_num <= 127):
                    raise SemanticError(
                        f"Pitch {p!r} (MIDI {midi_num}) is out of supported MIDI range 0..127 (C-1..G9)",
                        note_ev.line,
                        note_ev.column,
                    )