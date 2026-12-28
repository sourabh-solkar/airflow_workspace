#!/usr/bin/env bash
# Run after: gazebo sdf/warehouse_world.sdf
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PAYLOAD="${1:-inv_0}"
cd "$ROOT/warehouse"
echo "Starting pick & place for ${PAYLOAD} (Gazebo must already be running)..."
python3 pick_place_controller.py --payload "${PAYLOAD}"