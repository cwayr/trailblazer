# Design & Art Specification Bible — Untitled Trailblazing Game

**Role:** Authoritative production reference for 3D modeling, shaders, lighting, animation, UI, audio, and Godot 4 engineering. Every technical and artistic choice below is locked so that human or AI implementers never have to guess.

## 1. Engine & Pipeline Baseline
- **Engine:** Godot 4.7.2-stable (Forward+ renderer, Jolt Physics enabled for 3D).
- **Export Format:** `.glb` (glTF 2.0 binary) from Blender with `+Y` Up, `Apply Modifiers = ON`, and Apply Transforms (Rotation & Scale) before export.
- **World Units & Origins:** `1 Blender unit = 1 Godot meter`. Every prop, rock, tree, and character must have its origin at bottom-center `(0, 0, 0)` resting flat on the ground plane so freeform terrain placement snaps cleanly without floating or sinking.
- **Collision Rule:** Keep visual meshes separate from physics. Use simple primitive colliders (`BoxShape3D`, `CylinderShape3D`, `CapsuleShape3D`) for props and crossings; use simplified trimesh colliders only for static island terrain.
- **Naming Convention:** `category_assetname_variant.glb` (e.g., `env_pine_01.glb`, `camp_leanto_timber.glb`, `cross_stone_stepping_02.glb`, `char_ranger.glb`).

## 2. Visual, Geometry & Material Bible

### Geometry Rules (Soft Beveled Matte)
- **No razor-sharp 90° edges.** Every structural edge (stone, timber, cliffs, iron posts, shelters) must catch soft rim light.
- **Blender Modifier Stack (Standard for Props & Architecture):**
  1. **Bevel:** Width `0.03m–0.05m`, `2` segments, Limit Method: `Angle (30°)`.
  2. **Subtle Organic Warble (Stone & Timber only):** Light `Displace` modifier using `Clouds` noise (strength `0.015–0.03`) so beams and stones feel hand-carved, not CAD-generated.
  3. **Weighted Normal + Shade Smooth:** Keeps flat faces clean while bevels roll light softly.

### Locked Material & Palette Method (Single Source of Truth)
- Do NOT mix vertex-color-only models with hand-painted PBR textures. Every world prop, structure, and character uses ONE unified system:
  - A shared `64x64` color-swatch atlas (`res://assets/materials/master_palette.png`) with `Nearest` filtering and UV islands scaled into the center of the corresponding color cell.
  - A single master Spatial shader (`res://shaders/matte_diorama.gdshader`) using `diffuse_burley`, world-space triplanar micro-grain (subtle `0.06` strength), and an optional Vertex Color AO multiplier (`COLOR.rgb`) so crevices baked in Blender deepen automatically without changing palette hues.
- **Surface Constraints:**
  - **Roughness:** `0.85–0.98` for all natural/crafted world surfaces (stone, wood, moss, clay, cloth, skin).
  - **Specular:** `0.05–0.12` (never default `0.5`).
  - **Metallic:** `0.0` everywhere except dark wrought iron (`metallic: 0.35`, `roughness: 0.72` — matte forged iron, never chrome).
  - **Water:** Stylized semi-opaque matte-gloss tint (`roughness: 0.20`) with depth-fade color blending and crisp bank/stepping-stone foam lines.

### Master Color Palette (Low-Saturation Earthy Tones)

| Material / Role | Hex | Usage |
| :--- | :--- | :--- |
| Weathered Ash-Wood | `#8C735B` | Lean-tos, signposts, dock planks, bridge beams |
| Dark Timber / Bark | `#5C4A3B` | Pine trunks, wet logs, roof framing |
| Cool Slate Stone | `#5A6573` | Cliffs, stepping stones, quarry stairs, windbreaks |
| Pale Limestone / Pebble | `#D9D2C0` | Dry trail gravel, beach sand, cairn highlights |
| Mossy Sage | `#6E825E` | Meadow grass, pine needles, mossy rock caps |
| Deep Pine / Shadow Foliage | `#465945` | Shaded pines, brambles, dense brush |
| Terracotta Clay | `#B86F58` | Cottage roofs, pottery, hearth bricks, warm accents |
| Oiled Linen | `#C8B99B` | Ranger cloak upgrade, shelter tarps, sails |
| Dark Wrought Iron | `#2E3238` | Trail lanterns, pitons, hooks, camp kettles |
| Lantern Flame / Hearth | `#FFB35C` | Warm flickering point lights, lit windows, campfires |
| Rain & Dusk Shadow Tint | `#3F4D63` | Ambient sky shadows, storm mist, cold water |

