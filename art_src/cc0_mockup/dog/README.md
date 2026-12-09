# Official `char_dog`: CC0 Quaternius husky

Caleb approved v4 (commit `b615826`) as the game's dog. It is exported as
`assets/models/char_dog.glb` (row in `docs/asset-manifest.md`, status `READY_FOR_INTEGRATION`).

The earlier procedural/code-built dog is archived at `art_src/blend/char_dog_codebuilt.blend`
and `tools/blender/build_char_dog_codebuilt.py` (previews: `../previews/preview_char_dog_codebuilt.png`,
`../previews/posecheck_char_dog_codebuilt.png`).

- Model: `assets/models/char_dog.glb` · Source: `art_src/blend/char_dog.blend`
- Build: `CC0_SRC=<packs dir> blender -b --factory-startup -P tools/blender/build_char_dog.py`
  (expects `<packs dir>/polypizza/Husky.glb`; the third-party file is not committed, see `assets/LICENSES.md`).
  `-- --no-render` skips previews. The env knobs (`DOG_COAT`, `DOG_SCALE`, `DOG_EAR_LEN/W/THK/TH0/TH1/POW`,
  `DOG_TAIL_DROP`, `DOG_LEG_W`, `DOG_SIT_DROP`, `DOG_SIT_PITCH`, `DOG_SCARF_T`, `DOG_SCARF_FLAT`,
  `DOG_TROT_FRAMES`, `DOG_TROT_BOB`, `DOG_SHAKE_CYC`) are documented at the top of the script.
- Credits: `CREDITS.md` and `assets/LICENSES.md` (Quaternius Ultimate Animated Animal Pack – Husky; CC0 1.0)
- Official 4-view: `../previews/preview_char_dog.png`. Pose check: `../previews/posecheck_char_dog.png`.
- Approval-trail renders in this folder: `compare_old_vs_cc0.png`, `compare_v3_vs_v4.png`, `hero_char_dog_cc0_v4.png`
  (sitting beside the official ranger and the 1.5 m reference), `sheet_v4.png`, `clip_poses_v4.png`,
  `shake_views_v4.png`. Clip-speed pass: `clip_poses_clipfix.png`, `../../clip_speeds/SPEEDS.md`,
  `../../clip_speeds/dog_locomotion_side.png`. Earlier passes: `sheet_v2.png` / `clip_poses_v2.png` / `hero_char_dog_cc0_v2.png`,
  `sheet_v3.png` / `clip_poses_v3.png` / `hero_char_dog_cc0_v3.png`, `poses_v1.png`, `probe_v1.png`.
- Base: "Husky" from Quaternius' **Ultimate Animated Animal Pack** (CC0 1.0).
  Sources: https://quaternius.com/packs/ultimateanimatedanimals.html and https://poly.pizza/m/wcWiuEqwzq.
  License record: `../licenses/Quaternius_Ultimate_Animated_Animal_Pack_LICENSE.txt`.

## Numbers (v4 = official export)
- **12,348 triangles** (one skinned mesh; terracotta neckerchief included). The source was 1,920 tris, subdivided once.
- **Rest pose (standing): 0.283 W × 1.021 D × 0.725 H m** (Godot X × Z × Y). Withers about 0.5 m, so the head reaches
  about the ranger's belt. Origin at bottom-centre. Faces **−Z in Godot** (+Y in Blender), same as the ranger.
- Surfaces: `matte_world` (palette cells: Weathered Ash-Wood `#8C735B` coat, Linen `#C8B99B` muzzle, chest, belly
  and legs, Terracotta `#B86F58` neckerchief) and `matte_iron` (nose, eyes). Embedded `master_palette` uses Nearest
  filtering. Vertex-colour AO is baked in the rest pose. glTF validator: 0 errors, 0 warnings, 0 infos, 0 hints.

## Rig and clips (note for Trailblazer Dev)

