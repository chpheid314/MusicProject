from __future__ import annotations
from dataclasses import dataclass, replace
from fractions import Fraction
from errors import SemanticError
from ast_nodes import (
    ProgramNode,
    MetaNode,
    PatternNode,
    TrackNode,
    RepeatBlockNode,
    DcNode,
    NoteEventNode,
    PatternCallNode,
    MeasureItem,
)

VALID_INSTRUMENTS = {"piano", "drum"}
DRUM_NAMES = {"KICK", "SNARE", "HIHAT", "CRASH"}
VALID_DURATION_DENOMS = {1, 2, 4, 8, 16, 32, 64}
MAX_DOTS = 2
MAX_PATTERN_DEPTH = 16
MAX_EXPANDED_NOTES = 10000
MAX_TRACK_EXPANDED_NOTES = 50000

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
    """Convert a pitch token (e.g., 'C4', 'C#4', 'Bb3', 'C-1') to a MIDI number."""
    note_char = pitch_str[0]
    idx = 1
    accidental = 0
    if idx < len(pitch_str) and pitch_str[idx] in ("#", "b"):
        accidental = 1 if pitch_str[idx] == "#" else -1
        idx += 1
    octave_str = pitch_str[idx:]
    if len(octave_str) > 4:
        return -1
    octave = int(octave_str)
    return (octave + 1) * 12 + NOTE_SEMITONES[note_char] + accidental


def calc_duration_fraction(duration_denom: int, dots: int = 0) -> Fraction:
    """Convert note denominator and dot count into an exact quarter-note Fraction."""
    base = Fraction(4, duration_denom)
    return base * (Fraction(2) - Fraction(1, 2 ** dots))


def calc_duration_beats(duration_denom: int, dots: int = 0) -> float:
    """Convert note denominator and dot count into beats (quarter note = 1.0 beat)."""
    return float(calc_duration_fraction(duration_denom, dots))


def _apply_pattern_call_modifiers(
    call: PatternCallNode,
    notes: list[NoteEventNode],
) -> list[NoteEventNode]:
    """Merge call-site dynamic/hairpin modifiers onto the first and last expanded notes."""
    result = list(notes)
    first = result[0]

    if call.dynamic is not None and first.dynamic is not None:
        raise SemanticError(
            f"Conflicting dynamic marking '{call.dynamic}' on '@{call.pattern_name}': "
            f"pattern already defines '{first.dynamic}' on its first note",
            call.line,
            call.column,
            code="SEM011",
        )
    if call.hairpin_start is not None and first.hairpin_start is not None:
        raise SemanticError(
            f"Conflicting hairpin start marking on '@{call.pattern_name}': "
            f"pattern already defines hairpin start on its first note",
            call.line,
            call.column,
            code="SEM011",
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
            code="SEM011",
        )

    if call.hairpin_end is not None:
        result[-1] = replace(last, hairpin_end=call.hairpin_end)

    return result


def expand_measure_items(
    items: list[MeasureItem],
    patterns: dict[str, PatternNode],
    visiting: set[str] | None = None,
    depth: int = 0,
    counter: list[int] | None = None,
    max_notes: int = MAX_EXPANDED_NOTES,
) -> list[NoteEventNode]:
    """Recursively expand @pattern calls into NoteEventNode items and enforce safety bounds."""
    active = visiting or set()
    note_counter = counter if counter is not None else [0]
    expanded: list[NoteEventNode] = []

    for item in items:
        if isinstance(item, NoteEventNode):
            if item.duration_denom not in VALID_DURATION_DENOMS:
                raise SemanticError(
                    f"Unsupported note duration denominator {item.duration_denom} "
                    f"(allowed: {sorted(VALID_DURATION_DENOMS)})",
                    item.line,
                    item.column,
                    code="SEM012",
                )
            if item.dots > MAX_DOTS:
                raise SemanticError(
                    f"Too many dots on note: got {item.dots}, maximum allowed is {MAX_DOTS}",
                    item.line,
                    item.column,
                    code="SEM040",
                )
            note_counter[0] += 1
            if note_counter[0] > max_notes:
                raise SemanticError(
                    f"Expanded note count exceeds maximum limit ({max_notes})",
                    item.line,
                    item.column,
                    code="SEM042",
                )
            expanded.append(item)
        elif isinstance(item, PatternCallNode):
            if item.pattern_name not in patterns:
                raise SemanticError(
                    f"Undefined pattern '@{item.pattern_name}'",
                    item.line,
                    item.column,
                    code="SEM009",
                )
            if item.pattern_name in active:
                raise SemanticError(
                    f"Cyclic pattern reference '@{item.pattern_name}'",
                    item.line,
                    item.column,
                    code="SEM010",
                )
            if depth + 1 > MAX_PATTERN_DEPTH:
                raise SemanticError(
                    f"Maximum pattern nesting depth ({MAX_PATTERN_DEPTH}) exceeded at '@{item.pattern_name}'",
                    item.line,
                    item.column,
                    code="SEM041",
                )
            target_pat = patterns[item.pattern_name]
            pat_notes = expand_measure_items(
                target_pat.items,
                patterns,
                visiting=active | {item.pattern_name},
                depth=depth + 1,
                counter=note_counter,
                max_notes=max_notes,
            )
            expanded.extend(_apply_pattern_call_modifiers(item, pat_notes))

    return expanded


