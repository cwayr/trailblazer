"""Render side-view clip inspection sheets (ground line, skating, hyperextension, penetration).

Run against the saved character blends, after a --no-render build:

  blender -b art_src/blend/char_ranger.blend -P tools/blender/render_clip_inspect.py -- ranger
  blender -b art_src/blend/char_dog.blend    -P tools/blender/render_clip_inspect.py -- dog
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import cc0_render as R

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(REPO, "art_src", "clip_speeds")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def rig_of():
    return next(o for o in bpy.data.objects if o.type == "ARMATURE")


def hide_icospheres():
    for o in bpy.data.objects:
        if "Icosphere" in o.name or o.name.startswith("ico"):
            o.hide_render = True
            o.hide_viewport = True


def frames_of(act):
    lo, hi = int(round(act.frame_range[0])), int(round(act.frame_range[1]))
    return lo, hi


def even_frames(n, count):
    """Inclusive 0..n, about `count` samples."""
    if n <= count:
        return list(range(0, n + 1))
    return [int(round(i * n / (count - 1))) for i in range(count)]


def render_side_strip(kind, clips, yaw, pitch, dist, tgt, res, cols, title, fname, sample=8):
    rig = rig_of()
    tiles = []
    sub = os.path.join(OUT, kind, "frames")
    for clip, extra_frames in clips:
        act = bpy.data.actions[clip]
        _, n = frames_of(act)
        frs = extra_frames if extra_frames is not None else even_frames(n, sample)
        for fr in frs:
            R.set_clip(rig, clip, fr)
            fp = os.path.join(sub, f"{clip}_{fr}.png")
            tiles.append((R.shot(fp, yaw, pitch, dist, tgt, ref=False, res=res), f"{clip}  f{fr}/{n}"))
    R.sheet(tiles, os.path.join(OUT, fname), title, cols=cols)


def main():
    os.makedirs(OUT, exist_ok=True)
    hide_icospheres()
    R.setup(res=(480, 420), samples=24)
    # make the ground plane obvious and at z=0
    if "cc0_ground" in bpy.data.objects:
        g = bpy.data.objects["cc0_ground"]
        g.location = (0, 0, 0)
        g.hide_render = False
    kind = (ARGS[0] if ARGS else "ranger")
    if kind == "ranger":
        render_side_strip(
            "ranger",
            [("walk", None), ("walk_chilled", None)],
            yaw=270, pitch=-4, dist=4.4, tgt=(0, 0, 0.72),
            res=(480, 420), cols=8,
            title="char_ranger walk (23f / 0.96s) and walk_chilled (31f / 1.29s), right side — look for skating, hyperextension, ground penetration",
            fname="ranger_walk_side.png",
            sample=8,
        )
        # 3/4 clip pose sheet for all clips (updates the official preview set)
        rig = rig_of()
        tiles = []
        jobs = [
            ("idle", (0, 30)),
            ("walk", (0, 6, 12, 18)),
            ("walk_chilled", (0, 8, 16, 24)),
            ("work_swing", (12, 24)),
            ("whistle", (16, 28)),
            ("rest_sit", (0, 20)),
        ]
        sub = os.path.join(OUT, "ranger", "poses")
        for clip, frs in jobs:
            act = bpy.data.actions[clip]
            n = int(round(act.frame_range[1]))
            for fr in frs:
                R.set_clip(rig, clip, fr)
                fp = os.path.join(sub, f"{clip}_{fr}.png")
                tiles.append((R.shot(fp, 250, -8, 5.2, (0, 0, 0.76), ref=True, res=(480, 420)), f"{clip}  f{fr}/{n}"))
        preview = os.path.join(REPO, "art_src", "previews", "posecheck_char_ranger_clips.png")
        R.sheet(tiles, os.path.join(OUT, "ranger_clip_poses.png"),
                "char_ranger clips (24 fps): idle 2.5s, walk 0.96s (~1.05 m/s), walk_chilled 1.29s (~0.79 m/s), work_swing 2.0s, whistle 2.0s, rest_sit 1.67s",
                cols=6)
        # also publish to the official preview path
        import shutil
        shutil.copy2(os.path.join(OUT, "ranger_clip_poses.png"), preview)
        print("wrote", preview)
    elif kind == "dog":
        render_side_strip(
            "dog",
            [("trot", None), ("sniff_track", None), ("idle_sit", (0, 24, 48, 68))],
            yaw=270, pitch=-6, dist=2.3, tgt=(0, 0.0, 0.32),
            res=(480, 360), cols=8,
            title="char_dog trot (18f / 0.75s, ~1.05 m/s), sniff_track (32f / 1.33s, ~0.50 m/s), idle_sit (72f / 3.0s) — side, check paw skate and ground",
            fname="dog_locomotion_side.png",
            sample=8,
        )
        # slightly lower camera to read the ground line on sit
        rig = rig_of()
        tiles = []
        jobs = [
            ("idle_sit", (0, 36)),
            ("trot", (0, 5, 10, 15)),
            ("sniff_track", (0, 8, 16)),
            ("shake_dry", (7, 12, 18, 24)),
            ("bark_alert", (0, 10, 22)),
        ]
        sub = os.path.join(OUT, "dog", "poses")
        for clip, frs in jobs:
            act = bpy.data.actions[clip]
            n = int(round(act.frame_range[1]))
            for fr in frs:
                R.set_clip(rig, clip, fr)
                fp = os.path.join(sub, f"{clip}_{fr}.png")
                tiles.append((R.shot(fp, 250, -9, 2.6, (0, 0.03, 0.34), ref=False, res=(420, 420)), f"{clip}  f{fr}/{n}"))
        sheet = os.path.join(REPO, "art_src", "cc0_mockup", "dog", "clip_poses_clipfix.png")
        R.sheet(tiles, os.path.join(OUT, "dog_clip_poses.png"),
                "char_dog clips (24 fps): idle_sit 3.0s, trot 0.75s (~1.05 m/s), sniff_track 1.33s (~0.50 m/s), shake_dry 1.5s, bark_alert 1.5s",
                cols=5)
        import shutil
        shutil.copy2(os.path.join(OUT, "dog_clip_poses.png"), sheet)
        print("wrote", sheet)
    else:
        raise SystemExit(f"unknown kind {kind}")


if __name__ == "__main__":
    main()
