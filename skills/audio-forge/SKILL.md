---
name: audio-forge
description: "Game audio: SFX, UI sounds, music loops, ambience; synthesis, mastering, verify gate. Use when a game needs sound, or audio is too loud, too quiet or clicks at the loop."
---

# Audio Forge — game audio pipeline

Order: **event matrix → generate → master → verify → wire in engine**.
`<skill>` below is this skill's directory.

## 1. Event matrix first

Write `audio/audio_events.json` from the events the game actually has (read the code
or design doc). Do not invent dialogue, weapons or layers to fill categories.

```json
{"events": [
  {"id": "coin", "trigger": "coin collected", "priority": 2, "max_voices": 4,
   "cooldown_ms": 40, "variants": 3, "critical": false, "peak_db": -11,
   "recipe": [[0, 0.11, 83, 84, "fm", 0.62], [0.055, 0.1, 91, 91, "tri", 0.45]]},
  {"id": "enemy_windup", "trigger": "enemy starts attack", "priority": 9,
   "max_voices": 2, "cooldown_ms": 0, "variants": 1, "critical": true,
   "visual_cue": "enemy flashes", "peak_db": -9,
   "recipe": [[0, 0.21, 43, 51, "sq", 0.72]]}
]}
```

Recipe layer: `[start_s, duration_s, midi_from, midi_to, wave, amplitude]`,
wave = `tri` | `sq` | `fm` | `noise`.

Rules:
- A `critical` sound carries gameplay information, so it needs a `visual_cue`. The game
  must be fully playable muted.
- Sounds that repeat fast (hits, pickups, shots) get 3 variants and sit quieter
  (about -17 dB peak). Alerts about -9 dB. Everything else about -11 dB.
- `cooldown_ms` and `max_voices` stop stacking when many events fire in one frame.

## 2. Generate

First search the local CC0 library (1319 sounds): `${CLAUDE_SKILL_DIR}/../ai-artist/references/sounds.md`.

Ready-made recipes for 46 effects, 7 ambiences and 9 music moods, better than the plain waves below:
`make_sound.py --list` and `make_music.py --list`, examples in `${CLAUDE_SKILL_DIR}/../ai-artist/references/sounds.md`.

Procedural from the event matrix (free, deterministic, no licence questions):

```bash
uv run <skill>/scripts/gen_sfx.py audio/audio_events.json --out assets/audio --seed 104
```

Recorded/AI audio instead: ElevenLabs via `/threejs-audio-generator` (typed by the user; paid, key
in `ELEVENLABS_API_KEY`, works for any engine), or CC0 packs (Kenney, Freesound with
the CC0 filter). Record source and licence per file in `assets/audio/LICENSES.md`.

`uv run` installs numpy (BSD-3) in a throwaway env. Encoding needs `ffmpeg` and `oggenc`.

## 3. Master music and ambience

```bash
uv run <skill>/scripts/master_loop.py raw/mus_title.wav --out assets/audio
```

Applies one constant gain (keeps the loop seam and the mix), encodes OGG with
`LOOPSTART`/`LOOPEND` tags, records measurements in `loops.json`. Input must already be
a seamless loop: wrap note tails to the start when composing, or crossfade the end into
the start. `--stem` for additive layers that play on top of a base track.

## 4. Verify — required before done

```bash
uv run <skill>/scripts/verify_audio.py assets/audio --events audio/audio_events.json
```

Exit 0 only if all pass. Report its output. Gates:

| Asset | Gate |
|---|---|
| `sfx_*.wav` | 44.1 kHz, mono, 16-bit, under 1 s (`--max-sfx` to change), peak ≤ -1 dBTP |
| `mus_*.ogg`, `amb_*.ogg` | Vorbis 44.1 kHz stereo, -16 ±0.5 LUFS (not stems), ≤ -1 dBTP, loop seam step < 0.025, length matches `loops.json` |
| event matrix | every event has its files; every critical event has a visual cue |

A passing gate says levels and format are right, not that it sounds good. Ask the user
to listen.

## 5. Engine wiring (Godot 4)

- Buses: Master → Music, SFX, UI. Volume sliders per bus, saved in `user://`.
- SFX: small pool of `AudioStreamPlayer`, honour `cooldown_ms` / `max_voices`, random
  pitch 0.95-1.05.
- Music: enable Loop on the OGG import; crossfade tracks over about 1 s.
- Web export: audio starts only after a user gesture.
- Pause audio on focus loss and while an ad is showing.