The base's own quadruped skeleton is kept, plus a ground-level `root`: **46 bones**. This breaks the locked 9–11-bone
dog contract in `docs/design-spec.md`; it was kept on purpose rather than flattening a good rig (same call as the
ranger's 67-bone skeleton). Mapping to our 10-bone spec:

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
were removed. Do not retarget with `SkeletonProfileHumanoid`.

## Clips (24 fps, rest pose = standing)
| Clip | Frames / s | Loop | Built from |
|---|---|---|---|
| `idle_sit` | 72 / 3.0 s | yes | Hand-keyed. Rump lowered 0.27 m, then Body lifted 4.0 cm so the evaluated mesh stays at y ≥ 0 (the tail tip had been dipping 3.8 cm through the ground). Body pitched up 34° around the hips. Front paws planted, hind paws tucked forward, legs solved with IK and baked. Slow breathing, a look left and right, and a tail sweep just above the ground. |
| `trot` | 18 / 0.75 s | yes, **in place** | A real two-beat diagonal trot. The source Walk's leg cycle is re-phased so FL+BR move together and FR+BL move together half a cycle later. Front stride was lengthened (hind slightly scaled) with paw-target IK so all four toes travel at **~1.05 m/s** (within 15% of each other). Play at 1.0×. A hand-keyed body bob (twice per cycle), slight roll, a steadied head, tail sway and a little ear bounce sit on top. |
| `sniff_track` | 32 / 1.333 s | yes, **in place** | Source `Walk` slowed down, with the neck and head lowered toward the trail, a side-to-side sweep and quick sniff twitches. Paw Y-travel is scaled with IK so all four toes travel at **~0.50 m/s**. Play at 1.0×. |
| `shake_dry` | 36 / 1.5 s | one-shot (starts and ends standing) | Hand-keyed with planted-paw IK. A roll-and-yaw wave travels nose to tail at about 2.3 Hz (head ±42° yaw, torso counter-yaw, tail ±50°), the body shifts ±2.8 cm sideways and shivers vertically, the ears flop ±60°, and the front paws lift in turn. Reads from the side and from the top-down camera (`shake_views_v4.png`). |
| `bark_alert` | 36 / 1.5 s | yes | Source `Idle` legs. Ears lifted, head level, tail raised, two short barks (head snap and chest recoil) at f10 and f22. |

- Set loop mode = Linear on `idle_sit`, `trot`, `sniff_track` and `bark_alert`. Play `shake_dry` as a one-shot; it starts and ends standing so it can blend back to `trot` or `idle_sit`.
- Play `idle_sit` (or `trot`) on spawn so the bind / standing rest pose is never shown as the dog's "idle."
- **Facing:** +Y in Blender = **−Z in Godot**, matching the ranger and `RangerController`.
- **Import tips:** override surfaces with `matte_world` / `matte_iron`; set *Embedded Image Handling* to *Discard All Textures* (or Embed) so the embedded `master_palette` is not extracted as a duplicate PNG. Do not retarget with `SkeletonProfileHumanoid`. Scene roots are the skinned mesh `char_dog` and the armature `char_dog_rig`. 12,348 triangles.

## Refinement passes
### v4 (Caleb's fixes, approved)
- **Legs:** thickening is now radial around each leg bone segment, with a +58% base factor, a little more on the thigh and
  forearm, +6% on the paws and +5% on the hind lower legs, faded out where leg skin meets the body. Shoulders get only a
  gentle bulge so the chest does not become a blob. The v3 version scaled about the bone head, which stretched hocks along Y.
  First attempt at +50% (v4a) still looked lean in the side view, and a shoulder bulge showed in the trot close-up, so the
  shoulder factor was cut. The dog is also 4% smaller (`DOG_SCALE` 0.24).
- **Ears:** the husky ears are no longer folded with bones. Their vertices are re-lofted along one smooth arc (leaves the skull, then
  hangs against the cheek), so there is no fold bump from the front and no wing. Five tries were needed. An outward-leaning root,
  or a tip tucked inward, gave "airplane" or wing ears. The ear bones were moved onto the flap.
- **Trot:** replaced the brisk walk. An IK-planted hand-keyed version looked like a trot but mangled the hind legs, so the clip is now
  the source Walk's leg cycle re-phased into a diagonal pair gait plus a hand-keyed bob. 18 frames, 0.75 s.
- **Shake:** was a roll-only wave, almost invisible from above. It is now roll plus yaw with a bigger tail whip, and the ears flop harder.
  Paws are IK-planted, so the shoulders no longer drag the feet sideways (the old stretch). Front paws lift in turn.
### v3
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
- The husky's hind legs keep the source's bent-hock stance, so the hindquarters sit lower and the dog is still more lean than the old stocky one.
- `trot` is a two-beat diagonal gait but has no suspension phase, and the foot lift is modest (about 4 cm front, 7 cm hind) so it stays calm.
- `shake_dry` front paws can cross slightly at the peak of the wave. Hind paws stay planted.
- The ears are now rigid-looking flaps. They flop as chains of four bones, so extreme ear rotations can pinch the flap.
- In `idle_sit` the hind legs are tucked forward and slightly splayed, and the tail lies just above a flat ground plane (Body was lifted 4 cm so the mesh no longer dips through y = 0). The tail can still clip into uneven ground.
- On `trot` and `sniff_track` the front-right toe mesh can dip about 5 cm when the paw pitches down (the toe bone stays at z ≈ 0.024 m). This is pre-existing and was not part of the clip-speed pass.
- AO is baked in the standing pose.
- The neckerchief is skinned with nearest-surface weights. Extreme neck bends could make it touch the chest.
