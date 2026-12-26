#!/usr/bin/env python3
"""Xmas Village — music-box audio synthesizer.

Generates all WAV files in audio/out/ (mono, 22050 Hz, 16-bit):
  musicbox_provencal.wav   original Provençal lullaby (FR idle theme)
  musicbox_brasil.wav      original Brazilian serenade, samba bass (BR idle theme)
  jingle_bells_musicbox.wav  Jingle Bells chorus (public domain, S. C. Pierpont 1857,
                             simplified music-box arrangement)
  sfx_sleigh_bells.wav     sleigh bell burst
  sfx_star_chime.wav       rising chime for the star riser
  sfx_samba.wav            samba percussion loop (surdo, agogô, tamborim)

The two lullabies/serenades are original compositions written for this project.
No samples are used; everything is synthesized. Requires numpy.
"""

from pathlib import Path

import numpy as np
import wave

SR = 22050
OUT = Path(__file__).resolve().parent / "out"

NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def freq(name: str) -> float:
    """'C4', 'F#5', 'Bb3' -> frequency in Hz (A4 = 440)."""
    semis = NOTES[name[0]]
    i = 1
    while i < len(name) and name[i] in "#b":
        semis += 1 if name[i] == "#" else -1
        i += 1
    octave = int(name[i:])
    midi = (octave + 1) * 12 + semis
    return 440.0 * 2 ** ((midi - 69) / 12)


def music_box(f: float, dur: float, amp: float = 1.0) -> np.ndarray:
    """One plucked music-box note: inharmonic partials, exponential decay, soft attack."""
    ring = dur + 0.9
    t = np.arange(int(ring * SR)) / SR
    env = np.exp(-t * 2.6)
    attack = np.minimum(t / 0.004, 1.0)
    w = (
        np.sin(2 * np.pi * f * t) * env
        + 0.45 * np.sin(2 * np.pi * 2.0 * f * t) * np.exp(-t * 4.0)
        + 0.22 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 6.0)
        + 0.10 * np.sin(2 * np.pi * 4.2 * f * t) * np.exp(-t * 9.0)
    )
    return amp * w * attack


def bass_note(f: float, dur: float, amp: float = 0.5) -> np.ndarray:
    t = np.arange(int((dur + 0.3) * SR)) / SR
    env = np.exp(-t * 5.0) * np.minimum(t / 0.006, 1.0)
    return amp * np.sin(2 * np.pi * f * t) * env


def add(track: np.ndarray, sound: np.ndarray, at: float) -> None:
    start = int(at * SR)
    end = min(start + len(sound), len(track))
    if end > start:
        track[start:end] += sound[: end - start]


def reverb(track: np.ndarray, delay: float = 0.14, mix: float = 0.25) -> np.ndarray:
    d = int(delay * SR)
    wet = track.copy()
    wet[d:] += mix * track[:-d]
    wet[2 * d:] += mix * 0.5 * track[:- 2 * d]
    return wet


def finish(track: np.ndarray, path: Path, peak: float = 0.85) -> None:
    track = reverb(track)
    fade = int(0.6 * SR)
    track[-fade:] *= np.linspace(1, 0, fade)
    track = track / max(np.max(np.abs(track)), 1e-9) * peak
    pcm = (track * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"  {path.name}  ({len(track) / SR:.1f} s)")


def render_song(events: list[tuple[float, str, float]], path: Path, beat: float) -> None:
    """events = (start_beat, note, duration_beats)."""
    total = max(t + d for t, _, d in events) * beat + 1.5
    track = np.zeros(int(total * SR))
    for start, name, dur in events:
        add(track, music_box(freq(name), dur * beat, 0.8), start * beat)
    finish(track, path)


def provencal() -> None:
    """Original lullaby, C major, 3/4. Melody + arpeggiated accompaniment."""
    beat = 0.42
    melody = [  # (start_beat, note, dur_beats) — 8 bars of 3 beats
        (0, "G4", 1), (1, "E4", 1), (2, "G4", 1),
        (3, "A4", 2), (5, "E4", 1),
        (6, "F4", 1), (7, "A4", 1), (8, "C5", 1),
        (9, "B4", 3),
        (12, "C5", 1), (13, "G4", 1), (14, "E4", 1),
        (15, "A4", 2), (17, "C5", 1),
        (18, "D5", 1), (19, "B4", 1), (20, "G4", 1),
        (21, "C5", 3),
    ]
    chords = [  # one chord per bar: root + arpeggio tones
        (0, ["C3", "E3", "G3", "C4"]), (3, ["A2", "C3", "E3", "A3"]),
        (6, ["F2", "A2", "C3", "F3"]), (9, ["G2", "B2", "D3", "G3"]),
        (12, ["C3", "E3", "G3", "C4"]), (15, ["A2", "C3", "E3", "A3"]),
        (18, ["D3", "F3", "A3", "D4"]), (21, ["C3", "E3", "G3", "C4"]),
    ]
    events = list(melody)
    for bar, tones in chords:
        events.append((bar, tones[0], 3))  # bass on beat 1
        for k, name in enumerate(tones[1:]):
            events.append((bar + 0.5 + k * 0.75, name, 0.7))  # gentle arpeggio
    render_song(events, OUT / "musicbox_provencal.wav", beat)