## 3. Camera, Lighting & Weather Spec (Godot 4)

### Camera Rig (Elevated Miniature Perspective)
- **Projection:** Strictly Perspective (never Orthographic — Godot Depth of Field breaks in Orthographic).
- **FOV:** `28°` (narrow-FOV miniature compression).
- **Default Exploration View:** `-40°` pitch, `14m` follow distance, smooth spring-damped follow on the ranger, right-click drag to orbit, scroll wheel to zoom (`10m–22m`).
- **Tabletop Build View (Toggle Key):** Smoothly tweens (`0.3s` cubic ease-out) to `-55°` pitch and `20m` distance centered on the ranger.
- **Tilt-Shift Depth of Field:** `CameraAttributesPractical` on `Camera3D` with `dof_blur_far_enabled = true`, `dof_blur_near_enabled = true`, `dof_blur_amount = 0.10`. Dynamically update `dof_blur_far_distance = camera_distance + 12.0` and `dof_blur_near_distance = max(2.0, camera_distance - 8.0)` so the ranger stays razor-sharp at every zoom level.

### Rendering & Performance Guardrails
- **Tonemapper:** `AgX` (`tonemap_exposure = 1.0`, `tonemap_white = 6.0`).
- **Ambient & Shadows:** `ProceduralSkyMaterial` + `SSAO` (`radius: 1.2`, `intensity: 2.0`) + soft directional shadows (`shadow_blur: 2.5`).
- **No Real-Time SDFGI:** Keep disabled to lock 60 FPS on modest/integrated GPUs. Use cheap `OmniLight3D` nodes (radius `7.5m`, subtle sine-wave flicker `±8%` energy) for lanterns and hearths.

### The 4 Lighting & Weather Moods

| Mood | Directional Sun | Sky / Ambient Tint | Fog / Particles | Gameplay & Visual Cue |
| :--- | :--- | :--- | :--- | :--- |
| Sunny Morning | `#FFF1D6`, energy `1.2` | Warm horizon `#EFE4CE`, slate ground `#4A5568` | Light coastal haze (`0.004`) | High visibility; lanterns dimmed/unneeded; calm grass sway. |
| Overcast Drizzle | `#C8D4E0`, energy `0.65` | Cool grey-blue `#7C8C9E` | Medium mist (`0.012`), light vertical rain | Ground slightly darkens; ranger pulls hood up; dog shakes off occasionally. |
| Coastal Squall | `#8EA2B8`, energy `0.35` | Deep slate `#3F4D63` | Dense fog (`0.022`), heavy angled rain streaks + strong wind bend | Warmth drains faster; ranger leans into wind; lit shelters become unmistakable amber beacons. |
| Lantern-Lit Dusk | `#E89A68` (low) to `#384661` | Indigo twilight `#2D3952` | Soft valley mist (`0.015`) | All lit trail lanterns and cottage windows pop at `#FFB35C`; unlit wilds feel quiet and chilly. |

## 4. Proportions, Characters & Animation Spec

### Scale & Silhouettes (Chunky Cozy)
- **Character Height:** Ranger is `1.5m` tall, built at ~3.5–4.5 heads tall (sturdy boots, oversized cloak/hood, visible pack, iron lantern clipped at hip).
- **Door / Shelter Scale:** `2.2m` tall doorways and lean-tos (~1.45× character height) so interiors read clearly from `-40°` pitch.
- **The Dog:** `0.65m` tall, stocky silhouette (floppy ears, wagging tail, visible waxed saddlebag once upgraded). High-contrast rust/cream fur so it never blends into sage grass.
- **Craftspeople:** Same chunky proportions as the ranger, distinguished by one iconic silhouette prop (Charcoal Burner: wide hat + coal hod; Weaver: draped shawl + spool pack; Ropemaker: coiled hemp over shoulder; Mason: leather apron + mallet; Ironworker: stout apron + tongs).

