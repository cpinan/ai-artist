# Effects and materials

## Pixel effects: pixelfx (MIT, `~/Skills/pixelfx`)

    cd ~/Skills/pixelfx
    node tools/list.mjs ice                       # find an effect by word
    node tools/render.mjs ice/frost-nova --sheet  # PNG sheet and JSON, written to records/
    node tools/render.mjs ice/frost-nova --sheet --opts '{"palette":["#0b1026","#3a6ea5","#e8f6ff"]}'

Pass the art bible's palette. Copy the result out of `records/` into the project.

Ready-made CC0 effect sheets are in the library under `2d/vfx`.
Engine-side particles (`GPUParticles2D/3D`) suit effects that must react to the game.
Effekseer is worth adding only for many layered 3D effects; see `worlds.md`.

## Textures

1. Library `3d/textures`: Poly Haven, 1k. `diff` is colour, `nor_gl` is the normal map in Godot's format, `arm` is
   occlusion, roughness and metal in red, green and blue: use it as Godot's ORM texture.
2. Procedural: Material Maker (MIT).

       mkdir -p out
       "/Applications/Material Maker.app/Contents/MacOS/Material Maker" --export-material \
           --target "Godot/Godot 4 Standard" -o out material.ptex

   It writes albedo, normal and ORM images and a `.tres`. The output folder must exist. The line
   `Cannot open user://export_targets` is harmless. Examples are in `Contents/MacOS/examples`.
