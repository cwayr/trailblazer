#!/usr/bin/env bash
set -euo pipefail

# Import the project with godot --headless --path . --import before capturing.

project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
lavapipe_icd=/workspace/lvp/x/usr/share/vulkan/icd.d/lvp_icd.json
if [[ -z "${VK_ICD_FILENAMES:-}" ]]; then
	if [[ -f "$lavapipe_icd" ]]; then
		printf 'VK_ICD_FILENAMES is unset. Using lavapipe at %s.\n' "$lavapipe_icd" >&2
		export VK_ICD_FILENAMES="$lavapipe_icd"
	else
		printf 'VK_ICD_FILENAMES is unset and the lavapipe ICD is unavailable at %s. Using system Vulkan drivers.\n' "$lavapipe_icd" >&2
	fi
fi

mkdir -p "$project/.devlogs/shots"
xvfb-run -a -s "-screen 0 1280x720x24" "${GODOT_BIN:-godot}" \
	--path "$project" --rendering-driver vulkan --audio-driver Dummy \
	--resolution 1280x720 --script "$project/tools/capture/capture_beauty_corner.gd"