### Locked Rigging & Animation Spec
- Do NOT use `SkeletonProfileHumanoid` mocap retargeting (chunky 3.5-head proportions deform poorly with realistic mocap). Use simple, clean custom armatures exported inside the `.glb` with `AnimationPlayer` clips keyframed at `24fps`.
- **No Foot IK or real-time cloth physics** in v1.
- **Ranger Armature (10–12 bones):** `root`, `pelvis`, `spine`, `head`, `arm_l`, `arm_r`, `leg_l`, `leg_r`, `pack`, `lantern_socket`. Exact clip names: `idle`, `walk`, `walk_chilled`, `work_swing`, `whistle`, `rest_sit`.
- **Dog Armature (9–11 bones):** `root`, `body`, `head`, `ear_l`, `ear_r`, `tail`, `leg_fl`, `leg_fr`, `leg_bl`, `leg_br`. Exact clip names: `idle_sit`, `trot`, `sniff_track`, `shake_dry`, `bark_alert`.
- **Build Juice (Procedural in Godot):** Placing any stone, lantern, or lean-to runs a `0.25s` elastic squash-and-stretch pop-in (`scale: 0.2 -> 1.12 -> 1.0`) plus a small burst of matte dust particles.

## 5. Modular Asset & Component Inventory (Vertical Slice + Core Kit)

### A. Terrain & Nature Kit

| Asset | Variants | Poly Target | Key Implementation Notes |
| :--- | :--- | :--- | :--- |
| Stepped Contour Island Terrain | Per-island mesh | 8k–15k | Terraced slopes clearly distinguish walkable ground (`<30°`) from cliffs (`>45°`). Samples dynamic trail splatmap. |
| Stylized Pine / Cedar | 3 sizes | 250–450 | Clumpy, rounded foliage tiers (no alpha-card leaves); wind sway in vertex shader. |
| Slate Boulders & Cliff Slabs | 4 shapes | 80–200 | Soft beveled faces; flat-topped variants double as climbable ledges. |
| Grass Tufts & Marsh Reeds | 2 tufts | 15–30 | Rendered via `MultiMeshInstance3D`; scaled to `0.0` wherever the trail splatmap marks cleared ground. |
| Brambles / Overgrown Brush | 2 clusters | 120–200 | Clearable obstacle; plays quick rustle + shrink/dissolve when cut with billhook. |
| Shallow Creek / Water Plane | Modular | Flat grid | Depth-fade shader so shallow water looks pale/translucent and deep water turns dark slate. |

### B. Trail, Crossing & Camp Kit (Player-Built)

| Asset | Cost | Placement Rule | Key Implementation Notes |
| :--- | :--- | :--- | :--- |
| Footpath Spline | Free | Drag across walkable grass/dirt | `Path3D` rasterizes into the terrain `512x512` splatmap, clears grass `MultiMesh`, and scatters occasional pale pebbles. |
| Stepping Stones | 1 Pack Charge | Shallow creek depth (`0.1m–0.6m`) | 3–4 chunky flat slate slabs snapping to waterbed height; breaks water foam around edges. |
| Iron Trail Lantern | 1 Pack Charge | Walkable slope `<= 20°` | Dark wrought-iron crook post; emits `#FFB35C` warm pool (`7.5m` radius) + subtle smoke wisp. |
| Timber Lean-To Shelter | 2 Pack Charges | Flat `3m x 3m` clearing, slope `<= 15°` | Open-front ash-wood frame, stone firepit, oiled-linen tarp roof. Creates Warmth + Dryness `Area3D` and refills Pack Charges on rest. |
| Dry-Stone Windbreak | 1 Pack Charge | Exposed ridges/cliffs, slope `<= 25°` | Curved stacked slate wall; blocks directional wind chill on leeward side. |
| Rope Anchor & Hand Ferry | 2 Pack Charges | Pair of posts across gorge/river | Two iron-ringed timber posts; Godot generates a catenary rope mesh between them. |
| Dressed Slate Stairs | 2 Pack Charges | Steep slope (`30°–50°`) | Modular stepped segments conforming to slope pitch. |

