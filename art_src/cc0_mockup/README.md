# char_ranger_cc0: CC0-base ranger mockup (not integrated)

A separate mockup for Caleb to compare against the code-built `char_ranger`. It is **not** in
`docs/asset-manifest.md` and is not wired into any scene.

- Model: `assets/models/char_ranger_cc0.glb` · Source: `art_src/blend/char_ranger_cc0.blend`
- Build: `CC0_SRC=<packs dir> blender -b --factory-startup -P tools/blender/build_char_ranger_cc0.py`
  (third-party packs are not committed; download the free Standard versions from the URLs in `assets/LICENSES.md`)
- Renders: `lineup_candidates.png` (bases at 1.5 m), `sheet_iter0/1/4.png` then `sheet_final.png` (iterations),
  `../previews/preview_char_ranger_cc0.png` (4-view sheet), `hero_char_ranger_cc0.png`,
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
