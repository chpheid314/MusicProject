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
    # 첫 번째 반복의 D4(인덱스 1)는 반복 시작으로 점프해 ff(115)를 타깃으로 삼지 않고
    # p(45)에서 한 단계 위인 mp(60)까지만 크레셴도해야 함
    assert events[1]["velocity"] == 60

import json
import wave
import numpy as np
from music21 import converter, dynamics, midi, repeat
from score_backend import render_score_from_ir
from audio_backend import render_audio_from_ir, SAMPLE_RATE


def test_bug01_02_05_score_backend_musicxml_pitch_and_hairpins(tmp_path):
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
    # 표준 기보 관례(D.C. 이후 repeat 미반복) 및 unroll_playback_notes() 기준:
    # C4(반복1) -> C4(반복2) -> D4(fine) -> E4(dc) -> C4(1회) -> D4(fine 종료) = 총 6마디(24박)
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
    src = wrap_dsl(
        "track D (instrument = drum) {\n"
        "  | CRASH:4! R:4 R:2 |\n"
        "}"
    )
    # BPM 120에서 CRASH:4!의 지속 시간은 0.25초(11,025샘플)이므로 0.3초 이후에는 무음이어야 함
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

    # numpy와 music21 로딩을 차단한 하위 프로세스에서 lex, parse, sema, ir 단계 실행 검증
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