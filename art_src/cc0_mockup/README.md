# Official `char_ranger`: CC0 Quaternius ranger

Caleb approved v3 (commit `00e3d71`) as the game's ranger. It is exported as
`assets/models/char_ranger.glb` (row in `docs/asset-manifest.md`, status `READY_FOR_INTEGRATION`).
The official dog (`char_dog.glb`, approved v4) is documented in `dog/README.md`.

The earlier procedural/code-built ranger is archived at `art_src/blend/char_ranger_codebuilt.blend`
and `tools/blender/build_char_ranger_codebuilt.py` (previews: `../previews/preview_char_ranger_codebuilt.png`).

- Model: `assets/models/char_ranger.glb` · Source: `art_src/blend/char_ranger.blend`
- Build: `CC0_SRC=<packs dir> blender -b --factory-startup -P tools/blender/build_char_ranger.py`
  (third-party packs are not committed; download the free Standard versions from the URLs in `assets/LICENSES.md`)
- Credits: `CREDITS.md` and `assets/LICENSES.md` (Quaternius Modular Character Outfits – Fantasy, Universal Base Characters, Universal Animation Library; all CC0 1.0)
- Official 4-view: `../previews/preview_char_ranger.png`. Pose check: `../previews/posecheck_char_ranger.png`.
- Approval-trail renders in this folder: `lineup_candidates.png`, `sheet_v1.png`, `sheet_refined.png`, `sheet_v3.png`,
  `hero_char_ranger_cc0.png` (v3, brows restored; `_v1.png` / `_v2.png` = earlier), `compare_cc0_v1_vs_v2.png`,
  `compare_cc0_v2_vs_v3_face.png` (face close-up, brows off vs on), `preview_char_ranger_cc0_v1.png`,
  `compare_current_vs_cc0.png` (same lights as the archived code-built ranger, `current/`).

## Rig and clips (note for Trailblazer Dev)

The base's own 65-bone humanoid skeleton (Quaternius / UE-style names) is kept, plus `pack` (child of `spine_03`)
and `lantern_socket` (child of `pelvis`): **67 bones**. This breaks the locked 10–12-bone ranger contract in
`docs/design-spec.md`; it was kept on purpose rather than flattening a good rig. Mapping to our 10-bone spec:

| Spec bone | glb bone |
|---|---|
| root | root |
| pelvis | pelvis |
| spine | spine_01 / spine_02 / spine_03 |
| head | Head (neck_01 in between) |
| arm_l / arm_r | clavicle_ / upperarm_ / lowerarm_ / hand_ (+ finger bones) `_l` / `_r` |
| leg_l / leg_r | thigh_ / calf_ / foot_ / ball_ `_l` / `_r` |
| pack | pack |
| lantern_socket | lantern_socket |

- **Clips present** (24 fps):
  - `idle` — UAL Idle_Loop, 60f / 2.5 s, loop. Unchanged.
  - `walk` — UAL Walk_Loop re-timed to 23f / 0.958 s, in place, loop, ~1.05 m/s at 1.0×. The stride was not lengthened: the source walk already uses nearly the full thigh+calf length at toe-off, and stretching the plant hyperextended the knees. Cadence is about 125 steps/min (was 90).
  - `walk_chilled` — derived from the re-timed walk, 31f / 1.292 s, in place, loop, ~0.79 m/s at 1.0×. Same stride, hunched forward (spine / neck / head) so it reads as walking into cold or wind. Smaller lantern/pack swing than `walk`.
  - `work_swing` — UAL Sword_Attack, 48f / 2.0 s, one-shot. Slowed to 2 s and the lunge damped 28% toward idle so it is a calm, grounded tool/axe chop rather than a fencing attack. Starts and ends near a standing pose.
  - `whistle` — hand-keyed from idle (UAL has no whistle clip), 48f / 2.0 s, one-shot. The left hand (away from the right-hip lantern) rises to the mouth under the hood brim, holds, and returns. Starts and ends on idle frame 0.
  - `rest_sit` — UAL Sitting_Idle_Loop, 40f / 1.667 s, loop. A log/stump-height sit (pelvis ~0.37 m), not a cross-legged ground sit, so the pack stays off the ground. Gentle lantern swing.
- Set loop mode = Linear on `idle`, `walk`, `walk_chilled` and `rest_sit`. Play `work_swing` and `whistle` once; they return near idle for blending.
- Pose-check (a few frames per clip): `../previews/posecheck_char_ranger_clips.png`. Ground-speed table and walk side sheet: `../clip_speeds/SPEEDS.md`, `../clip_speeds/ranger_walk_side.png`.
- **Rest pose** is the base's T-pose (arms outstretched), so the rest-pose bounding box is **1.389 × 0.527 × 1.500 m**. Play `idle` on import rather than leaving the bind/RESET pose on screen. In-game idle is narrower than 1.389 m.
- **Facing:** +Y in Blender = **−Z in Godot**, matching `RangerController`.
- **Lantern:** a separate rigid, skinless mesh named `lantern`, child of the `lantern_socket` joint (itself a child of `pelvis`). Parent the `#FFB35C` OmniLight3D to `lantern` or `lantern_socket` — do not skin a light to the body mesh. The socket already has a little swing in `idle` and `walk`.
- **Import tips:** override surfaces with `matte_world` / `matte_iron` / `matte_flame`; set *Embedded Image Handling* to *Discard All Textures* (or Embed) so the embedded `master_palette` is not extracted as a duplicate PNG. Do not retarget with `SkeletonProfileHumanoid`. Scene roots are the skinned mesh `char_ranger` and the armature `char_ranger_rig`. 37,510 triangles total (body 35,402 + lantern 2,108).

## Refinements after review (v2 + v3 brows)
- Hood + shoulder cape recoloured Oiled Linen `#C8B99B`; coat is Timber `#5C4A3B` (a cream coat merged with a linen hood, and a
  terracotta hood merged with the skin/bedroll swatch; try `CC0_HOOD=terracotta CC0_COAT=linen`). Pops against Mossy Sage and Cool Slate at -30°/16 m.
- Bedroll is chunkier (r 6.6 cm, terracotta, coarse spiral). Shoulder straps, flap buckles and the belly strap are gone.
- Forearm/shin bracers and boot cuffs are clean, chunky bands (small rivet/buckle islands dropped). Coat trimmed to tunic length (no leg clipping in walk).
- Lantern is a separate rigid, skinless mesh `lantern` parented to the `lantern_socket` bone (moved to a belt hook at the hip). Host the `#FFB35C` OmniLight3D there.
- Hood brim lowered over the brow; facial detail reduced. Quaternius Superhero_Male eyebrows restored in v3 (Head-weighted, timber, sit ~3 cm under the brim).
- Weights audited: no hand/finger verts carry thigh/pelvis weight; no skin verts weighted to `lantern_socket`.
- Tris 49.8k → 37,510 total (body 35,402 + lantern 2,108), including the restored brows.
