# 🎄 Xmas Village — « Noël des Deux Mondes »

Design for a magical, animated tabletop Christmas village: a **French quarter**, a **Brazilian
quarter**, and a central **nativity grotto (crèche)**, all orchestrated by a **Raspberry Pi 5**
(shows, music) and an **Arduino Mega 2560** (lights, motors, servos in real time).

Everything is dimensioned in millimetres. The 3D model in `model/` is built to these exact
dimensions (scale 1:1 in mm, figures ≈ 1:24 scale).

---

## 1. Concept

A village that travels from Provence to the Brazilian coast in a single evening:

- **Idle (night mode):** only the tree star and the grotto glow softly; a music box plays a
  slow Provençal lullaby.
- **Visitor mode:** a PIR sensor detects a guest → lights ramp up, the carousel starts, the
  star above the crèche rises, and *Jingle Bells* plays on a music box.
- **Finale « Minuit »:** full show — fireworks on the LEDs, every moving part at once, French
  and Brazilian music back to back.

Two cultures, one village, one night.

## 2. Site plan (base board 1200 × 800 × 20 mm)

```
        France (ouest)            Place centrale             Brésil (este)
   ┌─────────────────┐  ┌────────────────────┐  ┌──────────────────┐
   │ 3 chalets alpins│  │                    │  │ Colline Cristo   │
   │ Tour Eiffel     │  │   CRÈCHE / GROTTO  │  │ Redentor (colline)│
   │ (sparkling)     │  │   star riser ↑     │  │ Casa tropical    │
   │ Stand vin chaud │  │   santons, anges   │  │ palmeiras, tucano │
   │ Papanoël cottage│  │                    │  │ samba stage      │
   └──────┬──────────┘  │  SAPIN + carrousel │  └────────┬─────────┘
          └─────────────┤  fontaine          │───────────┘
                        │  pont + ruisseau   │
                        └────────────────────┘
```

| Zone | Position (x, y origin = front-left corner) | Footprint |
|---|---|---|
| Base board | (0, 0) | 1200 × 800 mm, 20 mm plywood |
| French quarter | x 40–360, y 80–720 | 3 chalets, Eiffel tower, vin-chaud stand |
| Central square | x 400–800, y 60–740 | crèche grotto (raised 60 mm), sapin, carousel, fountain, bridge |
| Brazilian quarter | x 840–1160, y 80–720 | Cristo Redentor hill, tropical house, palms, samba stage |
| Stream | y ≈ 40, along full width | 60 mm wide, blue resin; drawbridge at x ≈ 600 |

Moving parts (all driven by the Arduino, see §5):

| # | Part | Motion | Actuator |
|---|---|---|---|
| M1 | Carrousel rotor | continuous rotation, speed set by show | DC motor 6 V + TB6612 |
| M2 | Étoile de la crèche (star riser) | rises 120 mm and spins when show starts | SG90 servo + threaded rod |
| M3 | Ange (angel) above grotto | slow rotation | SG90 servo |
| M4 | Berceau (cradle) next to Mary | rocking ±20° | SG90 servo |
| M5 | Porte du pont (drawbridge) | lowers for the finale | SG90 servo |
| M6 | Tucano (toucan) beak | open/close chatter | SG90 servo |
| M7 | Santon Berger (shepherd) | walks 200 mm back and forth | SG90 servo + rack |

## 3. The nativity scene (crèche de Noël)

Central, raised on a rocky grotto (60 mm) so it reads from every seat — the heart of the village.

- **Stable** with wooden roof, warm 2700 K LED inside (glow-only, no animation).
- **Figures (≈ 75 mm, 1:24):** Marie (blue robe), Joseph (brown), enfant Jesus in the manger
  (gold emissive), bœuf and âne, 3 Rois mages with gifts, un ange with wings on M3.
- **Santons de Provence:** 4 traditional Provençal figurines around the grotto — a shepherd
  (M7), a sandal maker, a fennel seller, a singer. Santons are the French crèche tradition,
  so the nativity scene doubles as the French reference.
- **Étoile filante (M2):** a star on a vertical rod; at show time it rises above the grotto,
  spins, and the LED crown around it chases gold.
- **Music:** slow music-box lullaby; the crèche is the only zone audible in night mode.

## 4. France & Brazil references

### France 🇫🇷 (west quarter)

| Element | Reference |
|---|---|
| 3 chalets with steep slate roofs, flower boxes | Alpine/French village houses |
| Tour Eiffel, 600 mm, sparkling white LEDs | Paris; the classic Christmas-market sparkle |
| Stand **Vin Chaud** with copper pot + mugs | French Christmas markets |
| Maison du **Papanoël** (red cottage, green shutters) | French Father Christmas |
| Santons & crèche provençale | Provence nativity tradition |
| Music-box lullaby + *Il est né, le divin Enfant* / *Minuit chrétiens* to be added as recordings | Traditional French noëls (trad. / Adolphe Adam, 1847 — public domain) |

### Brazil 🇧🇷 (east quarter)

