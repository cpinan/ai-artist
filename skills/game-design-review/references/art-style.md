# Art style consistency

## Identify the style
Pixel, vector, hand-drawn, doodle, cut-out, flat, geometric, minimalist, monochrome, cel-shaded, pre-rendered 3D, low-poly/3D. Mixes are fine when deliberate. [S gamemaker]
The style must serve mechanics, characters, story and theme. Flag where it costs any of them. [S gamemaker]

## Style guide check (ask for it; if none, derive one and include it) [S egmatic]
Exact palette values; outline rule (thick, thin, none); one shading model (flat, cel, soft); scale relationships; detail density per depth plane.

## Every style
- [H] One light direction across sprites, tiles and UI icons.
- [H] Outline weight and colour equal across assets of the same layer.
- [H] No asset visibly from another pack: compare saturation, edge softness, texel density side by side.
- [H] Placeholder art, default engine fonts and default buttons are Major findings.

## Per style [H]
- **Pixel:** one pixel size everywhere (no mixed densities), integer scaling, nearest filtering, no smooth rotation or sub-pixel blur, limited palette.
- **Vector / flat / geometric:** consistent corner radius and stroke; gradients only if used everywhere; contrast carries depth since texture does not.
- **Hand-drawn / doodle:** consistent line wobble and brush; frame rate of animation consistent; no crisp vector UI that clashes.
- **Cut-out / skeletal:** no gaps or overlaps at joints at extreme poses; layering correct.
- **Cel / low-poly 3D:** consistent ramp steps, texel density, poly density; silhouettes read at gameplay distance.
- **Pre-rendered 3D:** same camera angle and lighting rig for all renders.
- **Monochrome / minimalist:** interactive vs decor separable by value, shape or motion alone.
