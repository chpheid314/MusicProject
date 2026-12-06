from __future__ import annotations
from ast_nodes import (
    ProgramNode,
    PatternNode,
    TrackNode,
    NoteEventNode,
)
from semantic import (
    ExpandedMeasure,
    pitch_to_midi,
    calc_duration_beats,
    flatten_track_measures,
    unroll_playback_notes,
)

DRUM_MIDI_MAP = {
    "KICK": 36,
    "SNARE": 38,
    "HIHAT": 42,
    "CRASH": 49,
}

DYNAMIC_VELOCITY_MAP = {
    "pp": 30,
    "p": 45,
    "mp": 60,
    "mf": 75,
    "f": 100,
    "ff": 115,
}

DYNAMIC_LEVELS = ["pp", "p", "mp", "mf", "f", "ff"]

DEFAULT_PIANO_VELOCITY = 75   # mf
DEFAULT_DRUM_VELOCITY = 85


class IRGenerator:
    def __init__(self) -> None:
        self.patterns: dict[str, PatternNode] = {}

    def generate(self, program: ProgramNode) -> dict:
        if not program.metas:
            raise ValueError("ProgramNode must contain a 'meta' block")

        self.patterns = {pat.name: pat for pat in program.patterns}
        metadata = self._build_metadata(program)
        score_tracks: list[dict] = []
        audio_events: list[dict] = []
        max_total_beats = 0.0

        for track in program.tracks:
            expanded_measures = flatten_track_measures(track, self.patterns)
            score_tracks.append(self._build_score_track(track, expanded_measures))

            track_events, track_beats = self._build_audio_events(track, expanded_measures)
            audio_events.extend(track_events)
            max_total_beats = max(max_total_beats, track_beats)

        return {
            "metadata": metadata,
            "score_ir": {
                "tracks": score_tracks,
            },
            "audio_ir": {
                "total_beats": round(max_total_beats, 6),
                "events": audio_events,
            },
        }

    def _build_metadata(self, program: ProgramNode) -> dict:
        raw = {entry.key: entry.value for entry in program.metas[0].entries}
        num, denom = raw["time"]
        return {
            "title": raw["title"],
            "bpm": raw["bpm"],
            "time_signature": [num, denom],
        }

    # ------------------------------------------------------------------
    # score_ir 생성
    # ------------------------------------------------------------------
    def _build_score_track(
        self,
        track: TrackNode,
        measures: list[ExpandedMeasure],
    ) -> dict:
        score_measures: list[dict] = []

        for m in measures:
            score_notes: list[dict] = []
            for note_ev in m.notes:
                dur = round(calc_duration_beats(note_ev.duration_denom, note_ev.dots), 6)
                dyn_val = (
                    note_ev.hairpin_start
                    or note_ev.hairpin_end
                    or note_ev.dynamic
                )
                score_notes.append(
                    {
                        "pitches": list(note_ev.pitches),
                        "duration": dur,
                        "dynamic": dyn_val,
                        "articulation": "staccato" if note_ev.staccato else "normal",
                    }
                )

            score_measures.append(
                {
                    "measure_num": m.measure_num,
                    "repeat_start": m.repeat_start,
                    "repeat_end": m.repeat_end,
                    "fine": m.fine,
                    "dc": m.dc,
                    "notes": score_notes,
                }
            )

        return {
            "name": track.name,
            "instrument": track.instrument,
            "measures": score_measures,
        }

    # ------------------------------------------------------------------
    # audio_ir 생성 (repeat / D.C. al Fine 전개 및 헤어핀 보간 포함)
    # ------------------------------------------------------------------
    def _build_audio_events(
        self,
        track: TrackNode,
        measures: list[ExpandedMeasure],
    ) -> tuple[list[dict], float]:
        is_drum = track.instrument == "drum"
        default_vel = DEFAULT_DRUM_VELOCITY if is_drum else DEFAULT_PIANO_VELOCITY
        playback_items = unroll_playback_notes(measures)

        events: list[dict] = []
        current_beat = 0.0
        current_vel = default_vel
        i = 0
        total_notes = len(playback_items)

        while i < total_notes:
            note_ev, _ = playback_items[i]
            full_dur = calc_duration_beats(note_ev.duration_denom, note_ev.dots)

            if note_ev.dynamic is not None:
                current_vel = DYNAMIC_VELOCITY_MAP[note_ev.dynamic]

            if note_ev.hairpin_start is not None:
                hairpin_kind = (
                    "cresc" if note_ev.hairpin_start == "cresc_start" else "decresc"
                )
                end_idx = i
                while end_idx < total_notes and playback_items[end_idx][0].hairpin_end is None:
                    end_idx += 1
                if end_idx >= total_notes:
                    raise ValueError("Unclosed hairpin in playback sequence")

                span_notes = [n for n, _ in playback_items[i : end_idx + 1]]
                start_vel = current_vel
                target_vel = self._resolve_hairpin_target_vel(
                    playback_items,
                    i,
                    end_idx,
                    start_vel,
                    hairpin_kind,
                )

                sounding_count = sum(1 for n in span_notes if not n.is_rest)
                sounding_step = 0

                for span_note in span_notes:
                    span_dur = calc_duration_beats(span_note.duration_denom, span_note.dots)
                    if not span_note.is_rest:
                        sounding_step += 1
                        interp_vel = int(
                            start_vel
                            + (target_vel - start_vel) * (sounding_step / sounding_count)
                        )
                        interp_vel = max(1, min(127, interp_vel))
                        events.append(
                            self._make_audio_event(
                                track.name,
                                is_drum,
                                span_note,
                                current_beat,
                                span_dur,
                                interp_vel,
                            )
                        )
                    current_beat += span_dur

                current_vel = target_vel
                i = end_idx + 1
                continue

            if not note_ev.is_rest:
                events.append(
                    self._make_audio_event(
                        track.name,
                        is_drum,
                        note_ev,
                        current_beat,
                        full_dur,
                        current_vel,
                    )
                )

            current_beat += full_dur
            i += 1

        return events, current_beat

    def _resolve_hairpin_target_vel(
        self,
        playback_items: list[tuple[NoteEventNode, bool]],
        start_idx: int,
        end_idx: int,
        start_vel: int,
        hairpin_kind: str,
    ) -> int:
        is_cresc = hairpin_kind == "cresc"

        # 1) 헤어핀 종료 음표 자체에 방향이 일치하는 명시적 셈여림이 있으면 우선 사용
        end_note, jumped_at_end = playback_items[end_idx]
        if end_idx > start_idx and end_note.dynamic is not None:
            candidate_vel = DYNAMIC_VELOCITY_MAP[end_note.dynamic]
            if (is_cresc and candidate_vel > start_vel) or (not is_cresc and candidate_vel < start_vel):
                return candidate_vel

        # 2) 도돌이표/D.C. 점프 직전이 아니라면 헤어핀 직후 첫 발음 음표의 명시적 셈여림을 목표치로 사용
        if not jumped_at_end:
            next_sounding = next(
                (n for n, _ in playback_items[end_idx + 1 :] if not n.is_rest),
                None,
            )
            if next_sounding is not None and next_sounding.dynamic is not None:
                candidate_vel = DYNAMIC_VELOCITY_MAP[next_sounding.dynamic]
                if (is_cresc and candidate_vel > start_vel) or (not is_cresc and candidate_vel < start_vel):
                    return candidate_vel

        # 3) 없으면 현재 음량과 가장 가까운 셈여림 단계에서 한 단계 증감
        closest_level_idx = min(
            range(len(DYNAMIC_LEVELS)),
            key=lambda idx: abs(DYNAMIC_VELOCITY_MAP[DYNAMIC_LEVELS[idx]] - start_vel),
        )
        step = 1 if is_cresc else -1
        next_level_idx = max(0, min(len(DYNAMIC_LEVELS) - 1, closest_level_idx + step))
        return DYNAMIC_VELOCITY_MAP[DYNAMIC_LEVELS[next_level_idx]]

    @staticmethod
    def _make_audio_event(
        track_name: str,
        is_drum: bool,
        note_ev: NoteEventNode,
        start_beat: float,
        full_dur: float,
        velocity: int,
    ) -> dict:
        midi_pitches = [
            DRUM_MIDI_MAP[p] if is_drum else pitch_to_midi(p)
            for p in note_ev.pitches
        ]
        actual_dur = full_dur * 0.5 if note_ev.staccato else full_dur
        return {
            "track": track_name,
            "is_drum": is_drum,
            "pitches": midi_pitches,
            "start_beat": round(start_beat, 6),
            "duration_beat": round(actual_dur, 6),
            "velocity": velocity,
        }