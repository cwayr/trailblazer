#!/usr/bin/env bash
# Rebuild the Beauty Corner calibration pack: .blend + .glb + 4-view preview sheets, then verify.
# char_ranger is the official Quaternius CC0 ranger (not the archived code-built one).
# char_dog is the official Quaternius CC0 husky (not the archived code-built one).
# Rebuilding either needs the packs at $CC0_SRC (default /workspace/cc0_bases);
# see the headers of tools/blender/build_char_ranger.py and build_char_dog.py.
# The packs are not committed.
# Previous procedural sources: tools/blender/build_char_ranger_codebuilt.py,
# tools/blender/build_char_dog_codebuilt.py, and the matching art_src/blend/*_codebuilt.blend files.
set -euo pipefail
cd "$(dirname "$0")/../.."
BLENDER=${BLENDER:-blender}
for a in env_pine_tall env_boulder_cluster cross_stone_stepping camp_lantern_iron camp_leanto_timber char_ranger char_dog; do
  echo "== $a"; "$BLENDER" -b --factory-startup -P "tools/blender/build_$a.py" 2>&1 | grep -E "REPORT|Error|Traceback" || true
done
"$BLENDER" -b art_src/blend/char_ranger.blend -P tools/blender/posecheck.py -- char_ranger idle:0:90 walk:0:90 walk:6:90 walk:6:0 >/dev/null
"$BLENDER" -b art_src/blend/char_dog.blend -P tools/blender/posecheck.py -- char_dog idle_sit:0:90 trot:0:90 trot:5:90 trot:9:0 >/dev/null
python3 tools/blender/verify_glb.py assets/models/*.glb
