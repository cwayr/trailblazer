# Game Overview (Working Title: Untitled Trailblazing Game)

## 1. Pitch
You are a wandering trailblazer exploring a quiet, lo-fi miniature archipelago with your dog. Venture out from your sleepy Home Harbor onto wild, weather-beaten outer isles—carving footpaths, rigging crossings, and building warm lantern-lit waystations against rolling rain and dusk. Every trail you clear and camp you build is permanent and uniquely yours. As you reconnect isolated craftspeople and unlock new trailcraft, the islands come alive with travelers, chimney smoke, and light, building toward the restoration of the Great Sea-Stack Beacon.

## 2. Design Pillars
- **Tactile, Immediate Craft:** Everything happens directly in the 3D miniature world. No separate desk screens or homework—when you clear brambles, lay stepping stones, or light an iron lantern, the world responds right in front of you.
- **Cozy Expedition Friction:** Weather, terrain, and dusk push back gently without combat or death. Warmth, shelter, and light feel genuinely comforting because you earned them against the rain and wind.
- **A World You Make Yours:** No fixed "click to repair bridge" slots. Freeform trails, crossings, and personal campsites mean every player's archipelago looks and routes differently.
- **Earned Ambient Life:** No magical glowing barriers or sudden unlocks. People return to the trails because you made them passable, lit, and welcoming.
- **Discovery & Dominoes:** Islands behave like connected physical miniatures. Clearing a highland logjam can fill a dry valley basin later; returning to an early isle with new gear opens routes you spotted hours ago.

## 3. Core Loops

### Micro Loop (On an Outer Isle — 10 to 20 minutes)
1. **Scout:** Explore with your dog, reading terrain, weather, and sightlines.
2. **Trailblaze & Shelter:** Carve footpaths, clear brush, build a crossing, or pitch a lantern-lit camp to refill your pack and warm up against dusk or rain.
3. **Solve & Reconnect:** Overcome terrain friction or trigger an environmental domino to reach an isolated craftsperson, landmark, or hidden nook.
4. **Watch It Wake Up:** Light the area's lanterns and watch the space shift from cold and overgrown to warm and inhabited.

### Macro Loop (The Archipelago — 10 to 20+ hours)
1. **Sail Out:** Pick a handcrafted outer isle from the nautical chart at your Home Harbor dock.
2. **Expand Your Craft:** Reconnect a specialist (through short, cozy dialogue) to unlock a new expedition tool or building technique.
3. **Compound Progress:** Return home to see your harbor grow livelier, decorate your base, and revisit earlier isles with new gear to reach higher crags and deeper secrets.
4. **Light the Great Beacon:** Unite the archipelago's craft chain to reach and light the Great Sea-Stack Beacon—then continue open-ended building and decorating at your own pace.

## 4. Core Mechanics & Systems

### Controls & Camera
- **Movement:** Direct WASD walking with Mouse camera orbit and zoom (elevated miniature diorama perspective).
- **Build Toggle:** Press a single key to pull the camera back slightly into a tabletop build view centered on your ranger, letting you drag trail splines and place modular camp/crossing pieces effortlessly.

### The Dog (Contextual Companion)
- **One-Button Whistle:** Adapts automatically to what is nearby—crosses narrow logs to pull a rope line across a gap, tests bog or creek depth, sniffs out hidden crevices, or guides you back toward the nearest lit lantern in heavy fog.
- **Saddlebag:** Visually carries part of your expedition supplies and upgrades alongside your own gear.

### Freeform Building & Pack Charges (Zero Grind)
- **Free Trailwork:** Carving dirt footpaths through grass and clearing brambles is free once you have the tool.
- **Pack Charges:** Placing camps, iron lanterns, stepping stones, or rope crossings uses Pack Charges (3–4 visual slots carried by you and your dog). Resting at any lit hearth or returning to Home Harbor automatically refills your pack—making forward waystations strategically meaningful without survival-game resource grinding.
- **Modular Implementation:** Trails use 3D splines painted onto the terrain shader with scattered props; crossings and camps use clean, modular pieces placed freely on valid terrain rather than arbitrary mesh sculpting.

### Weather, Dusk & Soft Fail
- **Gentle Day/Dusk Cycle + Weather Fronts:** Sun, drizzle, coastal squalls, and rolling dusk shift the diorama's mood and temperature.
- **Warmth / Dryness:** Staying soaked or chilled in the open slows your movement and dims your lantern; resting by a lit hearth or shelter roof quickly warms you back up.
- **Warm Retreat (No Death):** Pushing past your limit never kills you or erases progress—the screen gently fades to warm amber and you wake up drying off at your last lit camp or Home Harbor hearth.

