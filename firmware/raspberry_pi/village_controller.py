#!/usr/bin/env python3
"""Xmas Village — Raspberry Pi 5 show controller.

Plays the music-box WAVs and drives the Arduino Mega show state machine over
USB serial (115200 baud, text protocol — see docs/DESIGN.md §6).

Usage:
    python3 village_controller.py --list-shows
    python3 village_controller.py --show 3 --port /dev/ttyACM0
    python3 village_controller.py --loop            # idle: alternate FR/BR ambience

Audio playback uses the system `aplay` (ALSA); Arduino link uses `pyserial`.
Only needed when actually connected:  pip install pyserial
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parents[2] / "audio" / "out"


@dataclass
class Show:
    """One show = audio track + Arduino commands + duration."""

    number: int
    name: str
    audio: str | None
    arduino: list[str] = field(default_factory=list)
    duration_s: int = 0


SHOWS = [
    Show(0, "NIGHT", None, ["SHOW 0", "MOTOR 0", "BRIGHT 40"], 0),
    Show(
        1, "FRANCE", "musicbox_provencal.wav",
        ["SHOW 1", "MOTOR 120", "STAR 150", "BRIGHT 110"], 45,
    ),
    Show(
        2, "BRASIL", "musicbox_brasil.wav",
        ["SHOW 2", "MOTOR 160", "BRIGHT 110"], 45,
    ),
    Show(
        3, "GUEST", "jingle_bells_musicbox.wav",
        ["SHOW 3", "MOTOR 180", "STAR 170", "BRIDGE 90", "BRIGHT 140"], 30,
    ),
    Show(
        4, "FINALE", "sfx_star_chime.wav",
        ["SHOW 4", "MOTOR 255", "STAR 170", "BRIDGE 90", "BRIGHT 200"], 60,
    ),
    Show(5, "TEST", None, ["SHOW 5", "BRIGHT 255"], 10),
]


def play_wav(path: Path) -> subprocess.Popen | None:
    if not path.exists():
        print(f"  (audio missing: {path.name} — run audio/generate_audio.py)", file=sys.stderr)
        return None
    if shutil.which("aplay") is None:
        print("  (aplay not found — install alsa-utils)", file=sys.stderr)
        return None
    return subprocess.Popen(
        ["aplay", "-q", str(path)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


class ArduinoLink:
    def __init__(self, port: str | None):
        self.ser = None
        self.current_player: subprocess.Popen | None = None
        if port:
            import serial  # pyserial, only required on the bench

            self.ser = serial.Serial(port, 115200, timeout=1)
            time.sleep(2)  # Mega resets when the USB link opens
            print(self.ser.readline().decode(errors="replace").strip())

    def send(self, *commands: str) -> None:
        if self.ser is None:
            return
        for command in commands:
            self.ser.write((command + "\n").encode())
        print("  → Arduino:", " | ".join(commands))

    def start_listener(self) -> None:
        """The Mega emits 'SHOW n' lines when the PIR triggers GUEST/NIGHT:
        play the matching audio here (commands are not sent back)."""
        if self.ser is None:
            return
        import threading

        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self) -> None:
        while True:
            try:
                line = self.ser.readline().decode(errors="replace").strip()
            except Exception:
                return
            if not line.startswith("SHOW "):
                continue
            number = int(line.split()[1])
            show = SHOWS[number]
            print(f"  ← Arduino requested show {number}: {show.name}")
            if self.current_player:
                self.current_player.terminate()
            self.current_player = play_wav(AUDIO_DIR / show.audio) if show.audio else None

    def close(self) -> None:
        if self.ser:
            self.ser.close()


def run_show(show: Show, link: ArduinoLink) -> None:
    print(f"Show {show.number}: {show.name}")
    link.send(f"SHOW {show.number}", *show.arduino[1:])
    player = play_wav(AUDIO_DIR / show.audio) if show.audio else None
    if show.duration_s:
        time.sleep(show.duration_s)
    if player:
        player.wait()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--show", type=int, choices=[s.number for s in SHOWS])
    parser.add_argument("--port", help="serial port of the Arduino, e.g. /dev/ttyACM0")
    parser.add_argument("--list-shows", action="store_true")
    parser.add_argument("--loop", action="store_true", help="alternate FRANCE/BRASIL ambience")
    args = parser.parse_args()

    if args.list_shows:
        for s in SHOWS:
            print(f"  {s.number}  {s.name:<8} audio={s.audio or '-':<28} {s.duration_s}s")
        return 0

    link = ArduinoLink(args.port)
    link.start_listener()
    try:
        if args.loop:
            while True:
                run_show(SHOWS[1], link)
                run_show(SHOWS[2], link)
        elif args.show is not None:
            run_show(SHOWS[args.show], link)
        else:
            parser.print_help()
    except KeyboardInterrupt:
        pass
    finally:
        link.send("SHOW 0", "MOTOR 0")
        link.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
