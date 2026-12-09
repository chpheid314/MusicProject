import pytest
from main import compile_dsl_to_ir
from errors import LexicalError, SemanticError


def wrap_dsl(body: str, time_sig: str = "4/4") -> str:
    return f'meta {{ title: "Test"; bpm: 120; time: {time_sig}; }}\n{body}'


def test_bug15_long_integer_raises_lexical_error():
    src = 'meta { title: "Test"; bpm: 1234567890; time: 4/4; } track P (instrument = piano) { | C4:1 | }'
    with pytest.raises(LexicalError) as exc:
        compile_dsl_to_ir(src)
    assert exc.value.code == "LEX006"


def test_bug03_dynamic_inside_hairpin_raises_semantic_error():
    src = wrap_dsl("track P (instrument = piano) { | p < C4:4 ff D4:4 E4:4 F4:4 > | }")
    with pytest.raises(SemanticError) as exc:
        compile_dsl_to_ir(src)
    assert exc.value.code == "SEM037"


def test_bug03_dynamic_at_hairpin_boundaries_allowed():
    src = wrap_dsl("track P (instrument = piano) { | p < C4:4 D4:4 E4:4 ff F4:4 > | }")
    ir = compile_dsl_to_ir(src)
    assert len(ir["audio_ir"]["events"]) == 4


def test_bug07_empty_track_raises_semantic_error():
    src = wrap_dsl("track Empty (instrument = piano) {}")
    with pytest.raises(SemanticError) as exc:
        compile_dsl_to_ir(src)
    assert exc.value.code == "SEM038"


def test_bug08_staccato_on_rest_raises_semantic_error():
    src = wrap_dsl("track P (instrument = piano) { | R:1! | }")
    with pytest.raises(SemanticError) as exc:
        compile_dsl_to_ir(src)
    assert exc.value.code == "SEM039"


def test_bug09_enharmonic_duplicate_chord_raises_semantic_error():
    src = wrap_dsl("track P (instrument = piano) { | [C#4, Db4]:1 | }")
    with pytest.raises(SemanticError) as exc:
        compile_dsl_to_ir(src)
    assert exc.value.code == "SEM032"


def test_bug10_11_duration_bounds_and_exact_measure_check():
    with pytest.raises(SemanticError) as exc_denom:
        compile_dsl_to_ir(wrap_dsl("track P (instrument = piano) { | D4:8388608 | }"))
    assert exc_denom.value.code == "SEM012"

    with pytest.raises(SemanticError) as exc_dots:
        compile_dsl_to_ir(wrap_dsl("track P (instrument = piano) { | C4:2... | }"))
    assert exc_dots.value.code == "SEM040"


def test_bug12_exponential_pattern_expansion_blocked():
    lines = ["pattern A0 { C4:4 }"]
    for i in range(1, 16):
        lines.append(f"pattern A{i} {{ @A{i-1} @A{i-1} }}")
    lines.append("track P (instrument = piano) { | @A15 | }")
    with pytest.raises(SemanticError) as exc:
        compile_dsl_to_ir(wrap_dsl("\n".join(lines)))
    assert exc.value.code == "SEM042"


def test_bug01_02_score_ir_preserves_dynamic_and_hairpin_fields():
    src = wrap_dsl(
        "pattern single { C4:1 }\n"
        "track P (instrument = piano) {\n"
        "  | p < C4:2 ff D4:2 > |\n"
        "  | f < @single > |\n"
        "}"
    )
    ir = compile_dsl_to_ir(src)
    m1_notes = ir["score_ir"]["tracks"][0]["measures"][0]["notes"]
    assert m1_notes[0]["dynamic"] == "p"
    assert m1_notes[0]["hairpin_start"] == "cresc_start"
    assert m1_notes[0]["hairpin_end"] is None

    assert m1_notes[1]["dynamic"] == "ff"
    assert m1_notes[1]["hairpin_start"] is None
    assert m1_notes[1]["hairpin_end"] == "cresc_end"

    m2_notes = ir["score_ir"]["tracks"][0]["measures"][1]["notes"]
    assert m2_notes[0]["dynamic"] == "f"
    assert m2_notes[0]["hairpin_start"] == "cresc_start"
    assert m2_notes[0]["hairpin_end"] == "cresc_end"


def test_bug13_hairpin_target_velocity_does_not_cross_repeat_jump():
    src = wrap_dsl(
        "track P (instrument = piano) {\n"
        "  repeat {\n"
        "    | ff C4:2 p < D4:4 > R:4 |\n"
        "  }\n"
        "}"
    )
    ir = compile_dsl_to_ir(src)
    events = ir["audio_ir"]["events"]
    # D4 (index 1) in the first iteration must not jump back to the repeat start to target ff (115);
    # it should crescendo by only one step above p (45) to mp (60)
    assert events[1]["velocity"] == 60


