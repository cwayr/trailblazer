# AGENTS.md — Untitled Trailblazing Game

## Source of Truth
Read these two documents before making architectural, visual, or gameplay decisions:
- `docs/game-overview.md` — pitch, pillars, loops, progression, and non-goals
- `docs/design-spec.md` — locked visual, shader, rig, audio, UI, and technical contracts

If a request conflicts with a locked rule in `docs/design-spec.md`, flag the conflict before implementing.

## Stack & Engine Baseline
- **Engine:** Godot 4.7.2-stable (Forward+ renderer, Jolt Physics, GDScript)
- **Assets:** Blender `.glb` (+Y Up, Apply Modifiers, Apply Transforms, bottom-center origin `(0, 0, 0)`)
- **Performance Target:** Smooth 60 FPS on integrated graphics; never enable real-time `SDFGI`

## Locked Technical Contracts
- **Folder layout:** `res://scenes/`, `res://assets/models/`, `res://assets/materials/`, `res://shaders/`, `res://scripts/`, `res://resources/`, `res://ui/`
- **Single material pipeline:** All world props, structures, and characters map to `res://assets/materials/master_palette.png` using `res://shaders/matte_diorama.gdshader` (`diffuse_burley`, roughness `0.85–0.98`, specular `0.05–0.12`). Do not mix separate PBR texture sets.
- **Collision layers:** `1: terrain_walkable`, `2: water_shallow`, `3: impassable`, `4: actors`, `5: interactables`, `6: shelter_zones`
- **Audio buses:** `Master` → `Ambient_Weather` (with `AudioEffectLowPassFilter` for shelter roof muffle), `SFX_Foley`, `Music`
- **Trail carving:** Dynamic `512×512` world-space `ImageTexture` splatmap (`R` = dirt trail blend, `G` = grass `MultiMesh` suppression)
- **Character rigs:** Simple custom armatures (`10–12` bones Ranger, `9–11` bones Dog) with `AnimationPlayer` clips—do not use `SkeletonProfileHumanoid` mocap retargeting, Foot IK, or deprecated `SkeletonIK3D`

## Hard Guardrails ("Vibe Killers" — Never Implement)
1. **No brass anywhere.** Use dark wrought iron, weathered ash-wood, slate, clay, and oiled linen.
2. **No glossy/plastic surfaces.** World roughness stays `0.85–0.98` (except stylized water and matte forged iron).
3. **No Orthographic camera.** Always narrow-FOV Perspective (`25°–30°`) with `CameraAttributesPractical` tilt-shift DoF.
4. **No razor-sharp 90° edges.** All geometry gets a bevel pass (`0.03m–0.05m`) and weighted normals.
5. **No magical barriers, neon outlines, or holographic build ghosts.** Build previews use soft translucent matte silhouettes (`#EFE6D5` valid / `#C86D58` invalid, `0.55` alpha).
6. **No survival HUD clutter or resource grinding.** No health bars, hunger meters, minimaps, floating 3D quest icons, or item-stack inventories—stick strictly to Pack Charges and unlocked craft techniques.
7. **No combat or fail-state deaths.** Weather/dusk uses Warm Retreat back to the last lit hearth without erasing player builds.

## Working Agreements
- Keep scenes modular and verify zero GDScript or shader compilation errors after changes.
- Preserve existing player-placed structures and `user://save_slot_1.json` compatibility when modifying buildables or terrain.