### C. World Landmarks & Harbor Props
- **Home Harbor Dock & Moored Boat:** Interacting with the boat opens the physical Nautical Chart island selector.
- **Craftsperson Workshop Cottages (1 per Outer Isle):** Start shuttered/unlit with overgrown approaches; once reconnected, shutters open, chimney smoke particle activates, and warm window glow turns on.
- **Environmental Domino Props:** Logjam cluster (clearable to trigger downstream water-level rise), stranded wooden ferry, dry millpond basin + waterwheel.

## 6. UI, Diegetic Feedback & Audio Direction

### UI Rules (Quiet, Tactile, Minimal)
- **No survival HUD clutter:** No health bars, hunger meters, mini-maps, or floating 3D quest icons.
- **Pack Charges:** Displayed as 3–4 small physical bundle slots tucked in the bottom-left corner (matte parchment/iron icons). Refill with a soft chime when resting at a hearth.
- **Warmth / Dryness:** Communicated in-world (shivering walk, dimmed lantern, subtle cool vignette at screen edges when warmth `< 40`, warm amber glow + dog shake-dry inside shelter).
- **Dialogue:** Clean rounded parchment card (`#EFE6D5`) at bottom-center, dark charcoal (`#2E3238`) humanist sans or warm serif text, 1–3 short lines max per beat, subtle wooden-tap cadence.
- **Nautical Chart (Island Travel):** Full-screen tactile map view triggered at the boat dock showing Home Harbor and Outer Isles with lit/unlit beacon icons.

### Audio Bus Layout & Lo-Fi Sound Pillars
- **Locked Godot Audio Buses:** `Master` -> `Ambient_Weather`, `SFX_Foley`, `Music`.
- **Cozy Shelter Muffle Effect:** Place an `AudioEffectLowPassFilter` on the `Ambient_Weather` bus. When the ranger is exposed, cutoff = `20000 Hz`; when entering any Shelter `Area3D`, smoothly tween cutoff down to `1400 Hz` over `0.4s` so rain instantly sounds like warm patter on a timber roof while hearth crackle stays crisp on `SFX_Foley`.
- **Tactile Foley:** Gravel vs. wet grass vs. splashy stone footsteps; heavy wooden clunk on lean-to placement; dry flint tink on iron lantern; short warm whistle for the dog.
- **Music:** Sparse acoustic guitar / felt piano swells—quiet during storms, blooming softly when lighting a new hearth or returning to Home Harbor.

## 7. Technical Contracts (Zero-Ambiguity Rules for Engineering & AI Agents)

### Locked Project Folder Structure
- `res://scenes/` (`main.tscn`, `islands/home_harbor.tscn`, `islands/isle_01_prototype.tscn`, `props/`, `characters/`)
- `res://assets/models/` (all exported `.glb` files)
- `res://assets/materials/` (`master_palette.png` and shared `ShaderMaterial` resources)
- `res://shaders/` (`matte_diorama.gdshader`, `terrain_diorama.gdshader`, `water_diorama.gdshader`, `build_ghost.gdshader`)
- `res://scripts/` (`autoloads/`, `player/`, `dog/`, `building/`, `weather/`, `dialogue/`)
- `res://resources/` (`BuildableData`, `CraftspersonData`, `WeatherPreset` custom Resource classes)
- `res://ui/` (`hud_pack_charges.tscn`, `dialogue_box.tscn`, `nautical_chart.tscn`)

### Locked Collision Layers (3D Physics)

| Layer | Name | Used By |
| :--- | :--- | :--- |
| 1 | `terrain_walkable` | Island walkable ground, bridges, stepping stones, stairs |
| 2 | `water_shallow` | Shallow creek beds (valid for stepping stones, slows walking) |
| 3 | `impassable` | Deep water, sheer cliffs, boulders, brambles |
| 4 | `actors` | Ranger and Dog `CharacterBody3D` nodes |
| 5 | `interactables` | Craftspeople, unlit lanterns, brambles, moored boat, logjams |
| 6 | `shelter_zones` | `Area3D` warmth/dryness triggers inside lean-tos and harbor hearths |