### Dialogue & Ambient Life
- **Short, Cozy Dialogue:** Craftspeople and travelers speak in brief, warm written lines—giving personality and clear hints about the island without bogging down the pace.
- **Systemic Travelers:** Once trails are cleared, bridged, and lit, ambient villagers and travelers physically pathfind along the exact routes you built, and settle into waystations that offer warmth and shelter.

## 5. World Structure & Progression
- **Home Harbor:** Your persistent home island and creative canvas. Starts quiet and shuttered; grows livelier with stalls, boats, chimney smoke, and visiting craftspeople as you reconnect the archipelago.
- **Outer Isles (5–6 Handcrafted Dioramas):** Accessed as separate scenes via the nautical chart at your dock (short atmospheric sailing transition—no sailing simulation). Each isle is a dense biome with persistent player builds and reasons to revisit once you unlock new gear.

### Example Craft & Tool Progression

| Stage | Craftsperson | Tool / Technique Unlocked | What It Opens |
| :--- | :--- | :--- | :--- |
| Starter | — | Billhook, Tinderbox, Flat Stones | Clearing brush, lighting lanterns, shallow creek crossings |
| Early | Charcoal Burner | Long-burning Lantern Oil & Dry Kindling | Pushing through dusk and foggy hollows |
| Early-Mid | Weaver | Oiled-Linen Cloak & Dog Saddlebag | Rain resistance + extra Pack Charges |
| Mid | Ropemaker | Hemp Rope, Iron Pitons & Hand Ferries | Scaling cliffs and spanning deep gorges |
| Mid-Late | Quarry Mason | Dressed Slate Stairs & Arch Bridges | Permanent crossings over swift rapids and tides |
| Late | Ironworker | Crampons, Storm-Proof Beacons & Winches | Windswept crags, massive rockslides, and the Great Beacon |

## 6. Explicit Non-Goals (Scope Guardrails)
- No combat, enemies, or fail-state deaths.
- No survival inventory or resource grinding (no chopping 40 trees or managing 50 item slots).
- No open-ocean sailing simulation (island travel is via dock chart + transition).
- No magical glowing barriers or UI-heavy unlock effects (only physical obstacles, natural light, and weather).
- No arbitrary freeform mesh-sculpting (keep building modular and spline-based so it stays solo-dev friendly).

## 7. First Playable Prototype Target (Before Full Production)
To validate the core feel quickly in Godot, build one tiny test island containing:
1. WASD ranger + orbiting diorama camera + following dog.
2. One spline footpath tool (drag to paint dirt + clear grass) and one placeable shelter/lantern using Pack Charges.
3. One rolling rain/dusk squall that visibly chills the ranger and makes stepping under the lit shelter feel genuinely cozy.
4. One creek crossing and one craftsperson with a 3-line dialogue interaction.

**Pass Criteria:** Walking in the rain, carving a path, lighting a shelter, and seeing the pocket of the diorama turn warm feels immediately pleasing—before any art polish or extra islands exist.

## 8. Art Direction
- **Core Style:** Cozy low-poly 3D miniature diorama—tactile, warm, and immediately readable from an elevated camera, designed for a fast solo Blender-to-Godot 4 workflow.
- **Surfaces & Materials (Clean Matte / Palette Colors):** Skip heavy UV unwrapping and hand-painted textures. Use low-saturation, earthy palette colors or vertex colors with high roughness (0.85–0.98) and low specular (0.05–0.12) so surfaces diffuse light softly instead of looking like glossy plastic. Material palette leans into weathered ash-wood, cool slate, mossy sage, terracotta clay, oiled linen, and dark wrought iron (no brass).
- **Proportions & Silhouettes (Chunky Cozy):** Sturdy, slightly exaggerated tabletop proportions (~3.5–4.5 heads tall for characters) with bold cloaks, backpacks, trail lanterns, and an expressive dog silhouette so small props and trails stay readable even when zoomed out in build view. Favor simple, snappy, playful motion over realistic human animation.
- **Geometry & Shading (Soft Beveled Matte):** Clean low-poly meshes with subtle beveled edges (around 0.03m–0.05m, smooth-shaded with weighted normals) so rocks, timber beams, and stepped terrain catch warm amber light softly rather than looking razor-sharp.
- **Lighting, Camera & Weather Contrast (Godot 4):** Use a narrow-FOV Perspective camera (25°–30° FOV, elevated angle; never Orthographic) with subtle tilt-shift Depth of Field. Let color-temperature contrast carry the mood—cool slate-blue rain and dusk shadows against warm flickering amber lantern pools—using AgX tonemapping, ProceduralSkyMaterial ambient bounce, SSAO, and cheap point lights (avoiding heavy real-time SDFGI to maintain smooth performance).
