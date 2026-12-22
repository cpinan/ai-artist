# Sounds and music

The CC0 sound library is `~/Documents/ArtReferences/sounds/`: 1319 sounds in 12 packs. `LISTEN.html` plays them,
`SOUNDS.md` lists categories and sources.

Categories: `ui`, `footsteps`, `impacts`, `weapons`, `objects-actions`, `cards-dice`, `sci-fi-retro`, `whoosh-magic`,
`voice`, `jingles`, `music`.

## Order of work

1. List the events the game has, as in `~/.claude/skills/audio-forge/SKILL.md`, section 1.
2. Search the library for each event:

       python3 scripts/sounds.py find "door" --cat objects-actions

3. Claude cannot hear. Give the user 2 or 3 candidates per event and the `LISTEN.html` page, and let the user choose.
4. Copy the choice in, ready for the game. The licence line is added to `LICENSES.md` in the output folder:

       python3 scripts/sounds.py use FILE --as sfx_door --out assets/audio
       python3 scripts/sounds.py use FILE --as sfx_step_1 --out assets/audio --peak -17    # repeats fast
       python3 scripts/sounds.py use FILE --as mus_title --out assets/audio --loop

5. Nothing fits, or the user wants original sounds: make them, see below. `/threejs-audio-generator` (paid, typed by the
   user) is for speech and sounds that code cannot make.
6. Run audio-forge's `verify_audio.py` on the folder, then wire it into the engine as audio-forge describes.

`--loop` blends 20 ms of the end into the start and sets the loudness. It cannot fix a track that was not written to
loop, or one whose peaks are too high: `verify_audio.py` reports both. Choose another track then.

## Make sounds and music

`AF` is `~/.claude/skills/audio-forge/scripts`. Everything is computed, so there is no licence to track.

    uv run AF/make_sound.py --list                                   # 46 sounds, 7 ambiences
    uv run AF/make_sound.py jump coin hurt explosion --out assets/audio
    uv run AF/make_sound.py step_stone --variants 4 --out assets/audio   # for sounds that repeat
    uv run AF/make_sound.py laser --style 8bit --pitch -3 --length 1.4 --name boss_laser --out assets/audio
    uv run AF/make_sound.py rain --seconds 12 --out raw && uv run AF/master_loop.py raw/amb_rain.wav --out assets/audio
    uv run AF/make_music.py battle --seed 3 --out raw && uv run AF/master_loop.py raw/mus_battle.wav --out assets/audio
    uv run AF/verify_audio.py assets/audio --max-sfx 1.6

- Moods: adventure, battle, calm, dungeon, shop, title, retro, puzzle, horror. `--seed` gives another tune, `--bars 32` a
  longer one, `--stems` separate layers.
- Animals, speech and crowds sound poor from code: use the library.
- Claude cannot hear. Offer 3 seeds and let the user choose.

## Add sounds

    uv run scripts/library.py inbox      # shows every zip in ArtReferences/inbox with its licence text
    python3 scripts/sounds.py add ~/Documents/ArtReferences/inbox/pack.zip --id author-pack \
        --author "Name" --licence CC0 --source https://page

Without `--cat`, file names decide the category. Music packs need `--cat music`. Wrong categories are fixed in the
`rules` of `scripts/sound_sources.json`, then `python3 scripts/sounds.py index`. A GitHub pack goes in `packs` there,
pinned to a commit; `fetch` keeps it only if its licence file says CC0.

## Licence notes

- `wyzowl-sfx-kit` was made by code that an AI model wrote. Say so if a store asks about AI content.
- Mixkit sounds may be used in games, but its terms forbid bots, and sharing the files on their own. The user downloads
  them one at a time. Never put them in a public repo.
- OpenGameArt refuses AI agents: the user downloads there and reads the licence of each entry.
