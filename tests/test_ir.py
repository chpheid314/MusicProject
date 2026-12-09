from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
EXAMPLES_DIR = ROOT_DIR / "examples"

from main import compile_dsl_to_ir


def test_airplane_ir():
    dsl_source = (EXAMPLES_DIR / "airplane.dsl").read_text(encoding="utf-8-sig")
    ir = compile_dsl_to_ir(dsl_source)

    assert ir["metadata"] == {"title": "Airplane", "bpm": 120, "time_signature": [4, 4]}

    tracks = ir["score_ir"]["tracks"]
    assert [t["name"] for t in tracks] == ["RightHand", "Drums"]
    assert len(tracks[0]["measures"]) == 8
    assert len(tracks[1]["measures"]) == 8

    # Score IR preserves explicit dynamics and hairpin markers separately.
    assert tracks[0]["measures"][0]["notes"][0]["dynamic"] == "mf"
    assert tracks[0]["measures"][6]["notes"][0]["dynamic"] == "f"
    cresc_start = tracks[0]["measures"][4]["notes"][0]
    cresc_end = tracks[0]["measures"][5]["notes"][-1]
    assert cresc_start["dynamic"] is None
    assert cresc_start["hairpin_start"] == "cresc_start"
    assert cresc_start["hairpin_end"] is None
    assert cresc_end["dynamic"] is None
    assert cresc_end["hairpin_start"] is None
    assert cresc_end["hairpin_end"] == "cresc_end"

    # Verify total beats, staccato duration, and crescendo velocities in audio_ir
    audio = ir["audio_ir"]
    assert audio["total_beats"] == 32.0

    rh_events = [e for e in audio["events"] if e["track"] == "RightHand"]
    # First note of measure 3 (beat 8.0) is a staccato quarter note, so 0.5 beats
    beat8_note = next(e for e in rh_events if e["start_beat"] == 8.0)
    assert beat8_note["duration_beat"] == 0.5

    # Verify gradual velocity increase across crescendo span in measures 5-6 (beats 16.0-22.0)
    cresc_vels = [e["velocity"] for e in rh_events if 16.0 <= e["start_beat"] <= 22.0]
    assert cresc_vels == sorted(cresc_vels)
    assert cresc_vels[0] > 75
    assert cresc_vels[-1] == 100


def test_star_ir():
    dsl_source = (EXAMPLES_DIR / "star.dsl").read_text(encoding="utf-8-sig")
    ir = compile_dsl_to_ir(dsl_source)

    assert ir["metadata"] == {
        "title": "Twinkle Little Star",
        "bpm": 120,
        "time_signature": [4, 4],
    }

    rh_measures = ir["score_ir"]["tracks"][0]["measures"]
    assert len(rh_measures) == 6
    assert rh_measures[3]["fine"] is True
    assert rh_measures[4]["repeat_start"] is True
    assert rh_measures[5]["repeat_end"] is True
    assert rh_measures[5]["dc"] is True

    # A (4 measures) + B*2 (4 measures) + A up to Fine after D.C. (4 measures) = 12 measures (48.0 beats)
    assert ir["audio_ir"]["total_beats"] == 48.0


def test_baby_shark_ir():
    dsl_source = (EXAMPLES_DIR / "baby_shark.dsl").read_text(encoding="utf-8-sig")
    ir = compile_dsl_to_ir(dsl_source)

    assert ir["metadata"] == {"title": "Baby Shark", "bpm": 115, "time_signature": [4, 4]}
    assert len(ir["score_ir"]["tracks"][0]["measures"]) == 24
    assert ir["audio_ir"]["total_beats"] == 96.0

    # Verify accidental F#4 maps accurately to MIDI note number 66
    rh_pitches = {
        p
        for e in ir["audio_ir"]["events"]
        if e["track"] == "RightHand"
        for p in e["pitches"]
    }
    assert 66 in rh_pitches


def test_decrescendo_and_chords_ir():
    source = """
    meta { title: "ChordTest"; bpm: 120; time: 4/4; }
    track Piano (instrument = piano) {
        | f << [C4, E4, G4]:4 D4:4 C4:2 >> |
    }
    """
    ir = compile_dsl_to_ir(source)
    notes = ir["score_ir"]["tracks"][0]["measures"][0]["notes"]
    assert notes[0]["pitches"] == ["C4", "E4", "G4"]
    assert notes[0]["dynamic"] == "f"
    assert notes[0]["hairpin_start"] == "decresc_start"
    assert notes[0]["hairpin_end"] is None
    assert notes[2]["dynamic"] is None
    assert notes[2]["hairpin_start"] is None
    assert notes[2]["hairpin_end"] == "decresc_end"

    events = ir["audio_ir"]["events"]
    assert events[0]["pitches"] == [60, 64, 67]
    velocities = [ev["velocity"] for ev in events]
    assert velocities[0] > velocities[1] > velocities[2]
    assert velocities[-1] == 75


if __name__ == "__main__":
    for test in (
        test_airplane_ir,
        test_star_ir,
        test_baby_shark_ir,
        test_decrescendo_and_chords_ir,
    ):
        test()
        print(f"{test.__name__}: PASS")
