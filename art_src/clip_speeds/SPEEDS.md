# Clip ground-speed measurements

Measured with `tools/blender/measure_clip_speeds.py` on the exported glTFs.

For an in-place locomotor clip, the planted foot (or toe) sliding backward *is* the
clip's ground speed. A marker is planted when its world height is within **2 mm** of
that marker's per-clip minimum; speed is the mean `|dY/dt|` along the contact window
(Y is forward after a glTF import into Blender, Z-up).

A wider **12 mm** window is also listed for the ranger. That is the window that
reproduces Trailblazer Dev's reported walk speed of 0.747 m/s (`ball_l` = 0.750).
The 2 mm window is the one that reproduces Dev's dog-toe numbers (trot `FFB.L` =
1.107 m/s, sniff `FF.L` = 0.353 m/s) and the `idle_sit` mesh dip of −0.038 m.

Rebuild with `tools/blender/build_char_ranger.py` and `build_char_dog.py` (same
numbers are the script defaults). Re-measure after a rebuild by pointing the
script at the new `.glb` files.

## Ranger

The game controller moves at **1.05 m/s**. A longer stride was tried first, but
the stock UAL `Walk_Loop` already uses nearly the full thigh+calf length at
toe-off, so stretching the plant hyperextended the knees or lifted the planted
foot. Both walk clips were **re-timed** (same stride, Linear loop, still in place).
Cadence goes from 90 to about 125 steps/min on `walk`. `walk_chilled` stays
clearly slower and keeps the hunch.

| Clip | Frames | Duration | Marker | Before 2 mm | Before 12 mm | After 2 mm | After 12 mm | Target |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| `walk` | 32 → **23** | 1.333 s → **0.958 s** | ball_l | 0.796 | 0.750 | 1.104 | **1.043** | 1.05 |
| `walk` |  |  | ball_r | 0.790 | 0.732 | 1.100 | 1.027 | 1.05 |
| `walk_chilled` | 48 → **31** | 2.000 s → **1.292 s** | ball_l | 0.530 | 0.491 | 0.819 | **0.790** | 0.79 |
| `walk_chilled` |  |  | ball_r | 0.527 | 0.485 | 0.818 | 0.752 | 0.79 |
| `idle` | 60 | 2.500 s | ball_l / ball_r | ~0 | ~0 | ~0 | ~0 | planted |
| `rest_sit` | 40 | 1.667 s | ball_l / ball_r | 0 | 0 | 0 | 0 | planted |
| `whistle` | 48 | 2.000 s | ball_l / ball_r | 0 | 0 | 0 | 0 | planted |
| `work_swing` | 48 | 2.000 s | (lunge, not locomo) | — | — | — | — | unchanged |

Play `walk` and `walk_chilled` at **1.0×**. Set loop mode = Linear.

Side-view inspection: `ranger_walk_side.png`. All-clip pose sheet:
`../previews/posecheck_char_ranger_clips.png` (and `ranger_clip_poses.png` here).

The walk mesh still dips about **8 mm** at the boot (was 9 mm). That is
pre-existing heel roll, not introduced by the re-time.

## Dog

Standing height is unchanged at **0.725 m**. Bone count is unchanged at **46**.

| Clip | Frames | Duration | Marker | Before 2 mm | After 2 mm | Target |
|---|---:|---:|---|---:|---:|---:|
| `trot` | 18 | 0.750 s | FF.L | 0.659 | **1.052** | ~1.05 |
| `trot` |  |  | FF.R | 0.650 | **1.053** | ~1.05 |
| `trot` |  |  | FFB.L | 1.107 | **1.051** | ~1.05 |
| `trot` |  |  | FFB.R | 1.017 | **1.048** | ~1.05 |
| `sniff_track` | 32 | 1.333 s | FF.L | 0.353 | **0.504** | ~0.50 |
| `sniff_track` |  |  | FF.R | 0.365 | **0.501** | ~0.50 |
| `sniff_track` |  |  | FFB.L | 0.538 | **0.500** | ~0.50 |
| `sniff_track` |  |  | FFB.R | 0.560 | **0.498** | ~0.50 |
| `idle_sit` | 72 | 3.000 s | (paws planted) | mesh zmin **−0.0384** | mesh zmin **+0.0004** | zmin ≥ 0 |
| `shake_dry` | 36 | 1.500 s | toes | 0 | 0 | unchanged |
| `bark_alert` | 36 | 1.500 s | toes | 0 | 0 | unchanged |

`trot` and `sniff_track` keep their frame counts. The front stride was lengthened
(and the hind slightly scaled) with paw-target IK so all four toes fall within
15% of the target (actual spread on trot is under 1%). Play both at **1.0×**,
Linear loop.

`idle_sit`: the dip was the tail tip going through the ground. Body was lifted
4.0 cm (3.8 cm requested, plus 2 mm of margin); the four paw IK targets stay
planted. Paws do not rise.

Side-view inspection: `dog_locomotion_side.png`. Clip pose sheet:
`../cc0_mockup/dog/clip_poses_clipfix.png` (and `dog_clip_poses.png` here).

### Pre-existing caveat (unchanged)

On `trot` and `sniff_track` the evaluated mesh still reaches about **y = −0.050 m**.
The penetrating verts are on the front-right toe (`FF.R`) when the paw pitches
down; the toe bone itself stays at z ≈ 0.024 m. This was already present before
the speed retarget and is not a sit-pose issue. Flattening the plant angle would
be a separate pass.