def brasil() -> None:
    """Original serenade, G major, 4/4, with a samba bass pattern."""
    beat = 0.36
    melody = [
        (0, "D5", 1), (1, "B4", 1), (2, "G4", 2),
        (4, "E5", 1), (5, "B4", 1), (6, "G4", 2),
        (8, "C5", 1), (9, "E5", 1), (10, "G5", 2),
        (12, "F#5", 1), (13, "D5", 1), (14, "A4", 2),
        (16, "G5", 1), (17, "D5", 1), (18, "B4", 2),
        (20, "E5", 1), (21, "G5", 1), (22, "B5", 2),
        (24, "A5", 1), (25, "F#5", 1), (26, "D5", 2),
        (28, "G5", 4),
    ]
    roots = ["G2", "E2", "C3", "D3", "G2", "E2", "A2", "G2"]
    events = list(melody)
    for bar, root in enumerate(roots):
        b = bar * 4
        events.append((b, root, 1))                       # surdo 1
        events.append((b + 1.5, root, 0.5))               # samba pickup
        events.append((b + 2, freq_and_octave(root), 1))  # surdo 2, one octave up
        events.append((b + 3.5, root, 0.5))
    render_song(events, OUT / "musicbox_brasil.wav", beat)


def freq_and_octave(name: str) -> str:
    return name[0] + name[1:-1] + str(int(name[-1]) + 1)


def jingle_bells() -> None:
    """Jingle Bells chorus (public domain), simplified music-box arrangement."""
    beat = 0.30
    seq = "E4:1 E4:1 E4:2 E4:1 E4:1 E4:2 E4:1 G4:1 C4:1.5 D4:0.5 E4:3 " \
          "F4:1 F4:1 F4:2 F4:1 F4:1 F4:1 E4:1 E4:2 D4:1 D4:1 E4:1 D4:1 G4:3"
    events = []
    t = 0.0
    for item in seq.split():
        name, dur = item.split(":")
        d = float(dur)
        events.append((t, name, d))
        t += d
    events.append((t, "C4", 4))  # final tonic
    render_song(events, OUT / "jingle_bells_musicbox.wav", beat)


def sleigh_bells() -> None:
    rng = np.random.default_rng(7)
    track = np.zeros(int(3.0 * SR))
    for burst in range(6):
        at = burst * 0.45 + rng.uniform(0, 0.05)
        for _ in range(8):
            f = rng.uniform(1800, 4200)
            t = np.arange(int(0.12 * SR)) / SR
            ping = np.sin(2 * np.pi * f * t) * np.exp(-t * 40)
            add(track, 0.25 * ping, at + rng.uniform(0, 0.06))
        noise = rng.uniform(-1, 1, int(0.05 * SR))
        noise = np.diff(noise, prepend=0)  # brighten
        add(track, 0.15 * noise * np.exp(-np.arange(len(noise)) / SR * 60), at)
    finish(track, OUT / "sfx_sleigh_bells.wav")


def star_chime() -> None:
    track = np.zeros(int(4.5 * SR))
    for k, name in enumerate(["C5", "E5", "G5", "C6", "E6", "G6", "C7"]):
        add(track, music_box(freq(name), 1.2, 0.7), k * 0.13)
    t = np.arange(len(track)) / SR
    track += 0.05 * np.sin(2 * np.pi * 2093 * t) * np.exp(-t * 1.2)
    finish(track, OUT / "sfx_star_chime.wav")


def samba() -> None:
    """4-bar samba loop at 100 BPM: surdo, agogô, tamborim."""
    rng = np.random.default_rng(3)
    beat = 0.6
    track = np.zeros(int(4 * 2 * beat * SR))

    def surdo(f0: float, amp: float) -> np.ndarray:
        t = np.arange(int(0.35 * SR)) / SR
        phase = 2 * np.pi * (f0 * t - 20 * t * t)
        return amp * np.sin(phase) * np.exp(-t * 12)

    def agogo(f: float) -> np.ndarray:
        t = np.arange(int(0.08 * SR)) / SR
        return 0.3 * np.sin(2 * np.pi * f * t) * np.exp(-t * 50)

    for bar in range(4):
        b = bar * 2 * beat
        add(track, surdo(65, 0.9), b)
        add(track, surdo(90, 0.6), b + beat)
        add(track, agogo(1200), b + beat / 2)
        add(track, agogo(1800), b + beat * 1.5)
        for step in range(8):
            noise = rng.uniform(-1, 1, int(0.03 * SR))
            env = np.exp(-np.arange(len(noise)) / SR * 120)
            add(track, 0.12 * noise * env, b + step * beat / 4)
    finish(track, OUT / "sfx_samba.wav")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    provencal()
    brasil()
    jingle_bells()
    sleigh_bells()
    star_chime()
    samba()


if __name__ == "__main__":
    main()
