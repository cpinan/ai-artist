# 3D art bible: required sections
Add to (or replace the pixel sections of) `art/ART_BIBLE.md` before building a 3D pack.

1. Look: style words, mood, not-list, target-look image.
2. Originality rule (no named games, studios, characters).
3. Scale and units: 1 unit = 1 m, character height, up axis (Y up or Z up), forward axis, pivot (feet).
4. Budgets per class: tris (hero / enemy / prop / environment), materials per mesh, texture size
   (power of two), atlas or per-asset textures.
5. Topology: quads/tris, no n-gons, clean normals, no non-manifold, no hidden faces, LOD rule.
6. Palette and materials: hex palette, flat/PBR/toon, roughness range, emissive rule, vertex colour rule.
7. Rig and animation: skeleton naming, root bone, A or T pose, fps, clip names (`idle`, `walk`, `run`, `attack`, `hit`, `death`), loop rules.
8. Camera and lighting for review: turntable angles, neutral light, background colour.
9. Readability: silhouette test at game camera distance, colour-blind rule.
10. Delivery: format (glb), file naming `<key>.glb`, textures `<key>_<map>.png`, no embedded text/logos,
    one asset per file, collision/pivot empties named.
11. Acceptance checklist per asset (budget, scale, pivot, naming, silhouette, provenance).
12. Changes log.

3D asset prompt fields: key, class, tri budget, height in m, pivot, texture size, pose, animation clips.
3D anchor = one hero asset per family, reviewed as a turntable (front, side, back, 3/4) before variants.
3D edit prompt: "Same model, same scale, same materials, same pivot. Change only: [part]. Keep everything else identical."