def flatten_track_measures(
    track: TrackNode,
    patterns: dict[str, PatternNode],
) -> list[ExpandedMeasure]:
    """Flatten track elements into sequential measures and validate repeat/fine/dc placement."""
    measures: list[ExpandedMeasure] = []
    track_note_counter = [0]

    for idx, elem in enumerate(track.elements):
        if isinstance(elem, DcNode):
            if len(measures) == 0:
                raise SemanticError(
                    "'dc' must appear after at least one measure",
                    elem.line,
                    elem.column,
                    code="SEM016",
                )
            if idx != len(track.elements) - 1:
                raise SemanticError(
                    "'dc' must be the final element in a track",
                    elem.line,
                    elem.column,
                    code="SEM018",
                )
            measures[-1].dc = True
            continue

        is_repeat = isinstance(elem, RepeatBlockNode)
        block = elem.measures if is_repeat else [elem]
        for m_idx, m in enumerate(block):
            if is_repeat and m.fine:
                raise SemanticError(
                    "'fine' cannot be placed inside a 'repeat' block",
                    m.line,
                    m.column,
                    code="SEM019",
                )
            measures.append(
                ExpandedMeasure(
                    measure_num=len(measures) + 1,
                    repeat_start=is_repeat and (m_idx == 0),
                    repeat_end=is_repeat and (m_idx == len(block) - 1),
                    fine=m.fine,
                    dc=False,
                    notes=expand_measure_items(
                        m.items,
                        patterns,
                        counter=track_note_counter,
                        max_notes=MAX_TRACK_EXPANDED_NOTES,
                    ),
                    line=m.line,
                    column=m.column,
                )
            )

    return measures