### Locked InputMap Actions
- **Movement:** `move_forward` (W), `move_back` (S), `move_left` (A), `move_right` (D)
- **Camera:** `camera_orbit` (Right Mouse Button), `camera_zoom_in` (Wheel Up), `camera_zoom_out` (Wheel Down)
- **Actions:** `interact` (E), `whistle_dog` (Q), `toggle_build_mode` (B or Tab)
- **Build Mode:** `build_confirm` (Left Click), `build_cancel` (Right Click / Esc), `build_rotate_left` (Z), `build_rotate_right` (X), `tool_cycle_next` (2 / E), `tool_cycle_prev` (1 / Q)

### Locked Gameplay Tuning Constants (Starting Baselines)
- **Warmth:** `max_warmth = 100.0`. Drain rates: Sunny = `0.0/s`, Drizzle = `-1.5/s`, Coastal Squall = `-4.0/s`, Dusk = `-1.0/s` (stacks with rain). Shelter/Hearth recovery = `+18.0/s`.
- **Chilled State:** Triggers below `40.0` warmth (`0.75x` walk speed, `walk_chilled` animation, subtle cool screen-edge vignette alpha `0.0` to `0.35`).
- **Warm Retreat (Soft Fail):** At `0.0` warmth, play `1.2s` warm amber fade-out and respawn ranger + dog at last lit shelter or Home Harbor dock with `100.0` warmth and full Pack Charges. Never erase placed builds or progress.
- **Pack Charges:** Base = `3` slots; `+1` slot after Weaver dog saddlebag upgrade (`4` max).
- **Terrain Trail Splatmap:** `512x512` world-space `ImageTexture` per island (`R` channel = dirt trail blend, `G` channel = grass suppression). Updating a `Path3D` spline stamps a soft circular brush along sampled curve points and calls `texture.update(image)`.
- **Build Ghost Shader (`build_ghost.gdshader`):** Soft translucent matte silhouette — Valid placement = `#EFE6D5` (alpha `0.55`); Invalid placement = `#C86D58` (alpha `0.55`). No neon grids or bright green/red wireframes.
- **Save Persistence (`user://save_slot_1.json`):** Stores `current_island`, `unlocked_tools[]`, `reconnected_craftspeople[]`, `completed_dominoes[]`, and per-island dictionaries containing `placed_structures[]` (`type`, `pos`, `rot_y`, `is_lit`) and `trail_splines[]` (arrays of `Vector3` points). Auto-save whenever a structure is placed, a lantern is lit, or the player boards the boat.

## 8. The "Vibe Killers" (Hard Do-Not-Cross Rules)
Any asset, shader, or feature that violates these rules must be rejected in review:
1. **No brass anywhere.** Use dark wrought iron, weathered ash-wood, slate, clay, and oiled linen.
2. **No magical glowing barriers, neon outlines, or holographic build ghosts.**
3. **No glossy/plastic materials.** Roughness must stay `0.85–0.98` on world surfaces.
4. **No Orthographic camera.** Always narrow-FOV Perspective (`25°–30°`).
5. **No razor-sharp default cubes/cylinders.** Everything gets a bevel pass.
6. **No survival inventory or material grinding.** Stick strictly to Pack Charges and unlocked craft techniques.
7. **No heavy SDFGI or cluttered 3D UI icons** floating over villagers' heads.

## 9. Asset & Feature Sign-Off Checklist (Definition of Done)
- [ ] Origin at bottom-center `(0, 0, 0)` and scale/rotation applied before `.glb` export.
- [ ] Bevel pass + weighted normals applied; no razor-sharp edges.
- [ ] Mapped to `master_palette.png` using `matte_diorama.gdshader`; roughness `0.85–0.98`, specular `0.05–0.12`.
- [ ] Readable silhouette from `-40°` pitch at `14m` (exploration) and `-55°` at `20m` (build view).
- [ ] Tested in both Sunny Morning and Rainy Dusk beside a `#FFB35C` lantern light.
- [ ] Assigned to correct Collision Layer (`1–6`) with simple primitive colliders; frame time stays locked at 60 FPS.
