from __future__ import annotations
import json
from pathlib import Path
from music21 import (
    stream, note, chord, meter, instrument, metadata,
    tempo, bar, articulations, dynamics, repeat, midi,
    clef, percussion, pitch,
)

DRUM_MAP = {
    "KICK": 36,
    "SNARE": 38,
    "HIHAT": 42,
    "CRASH": 49,
}

# Standard percussion staff positions and noteheads: (step, octave, notehead, instrument_cls)
DRUM_NOTATION_MAP = {
    "KICK": ("F", 4, "normal", instrument.BassDrum),
    "SNARE": ("C", 5, "normal", instrument.SnareDrum),
    "HIHAT": ("G", 5, "x", instrument.HiHatCymbal),
    "CRASH": ("A", 5, "x", instrument.CrashCymbals),
}

DYNAMIC_MARKS = {"pp", "p", "mp", "mf", "f", "ff"}

HAIRPIN_CLS = {
    "cresc": dynamics.Crescendo,
    "decresc": dynamics.Diminuendo,
}


def _dsl_pitch_to_music21(pitch_str: str) -> pitch.Pitch:
    """Convert a DSL pitch string (e.g., 'C-1', 'Bb4', 'C#4') into a music21 Pitch."""
    p = pitch.Pitch()
    p.step = pitch_str[0]
    idx = 1
    if idx < len(pitch_str) and pitch_str[idx] in ("#", "b"):
        p.accidental = pitch.Accidental("sharp" if pitch_str[idx] == "#" else "flat")
        idx += 1
    p.octave = int(pitch_str[idx:])
    return p


def _create_drum_element(raw_pitches: list[str]):
    """Convert drum tokens into a music21 Unpitched note or PercussionChord."""
    if not raw_pitches:
        return note.Rest()

    unpitched_notes: list[note.Unpitched] = []
    for p in raw_pitches:
        if p not in DRUM_NOTATION_MAP:
            raise ValueError(f"Unsupported drum token: {p}")

        step, octave, head, inst_cls = DRUM_NOTATION_MAP[p]
        u = note.Unpitched()
        u.displayStep = step
        u.displayOctave = octave
        if head != "normal":
            u.notehead = head

        inst = inst_cls()
        if getattr(inst, "percMap", None) is not None:
            inst.percMap.midiPitch = DRUM_MAP[p]
        u.storedInstrument = inst
        unpitched_notes.append(u)

    return unpitched_notes[0] if len(unpitched_notes) == 1 else percussion.PercussionChord(unpitched_notes)


def _build_music21_element(n_data: dict, is_drum: bool):
    """Convert a single IR note/chord/rest dictionary into a music21 object."""
    raw_pitches = n_data["pitches"]
    if is_drum:
        el = _create_drum_element(raw_pitches)
    elif not raw_pitches:
        el = note.Rest()
    elif len(raw_pitches) == 1:
        el = note.Note(_dsl_pitch_to_music21(raw_pitches[0]))
    else:
        el = chord.Chord([_dsl_pitch_to_music21(raw) for raw in raw_pitches])

    el.quarterLength = n_data["duration"]
    if raw_pitches and n_data.get("articulation") == "staccato":
        el.articulations.append(articulations.Staccato())
    return el


def render_score_from_ir(
    ir_path: str,
    output_xml: str = "output_score.musicxml",
    output_mid: str = "output_score.mid",
) -> None:
    ir = json.loads(Path(ir_path).read_text(encoding="utf-8"))
    tracks = ir.get("score_ir", {}).get("tracks", [])
    if not tracks:
        raise ValueError("No tracks found in score_ir.")

    meta = ir["metadata"]
    score = stream.Score()
    score.insert(0, metadata.Metadata())
    score.metadata.title = meta["title"]

    ts_str = f"{meta['time_signature'][0]}/{meta['time_signature'][1]}"
    drum_track_indices: list[int] = []
    has_jumps = False

    for track_idx, track_data in enumerate(tracks):
        part = stream.Part()
        part.id = track_data["name"]
        part.partName = track_data["name"]
        is_drum = (track_data["instrument"] == "drum")

        if is_drum:
            drum_track_indices.append(track_idx)
            part.insert(0, instrument.Percussion())
        else:
            part.insert(0, instrument.Piano())

        measures_data = track_data.get("measures") or [{"measure_num": 1, "notes": []}]
        hairpin_notes = []
        hairpin_type = None

        for m_idx, m_data in enumerate(measures_data):
            m = stream.Measure(number=m_data["measure_num"])

            if m_idx == 0:
                if is_drum:
                    m.insert(0, clef.PercussionClef())
                m.insert(0, meter.TimeSignature(ts_str))
                if track_idx == 0:
                    m.insert(0, tempo.MetronomeMark(number=meta["bpm"]))

            if m_data.get("repeat_start"):
                m.leftBarline = bar.Repeat(direction="start")
                has_jumps = True

            for n_data in m_data.get("notes", []):
                el = _build_music21_element(n_data, is_drum)
                m.append(el)

                dyn = n_data.get("dynamic")
                if dyn in DYNAMIC_MARKS:
                    m.insert(el.offset, dynamics.Dynamic(dyn))

                hp_start = n_data.get("hairpin_start")
                hp_end = n_data.get("hairpin_end")

                if hp_start in ("cresc_start", "decresc_start"):
                    hairpin_notes = [el]
                    hairpin_type = "cresc" if hp_start == "cresc_start" else "decresc"
                elif hairpin_notes:
                    hairpin_notes.append(el)

                if hp_end in ("cresc_end", "decresc_end") and hairpin_notes:
                    spanner_cls = HAIRPIN_CLS.get(hairpin_type)
                    if spanner_cls is not None:
                        part.insert(0, spanner_cls(hairpin_notes))
                    hairpin_notes = []
                    hairpin_type = None

            if m_data.get("fine"):
                m.append(repeat.Fine())
                has_jumps = True
            if m_data.get("dc"):
                m.append(repeat.DaCapoAlFine())
                has_jumps = True
            if m_data.get("repeat_end"):
                m.rightBarline = bar.Repeat(direction="end")
                has_jumps = True

            part.append(m)

        score.append(part)
        part.offset = 0.0

    score.write("musicxml", fp=output_xml)
    print(f"Generated MusicXML: {output_xml}")

    midi_score = score.expandRepeats() if has_jumps else score
    mf = midi.translate.streamToMidiFile(midi_score)
    part_tracks = mf.tracks[-len(tracks):]
    for d_idx in drum_track_indices:
        if d_idx < len(part_tracks):
            for event in part_tracks[d_idx].events:
                if event.channel is not None:
                    event.channel = 10

    mf.open(output_mid, "wb")
    mf.write()
    mf.close()
    print(f"Generated MIDI (drum channel 10): {output_mid}")


if __name__ == "__main__":
    import sys

    ir_file = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("output/airplane_ir.json")
    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)

    stem = ir_file.stem.removesuffix("_ir")
    render_score_from_ir(
        str(ir_file),
        output_xml=str(out_dir / f"{stem}.musicxml"),
        output_mid=str(out_dir / f"{stem}.mid"),
    )