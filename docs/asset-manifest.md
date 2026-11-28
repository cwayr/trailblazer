# Asset Handoff Manifest (Blender Designer ↔ Godot Developer)

Status values: `READY_FOR_INTEGRATION` | `NEEDS_FIX` | `INTEGRATED`

Dimensions are the exported mesh bounds in meters: **W** = X, **D** = depth (Godot Z), **H** = height including the `0.05m` ground-embedding skirt where noted. Triangle counts are measured from the exported `.glb`. Previews are 4-view verification sheets (A exploration -30°, B build -50°, C close 3/4, D rainy dusk) with a 1.5m gray reference figure that is never exported.

| Asset File | Category | Dimensions (W×D×H m) | Tris | Clips / Rig Notes | Status | Handoff / QA Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `env_pine_tall.glb` | Nature | 6.38 × 5.92 × 12.05 (12.00 above ground) | 17,524 | Static | `INTEGRATED` | Wrapper: `res://scenes/props/env_pine_tall.tscn`. Godot AABB max Y 12.000, min Y -0.050 (skirt), origin at the trunk base on y=0. Lowest foliage 3.89m. Collider: `CylinderShape3D` r=0.50 h=3.60 at (0.22, 1.80, -0.04), layer 3 impassable. Surfaces overridden with `matte_world` + `matte_foliage`. |
| `env_boulder_cluster.glb` | Nature | 3.14 × 2.07 × 2.55 (2.50 above ground) | 5,608 | Static | `INTEGRATED` | Wrapper: `res://scenes/props/env_boulder_cluster.tscn`. Godot AABB max Y 2.500, min Y -0.050 (skirt), origin on y=0. Collider: `BoxShape3D` 3.05×2.40×2.00, layer 3 impassable. Surfaces overridden with `matte_foliage` (moss) + `matte_world` (slate). |
| `cross_stone_stepping.glb` | Crossing | 2.36 × 0.75 × 0.21 (0.156 above ground) | 1,404 | Static | `INTEGRATED` | Wrapper: `res://scenes/props/cross_stone_stepping.tscn`. Godot AABB max Y 0.156, min Y -0.050, total height 0.206. Three `BoxShape3D` slabs (~0.74×0.16×0.60, 0.68×0.16×0.68, 0.60×0.16×0.63), layer 1 terrain_walkable. Single `matte_world` surface. |
| `camp_lantern_iron.glb` | Camp | 0.81 × 0.50 × 2.15 (2.10 above ground) | 7,664 | Static | `INTEGRATED` | Wrapper: `res://scenes/props/camp_lantern_iron.tscn`. Godot AABB max Y 2.100, min Y -0.050, origin at the post base on y=0. Colliders: post `CylinderShape3D` r=0.09 h=2.05 plus footing box, layer 3 impassable; interact sphere layer 5. `#FFB35C` `FlickerLight` at (0.464, 1.587, 0.015), range 7.5m. Surfaces `matte_world`, `matte_iron`, `matte_flame`. |
| `camp_leanto_timber.glb` | Camp | 3.52 × 4.84 × 2.65 (2.60 above ground) | 17,430 | Static | `INTEGRATED` | Wrapper: `res://scenes/props/camp_leanto_timber.tscn`. Godot AABB 3.515×4.838×2.650, max Y 2.600, min Y -0.050, origin on y=0. Open front faces +Z. Colliders: two front-post boxes and a back sill, layer 3 impassable; interior box layer 6 shelter_zones. Hearth light sits on the stone ring. Single `matte_world` surface. |
| `char_ranger.glb` | Character | 0.73 × 0.67 × 1.50 | 14,910 | `idle` (48f / 2.0s loop), `walk` (24f / 1.0s, one full stride, in place, ~0.95 m/s) · 10 bones: `root, pelvis, spine, head, arm_l, arm_r, leg_l, leg_r, pack, lantern_socket` | `INTEGRATED` | Wrapper: `res://scenes/characters/char_ranger.tscn`, adopted by `RangerController`. Godot AABB height 1.500, min Y 0.000. Clips `idle` (2.0s) and `walk` (1.0s) import as loop Linear. Missing-clip fallback warns and plays idle. Capsule r=0.34 h=1.45, layer 4 actors. Surfaces `matte_world`, `matte_iron`, `matte_flame`. |
| `char_dog.glb` | Character | 0.26 × 0.88 × 0.60 | 6,836 | `idle_sit` (48f / 2.0s loop), `trot` (24f / 1.0s = two diagonal-pair cycles, in place, ~1.0 m/s) · 10 bones: `root, body, head, ear_l, ear_r, tail, leg_fl, leg_fr, leg_bl, leg_br` | `INTEGRATED` | Wrapper: `res://scenes/characters/char_dog.tscn`, adopted by `DogCompanion`. Godot AABB max Y 0.600, min Y -0.002 (2mm, bind-pose bevel; origin is effectively on the ground). Clips `idle_sit` (2.0s) and `trot` (1.0s) import as loop Linear. Capsule r=0.24 h=0.62, layer 4 actors. Surfaces `matte_world`, `matte_iron`. |

## Pipeline Notes (Beauty Corner pack, Nov 2026)

Godot calibration scene: `res://scenes/islands/beauty_corner.tscn`. Embedded palette copies are discarded on import (`gltf/embedded_image_handling = Discard All Textures`) and surfaces use the shared `matte_*.tres` materials. Character clips import at 24 fps with loop mode Linear.

- **Sources:** `art_src/blend/<asset>.blend` (live modifier stack in `SOURCE`, baked export mesh in `EXPORT`, preview camera, lights and 1.5m reference in `PREVIEW_ONLY`). Rebuild everything with `tools/blender/build_all.sh` (Blender 4.2 LTS, headless). `art_src/` and `tools/` have a `.gdignore` so Godot skips them.
- **Palette:** UVs collapse into the center ±0.025 UV of each cell of `assets/materials/master_palette.png` (4×4 grid of 16px cells). Exported samplers are `NEAREST`. Each `.glb` embeds the same 64×64 palette so it previews correctly in any viewer. In Godot, override surfaces with the matching `assets/materials/matte_*.tres` (surface material names already match: `matte_world`, `matte_foliage`, `matte_iron`, `matte_flame`). Also set the import option *Embedded Image Handling* to *Discard All Textures* or *Embed*, so Godot doesn't extract duplicate palette PNGs.
- **Vertex AO:** Each mesh carries a baked `COLOR_0` crevice/contact AO (0.42–1.0 gray) for `matte_diorama.gdshader`'s `COLOR.rgb` multiplier.
- **Validation:** All 7 files pass Khronos `gltf_validator` 2.0.0-dev.3.10 with 0 errors and 0 warnings. Bounds, tris, clips and joints were re-checked with `tools/blender/verify_glb.py`.

### `master_palette.png` cell layout (col, row → hex)
| row \ col | 0 | 1 | 2 | 3 |
| :--- | :--- | :--- | :--- | :--- |
| 0 | ash `#8C735B` | timber `#5C4A3B` | slate `#5A6573` | limestone `#D9D2C0` |
| 1 | sage `#6E825E` | pine `#465945` | terracotta `#B86F58` | linen `#C8B99B` |
| 2 | iron `#2E3238` | flame `#FFB35C` | dusk `#3F4D63` | cream `#EFE6D5` |
| 3 | ash (dup) | slate (dup) | sage (dup) | iron (dup) |

Cream `#EFE6D5` already exists in the atlas at (3, 2), so the PNG was not changed. It is not yet listed in the `design-spec.md` §2 palette table. The dog's cream fur depends on this cell, so it should be added to that table (flagged for Caleb).