| Element | Reference |
|---|---|
| Colline with **Cristo Redentor**, floodlit green/gold | Rio de Janeiro; Christmas in Brazil is high summer |
| **Casa tropical** — bright tiles, hammock, flip-flops on the porch | Brazilian summer Christmas |
| 3 palmeiras + **tucano** with animated beak (M6) | Atlantic forest |
| Scene de **samba** (surdo drum + 2 musicians) | Brazilian Christmas parties |
| **Casa do Papai Noel** with sunglasses & beach shirt | Brazilian Papai Noel, beach edition |
| Bandeirinhas (flag bunting) in green/yellow/blue LEDs | Brazilian flag colors |
| Music: Brazilian serenade + *Noite de Paz* (Portuguese *Oh Holy Night*, mel. Adolphe Adam — public domain) | Traditional |

## 5. Hardware architecture

```
                 230 V mains
                     │  IEC inlet + fuse + switch
              5 V / 10 A supply ────────┬──► WS2812B strips (power injection @ 3 points)
                                        ├──► Servos SG90 (external 5 V, common GND)
                                        └──► Arduino Mega 5V pin (via buck, optional)

 Raspberry Pi 5 (8 GB)                         Arduino Mega 2560
 ├── audio: aplay / USB speaker               ├── 3× WS2812B strips: D6, D13, D12 (600 LED max)
 ├── show sequencer (Python)                  ├── 6× SG90 servos: D10 D11 D7 D8 D14 D15 (ext. 5 V)
 ├── PIR guest detection (GPIO 17)            ├── carousel DC motor: D3 (PWM → TB6612)
 ├── optional cam/voice HAT                   ├── PIR echo input: D2 (or Pi only)
 └── USB serial 115200 baud ─────────────────►│ lid reed switch: D4
     "SHOW 1" … "MOTOR 200" …                └── 5 V logic shared GND with supplies
```

**Why two controllers:** the Pi handles complex audio and show logic but has no hard real-time
PWM; the Arduino runs the animation loops (`millis()`-based, non-blocking) while the Pi just
triggers a show number. If you want to simplify: an **Arduino Uno + DFPlayer Mini** can run the
whole village alone (lights + servos + MP3 triggers), at the cost of show sequencing.

### BOM (indicative prices)

| Qty | Item | Est. price |
|---|---|---|
| 1 | Raspberry Pi 5 8 GB + PSU + microSD | 110 € |
| 1 | Arduino Mega 2560 (clone OK) | 12 € |
| 1 | WS2812B strip 5 m / 300 LED (cut into 3 zones) | 25 € |
| 6 | SG90 micro servos | 18 € |
| 1 | DC motor 6 V + TB6612 driver | 8 € |
| 1 | 5 V / 10 A supply + IEC inlet + fuse | 20 € |
| 1 | PIR sensor HC-SR501 | 3 € |
| 1 | USB speaker + audio cable | 10 € |
| 1 | Plywood 1200 × 800 × 20 mm + laser-cut MDF parts | 40 € |
| — | Figures, santons, LEDs wire, connectors | 60 € |
| | **Total** | **≈ 306 €** |

## 6. Serial protocol (Pi → Arduino)

Plain text lines at 115200 baud, newline terminated:

| Command | Effect |
|---|---|
| `SHOW <0-5>` | Run show preset (lights + motions + motor) |
| `MOTOR <0-255>` | Carousel motor PWM |
| `STAR <0-180>` | Star riser servo angle |
| `BEAK <0-180>` | Toucan beak servo angle |
| `BRIDGE <0-180>` | Drawbridge servo angle |
| `BRIGHT <0-255>` | Global LED brightness |
| `PING` | Arduino answers `OK` |

Show presets (Arduino side): `0 NIGHT`, `1 FRANCE`, `2 BRASIL`, `3 GUEST`, `4 FINALE`, `5 TEST`.
The Pi maps shows to audio + Arduino commands in `firmware/raspberry_pi/village_controller.py`.

## 7. Sound

All audio is synthesized by `audio/generate_audio.py` (music-box synthesis, no samples, no
licensing issues):

| File | Content |
|---|---|
| `musicbox_provencal.wav` | Original Provençal music-box lullaby (FR idle) |
| `musicbox_brasil.wav` | Original Brazilian serenade with samba bass (BR idle) |
| `jingle_bells_musicbox.wav` | *Jingle Bells* chorus (public domain, 1857) |
| `sfx_sleigh_bells.wav` | Sleigh bell burst |
| `sfx_star_chime.wav` | Star-rise chime arpeggio |
| `sfx_samba.wav` | Samba percussion loop (surdo + agogô) |

To add the traditional carols, record or synthesize *Il est né, le divin Enfant*,
*Minuit chrétiens* and *Noite de Paz* (all public domain) into `audio/out/` and extend the show
table in the Pi controller.

## 8. 3D model

`model/build_village.py` generates the full village to the dimensions above:

- `model/xmas_village.glb` / `.obj` — full scene, **named nodes for every moving part**
  (`Carousel_Rotor`, `Star_Riser`, `Angel_Rotor`, `Cradle`, `Drawbridge`, `Toucan_Beak`,
  `Shepherd`) so it can be re-posed or animated in Blender.
- `model/preview.png` — rendered isometric preview.

Rebuild with: `python3 model/build_village.py` (needs `numpy`, `scipy`, `trimesh`, `matplotlib`;
the preview is a z-buffer software render, no OpenGL required).

## 9. Safety

- Mains enter only through a fused IEC inlet; 5 V distribution with injection points fused.
- Common ground between Arduino, servos and LED supply — never power 600 LEDs from the Mega.
- Switch off when unattended; keep electronics in a ventilated box under the base board.
