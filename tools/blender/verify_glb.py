"""Independent .glb check (system python3, no Blender): bounds in glTF Y-up space, triangle count,
animation clips + durations, skin joint names, materials/samplers, root transforms.
Usage: python3 tools/blender/verify_glb.py assets/models/*.glb [--json out.json]"""
import json, struct, sys

def load(path):
    data = open(path, "rb").read()
    magic, ver, length = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and ver == 2, "not glTF 2.0 binary"
    off = 12; js = None; binc = b""
    while off < length:
        clen, ctype = struct.unpack_from("<II", data, off); chunk = data[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A: js = json.loads(chunk)
        elif ctype == 0x004E4942: binc = chunk
        off += 8 + clen
    return js, binc

def check(path):
    g, _ = load(path)
    acc = g["accessors"]
    mn = [1e9] * 3; mx = [-1e9] * 3; tris = 0
    for m in g.get("meshes", []):
        for p in m["primitives"]:
            a = acc[p["attributes"]["POSITION"]]
            mn = [min(x, y) for x, y in zip(mn, a["min"])]; mx = [max(x, y) for x, y in zip(mx, a["max"])]
            tris += (acc[p["indices"]]["count"] if "indices" in p else a["count"]) // 3
    roots = [g["nodes"][i] for i in g["scenes"][g.get("scene", 0)]["nodes"]]
    root_xf = [{k: n[k] for k in ("translation", "rotation", "scale", "matrix") if k in n} for n in roots]
    anims = []
    for an in g.get("animations", []):
        dur = max(acc[s["input"]]["max"][0] for s in an["samplers"])
        anims.append((an["name"], round(dur, 3), round(dur * 24)))
    joints = [g["nodes"][j]["name"] for s in g.get("skins", []) for j in s["joints"]]
    samplers = g.get("samplers", [])
    attrs = sorted({k for m in g.get("meshes", []) for p in m["primitives"] for k in p["attributes"]})
    return {
        "file": path.split("/")[-1],
        "W_x": round(mx[0] - mn[0], 3), "D_z": round(mx[2] - mn[2], 3), "H_y": round(mx[1] - mn[1], 3),
        "y_min": round(mn[1], 3), "y_max": round(mx[1], 3),
        "center_xz": (round((mn[0] + mx[0]) / 2, 3), round((mn[2] + mx[2]) / 2, 3)),
        "tris": tris, "materials": [m["name"] for m in g.get("materials", [])],
        "images": [i.get("name") or i.get("mimeType") for i in g.get("images", [])],
        "samplers_mag_min": [(s.get("magFilter"), s.get("minFilter")) for s in samplers],
        "attributes": attrs, "animations": anims, "joints": joints, "root_transforms": root_xf,
        "cameras": len(g.get("cameras", [])), "lights": "KHR_lights_punctual" in json.dumps(g.get("extensions", {})),
    }

if __name__ == "__main__":
    files = [a for a in sys.argv[1:] if a.endswith(".glb")]
    res = [check(f) for f in files]
    for r in res: print(json.dumps(r))
    if "--json" in sys.argv:
        json.dump(res, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