import json
import wave


def test_bug01_02_05_score_backend_musicxml_pitch_and_hairpins(tmp_path):
    from music21 import converter, dynamics
    from score_backend import render_score_from_ir

    src = wrap_dsl(
        "pattern single { C-1:1 }\n"
        "track P (instrument = piano) {\n"
        "  | p < C#-1:2 ff Db4:2 > |\n"
        "  | f < @single > |\n"
        "}"
    )
    ir = compile_dsl_to_ir(src)
    ir_path = tmp_path / "test_ir.json"
    xml_path = tmp_path / "test.musicxml"
    mid_path = tmp_path / "test.mid"
    ir_path.write_text(json.dumps(ir), encoding="utf-8")

    render_score_from_ir(str(ir_path), output_xml=str(xml_path), output_mid=str(mid_path))

    parsed = converter.parse(str(xml_path))
    notes = list(parsed.recurse().notes)
    assert [n.pitch.midi for n in notes] == [1, 61, 0]

    wedges = list(parsed.recurse().getElementsByClass(dynamics.DynamicWedge))
    assert len(wedges) == 2

    dyn_marks = [d.value for d in parsed.recurse().getElementsByClass(dynamics.Dynamic)]
    assert dyn_marks == ["p", "ff", "f"]


def test_bug06_imp02_midi_and_wav_playback_consistency_with_repeat_and_dc(tmp_path):
    from music21 import converter, midi, repeat
    from score_backend import render_score_from_ir
    from audio_backend import render_audio_from_ir

    src = wrap_dsl(
        "track P (instrument = piano) {\n"
        "  repeat {\n"
        "    | C4:1 |\n"
        "  }\n"
        "  | D4:1 fine |\n"
        "  | E4:1 |\n"
        "  dc\n"
        "}"
    )
    # Per standard notation convention (repeats are not re-taken after D.C.) and unroll_playback_notes():
    # C4 (repeat 1) -> C4 (repeat 2) -> D4 (fine) -> E4 (dc) -> C4 (once) -> D4 (end at fine) = 6 measures (24 beats)
    ir = compile_dsl_to_ir(src)
    ir_path = tmp_path / "dc_ir.json"
    xml_path = tmp_path / "dc.musicxml"
    mid_path = tmp_path / "dc.mid"
    wav_path = tmp_path / "dc.wav"
    ir_path.write_text(json.dumps(ir), encoding="utf-8")

    render_score_from_ir(str(ir_path), output_xml=str(xml_path), output_mid=str(mid_path))
    render_audio_from_ir(str(ir_path), output_wav=str(wav_path), play=False, seed=42)

    parsed_xml = converter.parse(str(xml_path))
    assert len(list(parsed_xml.recurse().getElementsByClass(repeat.Fine))) == 1
    assert len(list(parsed_xml.recurse().getElementsByClass(repeat.DaCapoAlFine))) == 1

    mf = midi.MidiFile()
    mf.open(str(mid_path))
    mf.read()
    mf.close()
    midi_stream = midi.translate.midiFileToStream(mf)
    midi_notes = list(midi_stream.recurse().notes)
    assert [n.nameWithOctave for n in midi_notes] == ["C4", "C4", "D4", "E4", "C4", "D4"]
    assert round(float(midi_stream.highestTime), 6) == ir["audio_ir"]["total_beats"] == 24.0


def test_bug04_imp03_drum_duration_staccato_and_deterministic_seed(tmp_path):
    import numpy as np
    from audio_backend import render_audio_from_ir, SAMPLE_RATE

    src = wrap_dsl(
        "track D (instrument = drum) {\n"
        "  | CRASH:4! R:4 R:2 |\n"
        "}"
    )
    # At 120 BPM, CRASH:4! lasts 0.25s (11,025 samples), so audio after 0.3s must be silent
    ir = compile_dsl_to_ir(src)
    ir_path = tmp_path / "drum_ir.json"
    wav1 = tmp_path / "drum1.wav"
    wav2 = tmp_path / "drum2.wav"
    ir_path.write_text(json.dumps(ir), encoding="utf-8")

    render_audio_from_ir(str(ir_path), output_wav=str(wav1), play=False, seed=123)
    render_audio_from_ir(str(ir_path), output_wav=str(wav2), play=False, seed=123)

    with wave.open(str(wav1), "rb") as wf1, wave.open(str(wav2), "rb") as wf2:
        raw1 = wf1.readframes(wf1.getnframes())
        raw2 = wf2.readframes(wf2.getnframes())
        assert raw1 == raw2
        samples = np.frombuffer(raw1, dtype=np.int16)

    assert np.any(samples[: int(SAMPLE_RATE * 0.24)] != 0)
    assert np.all(samples[int(SAMPLE_RATE * 0.26) :] == 0)


