# `char_dog_cc0`: CC0 dog companion mockup (not official yet)

A calm, sturdy herding/hound companion restyled from a CC0 Quaternius base, made the same way as the approved
ranger. It lives beside the existing code-built `char_dog.glb` (PR #1). **Nothing in the game uses it yet.** The asset
manifest is untouched, and there is no PR.

- Model: `assets/models/char_dog_cc0.glb` · Source: `art_src/blend/char_dog_cc0.blend`
- Build: `CC0_SRC=<packs dir> DOG_TAG=v3 blender -b --factory-startup -P tools/blender/build_char_dog_cc0.py`
  (expects `<packs dir>/polypizza/Husky.glb`; the third-party file is not committed, see `assets/LICENSES.md`).
  `-- --no-render` skips previews. The env knobs (`DOG_COAT`, `DOG_SCALE`, `DOG_EAR_FOLD`, `DOG_TAIL_DROP`, `DOG_LEG_W`,
  `DOG_SIT_DROP`, `DOG_SIT_PITCH`, `DOG_SCARF_T`, `DOG_SCARF_FLAT`) are documented at the top of the script.
- Old-vs-new renders: `blender -b --factory-startup -P tools/blender/dog_compare.py -- <glb> <outdir>`, then
  `python3 tools/blender/dog_compare_sheet.py ...`.
- Base: "Husky" from Quaternius' **Ultimate Animated Animal Pack** (CC0 1.0).
  Sources: https://quaternius.com/packs/ultimateanimatedanimals.html and https://poly.pizza/m/wcWiuEqwzq.
  License record: `../licenses/Quaternius_Ultimate_Animated_Animal_Pack_LICENSE.txt`.

## Numbers (v3 = exported)
- **12,348 triangles** (one skinned mesh; terracotta neckerchief included). The source was 1,920 tris, subdivided once.
- **Rest pose (standing): 0.280 W × 1.064 D × 0.727 H m** (Godot X × Z × Y). Withers about 0.5 m, so the head reaches
  about the ranger's belt. Origin at bottom-centre. Faces **−Z in Godot** (+Y in Blender), same as the ranger.
- Surfaces: `matte_world` (palette cells: Weathered Ash-Wood `#8C735B` coat, Linen `#C8B99B` muzzle, chest, belly
  and legs, Terracotta `#B86F58` neckerchief) and `matte_iron` (nose, eyes). Embedded `master_palette` uses Nearest
  filtering. Vertex-colour AO is baked in the rest pose. glTF validator: 0 errors, 0 warnings, 0 infos, 0 hints.

## Rig: 46 bones (spec asks for 9–11; the source quadruped rig is kept)
| Spec bone | glb bone(s) |
|---|---|
| root | `root` (new, at the ground origin, non-deforming; parent of `Body` and the four paw bones) |
| body | `Body` (centre) → `Back` (hips) → `Torso`, `Torso2`, `Torso3` (spine) |
| head | `Head` (`Neck1`–`Neck3` in between) |
| ear_l / ear_r | `Ear1.L`–`Ear4.L` / `Ear1.R`–`Ear4.R` (chains; `.L` is the dog's left, −X) |
| tail | `Tail1`–`Tail6` |
| leg_fl / leg_fr | `FrontShoulder` → `FrontUpperLeg` → `FrontLowerLeg` `.L/.R`; paw `IKFrontLeg` + toes `FF` `.L/.R` |
| leg_bl / leg_br | `BackShoulder` → `BackLeg` → `BackUpperLeg` → `BackLowerLeg` `.L/.R`; paw `IKBackLeg` + toes `FFB` `.L/.R` |

The paw bones come from the source's IK rig, so they are children of `root`, not of the leg chain. Every clip keys
them. If you add procedural foot placement, move the paw bones and re-solve the leg chain with IK. Pole-target helpers
were removed.

## Clips (24 fps, rest pose = standing)
| Clip | Frames / s | Loop | Built from |
|---|---|---|---|
| `idle_sit` | 72 / 3.0 s | yes | Hand-keyed. Rump lowered 0.27 m and the body pitched up 34° around the hips. Front paws planted, hind paws tucked forward, legs solved with IK and baked. Slow breathing, a look left and right, and a tail sweep on the ground. |
| `trot` | 24 / 1.0 s | yes, **in place** | Source `Walk` (a brisk diagonal-pair gait), resampled from 25 to 24 frames, plus a small tail sway. |
| `sniff_track` | 32 / 1.333 s | yes, **in place** | Source `Walk` slowed down, with the neck and head lowered toward the trail, a side-to-side sweep and quick sniff twitches. |
| `shake_dry` | 36 / 1.5 s | one-shot (starts and ends standing) | Source `Idle` legs. A roll wave travels from nose to tail at about 3 Hz, easing in and out, with ears flapping and the tail whipping. |
| `bark_alert` | 36 / 1.5 s | yes | Source `Idle` legs. Ears lifted, head level, tail raised, two short barks (head snap and chest recoil) at f10 and f22. |

Set loop mode = Linear on the looping clips. Play `idle_sit` (or `trot`) on spawn so the bind pose is never shown.

## Renders
- `compare_old_vs_cc0.png`: old code-built dog vs this one, using the same lights, cameras and rest pose (tiles in `old/`, `v3/`).
- `hero_char_dog_cc0_v3.png`: the dog sitting beside the official ranger, with the 1.5 m reference (`_v2` = previous pass).
- `../../previews/preview_char_dog_cc0.png`: pipeline 4-view sheet (exploration −30°, build −50°, close-up, rainy dusk).
- `sheet_v3.png`: front 3/4, side, front, top-down, face and game-cam views.
- `clip_poses_v3.png`: clip pose sheet.
- Iteration trail: `probe_v1.png` / `poses_v1.png` (first look), `sheet_v2.png` / `clip_poses_v2.png`, `compare_v2_vs_v3.png`.

## Refinement passes
- v1 → v2:
  - The neckerchief ring hooked the ears and floated off the neck. It was re-cast inside the neck.
  - Legs were thickened further (1.28 → 1.38×) for a sturdier stance.
  - `sniff_track` now gets the nose lower.
  - `bark_alert` no longer points the head at the sky ("howl" read). The head stays level.
- v2 → v3:
  - The neckerchief band is now flattened against the fur. v2 read as an inflatable ring from the front.
  - Tried tucking the ear tips inward; it produced horizontal "airplane" ears, so the v2 ear hang was kept.
  - The sniff head was lowered again and the hero shot reframed.

## Known issues
- 46 bones vs the 9–11 in the spec (kept on purpose, like the ranger's 67).
- The husky's long legs still read a little lean next to the old stocky dog.
- A small bump shows at the ear-fold root from straight in front.
- `trot` is the source walk, not a true trot with a suspension phase. Tune the ground speed by eye in Godot (start
  around 1.0–1.2 m/s).
- `shake_dry` keeps the feet planted, so the shoulders stretch slightly at the peak roll. It reads more subtly from
  the side than from the front or back.
- In `idle_sit` the hind legs are tucked forward and slightly splayed, and the tail lies flat, so it can clip into
  uneven ground.
- AO is baked in the standing pose.
- The neckerchief is skinned with nearest-surface weights. Extreme neck bends could make it touch the chest.
