# char_ranger_cc0: CC0-base ranger mockup (not integrated)

A separate mockup for Caleb to compare against the code-built `char_ranger`. It is **not** in
`docs/asset-manifest.md` and is not wired into any scene.

- Model: `assets/models/char_ranger_cc0.glb` · Source: `art_src/blend/char_ranger_cc0.blend`
- Build: `CC0_SRC=<packs dir> blender -b --factory-startup -P tools/blender/build_char_ranger_cc0.py`
  (third-party packs are not committed; download the free Standard versions from the URLs in `assets/LICENSES.md`)
- Renders: `lineup_candidates.png` (bases at 1.5 m), `sheet_v1.png` (first mockup) and `sheet_refined.png` (after review refinements),
  `../previews/preview_char_ranger_cc0.png` (4-view sheet), `hero_char_ranger_cc0.png` (v3, brows restored; `_v1.png` / `_v2.png` = earlier), `compare_cc0_v1_vs_v2.png`, `compare_cc0_v2_vs_v3_face.png` (face close-up, brows off vs on), `preview_char_ranger_cc0_v1.png`,
  `compare_current_vs_cc0.png` (same lights, cameras, idle frame as the current ranger, `current/`).

## Rig and clips (note for Trailblazer Dev)
The base's own 65-bone humanoid skeleton (Quaternius / UE-style names) is kept, plus `pack` (child of `spine_03`)
and `lantern_socket` (child of `pelvis`): **67 bones**. This breaks the locked 10–12-bone ranger contract in
`docs/design-spec.md`; it was kept on purpose rather than flattening a good rig. Mapping to our 10-bone spec:

| Spec bone | cc0 bone |
|---|---|
| root | root |
| pelvis | pelvis |
| spine | spine_01 / spine_02 / spine_03 |
| head | Head (neck_01 in between) |
| arm_l / arm_r | clavicle_ / upperarm_ / lowerarm_ / hand_ (+ finger bones) `_l` / `_r` |
| leg_l / leg_r | thigh_ / calf_ / foot_ / ball_ `_l` / `_r` |
| pack | pack |
| lantern_socket | lantern_socket |

Clips: `idle` (Quaternius UAL Idle_Loop, 2.5 s) and `walk` (UAL Walk_Loop, 1.333 s, in place), both loop;
set loop mode = Linear in Godot. Rest pose is the base's T-pose (so the rest-pose bounding box is 1.39 m wide).

## Refinements after review (v2)
- Hood + shoulder cape recoloured Oiled Linen `#C8B99B`; coat is Timber `#5C4A3B` (a cream coat merged with a linen hood, and a
  terracotta hood merged with the skin/bedroll swatch; try `CC0_HOOD=terracotta CC0_COAT=linen`). Pops against Mossy Sage and Cool Slate at -30°/16 m.
- Bedroll is chunkier (r 6.6 cm, terracotta, coarse spiral). Shoulder straps, flap buckles and the belly strap are gone.
- Forearm/shin bracers and boot cuffs are clean, chunky bands (small rivet/buckle islands dropped). Coat trimmed to tunic length (no leg clipping in walk).
- Lantern is a separate rigid, skinless mesh `lantern` parented to the `lantern_socket` bone (moved to a belt hook at the hip). Host the `#FFB35C` OmniLight3D there.
- Hood brim lowered over the brow; facial detail reduced. Quaternius Superhero_Male eyebrows restored in v3 (Head-weighted, timber, sit ~3 cm under the brim).
- Weights audited: no hand/finger verts carry thigh/pelvis weight; no skin verts weighted to `lantern_socket`.
- Tris 49.8k → 36.5k total (body 34.4k + lantern 2.1k).