import subprocess
import sys


def test_bug14_frontend_phases_run_without_backend_libraries(tmp_path):
    dsl_file = tmp_path / "sample.dsl"
    dsl_file.write_text(
        wrap_dsl("track P (instrument = piano) { | C4:1 | }"),
        encoding="utf-8",
    )

    # Verify lex, parse, sema, and ir phases in a subprocess with numpy and music21 imports blocked
    blocker = (
        "import builtins, sys; "
        "orig = builtins.__import__; "
        "builtins.__import__ = lambda name, *a, **kw: (_ for _ in ()).throw(ModuleNotFoundError(name)) "
        "if name.split('.')[0] in ('numpy', 'music21') else orig(name, *a, **kw); "
        "from main import main; main()"
    )

    for phase in ("lex", "parse", "sema", "ir"):
        res = subprocess.run(
            [sys.executable, "-c", blocker, "--phase", phase, str(dsl_file)],
            capture_output=True,
            text=True,
        )
        assert res.returncode == 0, f"Phase {phase} failed: {res.stderr}"


import re
from pathlib import Path


def test_all_documented_error_codes_are_reachable_and_format_matches():
    errors_md = Path("docs/errors.md").read_text(encoding="utf-8")
    # Extract only DSL error codes (LEX/PAR/SEM), as ENV001 is an environment error
    doc_codes = set(re.findall(r"\|\s*`((?:LEX|PAR|SEM)\d{3})`\s*\|", errors_md))

    error_files = sorted(Path("examples/errors").glob("*.dsl"))
    tested_codes = set()

    for dsl_file in error_files:
        expected_code = dsl_file.name.split("_", 1)[0]
        tested_codes.add(expected_code)

        res = subprocess.run(
            [sys.executable, "main.py", "--phase", "ir", str(dsl_file)],
            capture_output=True,
            text=True,
        )
        assert res.returncode == 2, f"{dsl_file.name}: expected exit 2, got {res.returncode}"
        assert res.stdout == "", f"{dsl_file.name}: unexpected stdout {res.stdout!r}"
        lines = res.stderr.strip().splitlines()
        assert len(lines) == 1, f"{dsl_file.name}: error output must be a single line"
        assert f": error [{expected_code}]: " in lines[0]

    assert doc_codes == tested_codes, (
        f"Mismatch between docs/errors.md and examples/errors/: "
        f"missing_tests={doc_codes - tested_codes}, undocumented={tested_codes - doc_codes}"
    )


def test_cli_phase_isolation_and_edge_files(tmp_path):
    # 1) Path containing spaces + valid input -> Exit Code 0
    spaced_dir = tmp_path / "dir with space"
    spaced_dir.mkdir()
    good_file = spaced_dir / "valid song.src"
    good_file.write_text(wrap_dsl("track P (instrument = piano) { | C4:1 | }"), encoding="utf-8")

    res_ok = subprocess.run(
        [sys.executable, "main.py", "--phase", "ir", str(good_file)],
        capture_output=True,
        text=True,
    )
    assert res_ok.returncode == 0
    assert res_ok.stderr == ""

    # 2) Input with semantic error passes lex and parse (0) and is rejected at sema (2)
    sem_err_file = spaced_dir / "bad_sem.src"
    sem_err_file.write_text(wrap_dsl("track P (instrument = piano) { | R:1! | }"), encoding="utf-8")

    assert subprocess.run([sys.executable, "main.py", "--phase", "lex", str(sem_err_file)]).returncode == 0
    assert subprocess.run([sys.executable, "main.py", "--phase", "parse", str(sem_err_file)]).returncode == 0
    assert subprocess.run([sys.executable, "main.py", "--phase", "sema", str(sem_err_file)]).returncode == 2

    # 3) Empty file and binary garbage file -> Exit Code 2 without Python Traceback
    empty_file = spaced_dir / "empty.src"
    empty_file.write_text("", encoding="utf-8")
    garbage_file = spaced_dir / "garbage.src"
    garbage_file.write_bytes(b"\xff\xfe\x00\x81\x99garbage")

    for bad in (empty_file, garbage_file):
        res_bad = subprocess.run(
            [sys.executable, "main.py", "--phase", "ir", str(bad)],
            capture_output=True,
            text=True,
        )
        assert res_bad.returncode == 2
        assert "Traceback" not in res_bad.stderr