def unroll_playback_notes(
    measures: list[ExpandedMeasure],
) -> list[tuple[NoteEventNode, bool]]:
    """Unroll repeat blocks and D.C. al Fine jumps into playback order."""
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
        self.expected_measure_beats: Fraction = Fraction(4, 1)
        self.track_count: int = 0
        self.measures_per_track: int = 0

    def analyze(self, program: ProgramNode) -> None:
        self.patterns.clear()
        self.track_count = 0
        self.measures_per_track = 0
        self._validate_meta(program)
        self._validate_patterns(program)
        self._validate_tracks(program)

    def _validate_meta(self, program: ProgramNode) -> None:
        if len(program.metas) == 0:
            raise SemanticError(
                "Missing required 'meta' block",
                program.line,
                program.column,
                code="SEM001",
            )
        if len(program.metas) > 1:
            dup = program.metas[1]
            raise SemanticError("Duplicate 'meta' block", dup.line, dup.column, code="SEM002")

        meta: MetaNode = program.metas[0]
        seen_keys: set[str] = set()
        time_sig: tuple[int, int] | None = None

        for entry in meta.entries:
            if entry.key in seen_keys:
                raise SemanticError(
                    f"Duplicate '{entry.key}' property in 'meta' block",
                    entry.line,
                    entry.column,
                    code="SEM003",
                )
            seen_keys.add(entry.key)

            if entry.key == "bpm":
                if entry.value <= 0:
                    raise SemanticError(
                        "'bpm' must be greater than 0",
                        entry.line,
                        entry.column,
                        code="SEM004",
                    )
            elif entry.key == "time":
                num, denom = entry.value
                if num <= 0:
                    raise SemanticError(
                        "Time signature numerator must be greater than 0",
                        entry.line,
                        entry.column,
                        code="SEM005",
                    )
                if denom not in VALID_DURATION_DENOMS:
                    raise SemanticError(
                        f"Unsupported time signature denominator {denom} "
                        f"(allowed: {sorted(VALID_DURATION_DENOMS)})",
                        entry.line,
                        entry.column,
                        code="SEM006",
                    )
                time_sig = (num, denom)

        for required_key in ("title", "bpm", "time"):
            if required_key not in seen_keys:
                raise SemanticError(
                    f"Missing required '{required_key}' property in 'meta' block",
                    meta.line,
                    meta.column,
                    code="SEM007",
                )

        assert time_sig is not None
        self.expected_measure_beats = Fraction(time_sig[0] * 4, time_sig[1])

    def _validate_patterns(self, program: ProgramNode) -> None:
        for pat in program.patterns:
            if pat.name in self.patterns:
                raise SemanticError(
                    f"Duplicate pattern name {pat.name!r}",
                    pat.line,
                    pat.column,
                    code="SEM008",
                )
            self.patterns[pat.name] = pat

        for pat in program.patterns:
            expanded_notes = expand_measure_items(
                pat.items,
                self.patterns,
                visiting={pat.name},
                depth=1,
            )
            for note_ev in expanded_notes:
                self._validate_note_pitches(note_ev, instrument=None)

    def _validate_tracks(self, program: ProgramNode) -> None:
        if len(program.tracks) == 0:
            raise SemanticError(
                "At least one 'track' block is required",
                program.line,
                program.column,
                code="SEM013",
            )

        seen_tracks: set[str] = set()
        expected_measure_count: int | None = None
        expected_flow_sig: list[tuple[bool, bool, bool, bool]] | None = None

        for track in program.tracks:
            if track.name in seen_tracks:
                raise SemanticError(
                    f"Duplicate track name {track.name!r}",
                    track.line,
                    track.column,
                    code="SEM014",
                )
            seen_tracks.add(track.name)

            if track.instrument not in VALID_INSTRUMENTS:
                raise SemanticError(
                    f"Unsupported instrument {track.instrument!r} (expected 'piano' or 'drum')",
                    track.line,
                    track.column,
                    code="SEM015",
                )

            measures = flatten_track_measures(track, self.patterns)
            if len(measures) == 0:
                raise SemanticError(
                    f"Track {track.name!r} must contain at least one measure",
                    track.line,
                    track.column,
                    code="SEM038",
                )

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
                        code="SEM020",
                    )
                if flow_sig != expected_flow_sig:
                    raise SemanticError(
                        f"Track {track.name!r} has mismatched repeat/fine/dc control flow with other tracks",
                        track.line,
                        track.column,
                        code="SEM021",
                    )

        self.track_count = len(program.tracks)
        self.measures_per_track = expected_measure_count or 0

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
                code="SEM022",
            )
        if has_dc and fine_count == 0:
            raise SemanticError(
                f"Track {track.name!r} uses 'dc' without a 'fine' marking",
                track.line,
                track.column,
                code="SEM023",
            )

        expected_end: str | None = None

        for measure in measures:
            if measure.repeat_start and expected_end is not None:
                raise SemanticError(
                    "Hairpin ('<' or '<<') cannot cross into a 'repeat' block",
                    measure.line,
                    measure.column,
                    code="SEM025",
                )

            measure_beats = Fraction(0, 1)
            for note_ev in measure.notes:
                measure_beats += calc_duration_fraction(note_ev.duration_denom, note_ev.dots)
                self._validate_note_pitches(note_ev, track.instrument)
                expected_end = self._step_hairpin_state(note_ev, expected_end)

            if measure_beats != self.expected_measure_beats:
                raise SemanticError(
                    f"Measure duration mismatch: got {float(measure_beats):g} beats, "
                    f"expected {float(self.expected_measure_beats):g} beats",
                    measure.line,
                    measure.column,
                    code="SEM024",
                )

            if measure.repeat_end and expected_end is not None:
                raise SemanticError(
                    "Hairpin opened inside a 'repeat' block must close before the block ends",
                    measure.line,
                    measure.column,
                    code="SEM026",
                )

        if expected_end is not None:
            raise SemanticError(
                f"Unclosed hairpin in track {track.name!r}",
                track.line,
                track.column,
                code="SEM030",
            )

        # Verify hairpins also close properly along unrolled D.C. al Fine playback order.
        unrolled_end: str | None = None
        for note_ev, _ in unroll_playback_notes(measures):
            unrolled_end = self._step_hairpin_state(note_ev, unrolled_end)
        if unrolled_end is not None:
            raise SemanticError(
                f"Unclosed hairpin in track {track.name!r} upon 'D.C. al Fine' termination",
                track.line,
                track.column,
                code="SEM031",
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
                    code="SEM027",
                )
            expected_end = HAIRPIN_PAIRS[note_ev.hairpin_start]
        elif expected_end is not None and note_ev.hairpin_end is None and note_ev.dynamic is not None:
            raise SemanticError(
                f"Explicit dynamic '{note_ev.dynamic}' cannot appear inside an active hairpin",
                note_ev.line,
                note_ev.column,
                code="SEM037",
            )

        if note_ev.hairpin_end is not None:
            if expected_end is None:
                raise SemanticError(
                    "Unmatched hairpin end ('>' or '>>')",
                    note_ev.line,
                    note_ev.column,
                    code="SEM028",
                )
            if note_ev.hairpin_end != expected_end:
                raise SemanticError(
                    f"Mismatched hairpin end: expected {expected_end!r}, got {note_ev.hairpin_end!r}",
                    note_ev.line,
                    note_ev.column,
                    code="SEM029",
                )
            expected_end = None

        return expected_end

    def _validate_note_pitches(
        self,
        note_ev: NoteEventNode,
        instrument: str | None,
    ) -> None:
        if note_ev.is_rest:
            if note_ev.staccato:
                raise SemanticError(
                    "Staccato '!' cannot be applied to a rest",
                    note_ev.line,
                    note_ev.column,
                    code="SEM039",
                )
            return

        if len(set(note_ev.pitches)) != len(note_ev.pitches):
            raise SemanticError(
                f"Duplicate pitch in chord {note_ev.pitches}",
                note_ev.line,
                note_ev.column,
                code="SEM032",
            )

        has_drum = any(p in DRUM_NAMES for p in note_ev.pitches)
        has_pitch = any(p not in DRUM_NAMES for p in note_ev.pitches)
        if has_drum and has_pitch:
            raise SemanticError(
                f"Cannot mix drum tokens and musical pitches in {note_ev.pitches}",
                note_ev.line,
                note_ev.column,
                code="SEM033",
            )

        seen_midis: set[int] = set()
        for p in note_ev.pitches:
            if p in DRUM_NAMES:
                if instrument == "piano":
                    raise SemanticError(
                        f"Drum token {p!r} is not allowed in a piano track",
                        note_ev.line,
                        note_ev.column,
                        code="SEM034",
                    )
            else:
                if instrument == "drum":
                    raise SemanticError(
                        f"Pitch token {p!r} is not allowed in a drum track",
                        note_ev.line,
                        note_ev.column,
                        code="SEM035",
                    )
                midi_num = pitch_to_midi(p)
                if not (0 <= midi_num <= 127):
                    raise SemanticError(
                        f"Pitch {p!r} (MIDI {midi_num}) is out of supported MIDI range 0..127 (C-1..G9)",
                        note_ev.line,
                        note_ev.column,
                        code="SEM036",
                    )
                if midi_num in seen_midis:
                    raise SemanticError(
                        f"Enharmonic duplicate pitch in chord {note_ev.pitches} (MIDI {midi_num})",
                        note_ev.line,
                        note_ev.column,
                        code="SEM032",
                    )
                seen_midis.add(midi_num)