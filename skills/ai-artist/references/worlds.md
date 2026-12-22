# Worlds

## Dungeons

The TinyKeep method: overlapping rooms are pushed apart, the largest become main rooms, Delaunay links them, a
minimum spanning tree keeps every room reachable, a few extra links add loops, and corridors switch on the small
rooms they cross.

    python3 scripts/dungeon.py --seed 7 --out dungeon_7       # writes .json, .txt and .png
    python3 scripts/dungeon.py --sweep 200                    # checks 200 seeds

In a game, copy `godot/dungeon_generator.gd` into the project:

    var d := DungeonGenerator.generate(7)
    assert(DungeonGenerator.problems(d).is_empty())

`grid` holds 0 wall, 1 main room, 2 side room, 3 corridor. `start` and `exit` are set. The same seed gives a
different map in Python and in Godot, so preview with the one that ships.
After changing the settings, sweep a few hundred seeds before shipping.
Tiles to draw it with: library `2d/tiles`, `3d/dungeon`.

## Already inside Godot 4.7: do not install

Jolt physics, Recast navigation, meshoptimizer LODs, FastNoiseLite noise.

## Add only when the game needs it (ask first)

| Add-on | For | Limits |
|---|---|---|
| Terrain3D (MIT) | large sculpted 3D terrain | Android a bit experimental, web very experimental |
| Voxel Tools (MIT) | diggable or block worlds | Android and iOS listed, no web build |
| Effekseer for Godot 4 (MIT) | layered 3D effects | Android, iOS, web, desktop |

Checked December 2026. Look at each project's page again before installing.
Not useful with Godot: The Forge, ozz-animation and FastNoise2. They are C++ libraries for custom engines.
