# Xmas-village — « Noël des Deux Mondes » 🎄🇫🇷🇧🇷

A magical, animated tabletop Christmas village: a **French quarter** (chalets, sparkling Eiffel
tower, vin-chaud stand, santons), a **Brazilian quarter** (Cristo Redentor hill, tropical house,
palms, toucan, samba stage) and a central **nativity crèche** with a rising star and rotating
angel — all managed by a **Raspberry Pi 5** (shows & music) and an **Arduino Mega 2560**
(LEDs, servos, carousel motor in real time).

![Village preview](model/preview.png)

## Contents

| Path | What |
|---|---|
| `docs/DESIGN.md` | Full design: site plan (1200 × 800 mm), movements, hardware & BOM, serial protocol, shows, safety |
| `model/` | Parametric 3D model: `xmas_village.glb` / `.obj` (named nodes for every moving part) + `preview.png` |
| `firmware/arduino/` | Mega 2560 sketch: 3× WS2812B strips, 6 servos, motor, PIR guest detection |
| `firmware/raspberry_pi/` | Show controller: plays the music, drives the Arduino over USB serial |
| `audio/` | Music-box synthesizer (original lullabies + *Jingle Bells*, public domain) and SFX |

## Quickstart

```bash
# 3D model (named moving nodes: Carousel_Rotor, Star_Riser, Angel_Rotor, ...)
pip install -r requirements.txt
python3 model/build_village.py          # -> model/xmas_village.glb, preview.png

# audio (WAVs are generated, not committed)
python3 audio/generate_audio.py         # -> audio/out/*.wav

# Arduino: open firmware/arduino/xmas_village with arduino-cli or the IDE
#   libraries: Adafruit NeoPixel, Servo
# Raspberry Pi show controller:
pip install -r firmware/raspberry_pi/requirements.txt
python3 firmware/raspberry_pi/village_controller.py --list-shows
python3 firmware/raspberry_pi/village_controller.py --show 3 --port /dev/ttyACM0
```

## Verification

- Arduino sketch compiles for `arduino:avr:mega` (12 332 B flash, 525 B RAM).
- Pi controller `--list-shows` runs; audio and model generators run end-to-end.
