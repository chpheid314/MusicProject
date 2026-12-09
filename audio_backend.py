from __future__ import annotations
import json
import wave
from pathlib import Path
import numpy as np

SAMPLE_RATE = 44100


def _time_axis(duration: float) -> np.ndarray:
    num_samples = max(int(SAMPLE_RATE * duration), 0)
    return np.linspace(0, duration, num_samples, endpoint=False)


def _apply_short_fadeout(wave_data: np.ndarray, fade_sec: float = 0.005) -> np.ndarray:
    fade_len = min(int(SAMPLE_RATE * fade_sec), len(wave_data))
    if fade_len > 0:
        wave_data[-fade_len:] *= np.linspace(1.0, 0.0, fade_len)
    return wave_data


def midi_to_freq(midi_num: int) -> float:
    return 440.0 * (2.0 ** ((midi_num - 69) / 12.0))


def synth_note(frequency: float, duration: float, volume: float = 0.25) -> np.ndarray:
    t = _time_axis(duration)
    if len(t) == 0:
        return np.zeros(0, dtype=np.float32)

    wave_data = np.sin(2 * np.pi * frequency * t) + 0.3 * np.sin(2 * np.pi * (frequency * 2) * t)
    wave_data *= np.exp(-1.5 * t) * volume
    return _apply_short_fadeout(wave_data)


def synth_kick(
    duration: float = 0.3,
    volume: float = 0.6,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    t = _time_axis(duration)
    freq_sweep = 40 + 110 * np.exp(-25 * t)
    phase = 2 * np.pi * np.cumsum(freq_sweep) / SAMPLE_RATE
    return np.sin(phase) * np.exp(-12 * t) * volume


def synth_snare(
    duration: float = 0.25,
    volume: float = 0.4,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    generator = rng if rng is not None else np.random.default_rng()
    t = _time_axis(duration)
    tone = np.sin(2 * np.pi * 180 * t) * np.exp(-20 * t)
    noise = generator.uniform(-1, 1, len(t)) * np.exp(-15 * t)
    return (0.4 * tone + 0.6 * noise) * volume


def _synth_cymbal(
    duration: float,
    decay: float,
    volume: float,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    generator = rng if rng is not None else np.random.default_rng()
    t = _time_axis(duration)
    high_passed = np.diff(generator.uniform(-1, 1, len(t)), prepend=0)
    return high_passed * np.exp(-decay * t) * volume


def synth_hihat(
    duration: float = 0.08,
    volume: float = 0.2,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    return _synth_cymbal(duration, decay=60, volume=volume, rng=rng)


def synth_crash(
    duration: float = 1.2,
    volume: float = 0.35,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    return _synth_cymbal(duration, decay=3.5, volume=volume, rng=rng)


DRUM_SYNTHS = {
    36: (synth_kick, 0.6),
    38: (synth_snare, 0.4),
    42: (synth_hihat, 0.2),
    49: (synth_crash, 0.35),
}


def render_drum_wave(
    pitch: int,
    dur_sec: float,
    vel_scale: float,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Synthesize a drum hit with natural decay bounded by the event's IR duration."""
    entry = DRUM_SYNTHS.get(pitch)
    if entry is None:
        raise ValueError(f"Unsupported drum MIDI pitch: {pitch}")

    max_samples = max(int(SAMPLE_RATE * dur_sec), 0)
    if max_samples == 0:
        return np.zeros(0, dtype=np.float32)

    synth_fn, base_vol = entry
    natural_wave = synth_fn(volume=base_vol * vel_scale, rng=rng)
    if len(natural_wave) > max_samples:
        truncated = np.array(natural_wave[:max_samples], copy=True)
        return _apply_short_fadeout(truncated)
    return natural_wave


def add_to_timeline(buffer: np.ndarray, sound_wave: np.ndarray, start_sec: float) -> None:
    if start_sec < 0 or len(sound_wave) == 0:
        return
    start_idx = int(start_sec * SAMPLE_RATE)
    end_idx = min(start_idx + len(sound_wave), len(buffer))
    if start_idx < end_idx:
        buffer[start_idx:end_idx] += sound_wave[:end_idx - start_idx]


def _play_wav(wav_path: str) -> None:
    try:
        import pygame
    except ImportError:
        print("pygame is not installed; skipping audio playback.")
        return

    try:
        pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1)
        pygame.mixer.music.load(wav_path)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)
    except pygame.error as err:
        print(f"Audio device unavailable; skipping playback: {err}")
    finally:
        if pygame.mixer.get_init():
            pygame.mixer.quit()


def render_audio_from_ir(
    ir_path: str,
    output_wav: str = "output_song.wav",
    play: bool = True,
    seed: int | None = None,
) -> None:
    ir = json.loads(Path(ir_path).read_text(encoding="utf-8"))

    bpm = ir["metadata"]["bpm"]
    if bpm <= 0:
        raise ValueError(f"BPM must be greater than 0: {bpm}")

    rng = np.random.default_rng(seed)
    sec_per_beat = 60.0 / bpm
    audio_ir = ir.get("audio_ir", {})
    events = audio_ir.get("events", [])

    max_end_beat = max(
        (max(ev.get("start_beat", 0.0), 0.0) + max(ev.get("duration_beat", 0.0), 0.0) for ev in events),
        default=0.0,
    )
    total_beats = max(float(audio_ir.get("total_beats", 0.0)), max_end_beat, 0.0)
    tail_padding = 1.5 if events else 0.5
    master_buffer = np.zeros(int(SAMPLE_RATE * (total_beats * sec_per_beat + tail_padding)), dtype=np.float32)

    for ev in events:
        start_sec = ev["start_beat"] * sec_per_beat
        dur_sec = ev["duration_beat"] * sec_per_beat
        vel_scale = max(0.0, min(ev.get("velocity", 80) / 127.0, 1.0))

        for pitch in ev.get("pitches", []):
            if ev.get("is_drum"):
                wave_data = render_drum_wave(pitch, dur_sec, vel_scale, rng=rng)
                add_to_timeline(master_buffer, wave_data, start_sec)
            else:
                wave_data = synth_note(midi_to_freq(pitch), dur_sec, volume=0.3 * vel_scale)
                add_to_timeline(master_buffer, wave_data, start_sec)

    max_val = float(np.max(np.abs(master_buffer))) if len(master_buffer) > 0 else 0.0
    if max_val > 1.0:
        master_buffer = master_buffer / max_val * 0.9

    pcm_data = (master_buffer * 32767).astype(np.int16)
    with wave.open(output_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm_data.tobytes())
    print(f"Generated WAV: {output_wav}")

    if play:
        _play_wav(output_wav)


if __name__ == "__main__":
    import sys

    ir_file = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("output/airplane_ir.json")
    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)

    stem = ir_file.stem.removesuffix("_ir")
    render_audio_from_ir(str(ir_file), output_wav=str(out_dir / f"{stem}.wav"))