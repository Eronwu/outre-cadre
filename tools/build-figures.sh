#!/usr/bin/env bash
# Optional authoring step. The site already has both exported studies.
set -euo pipefail
cd "$(dirname "$0")/.."
env_dir=.work/blender-env
if [[ ! -x "$env_dir/bin/python" ]]; then
  uv venv --python 3.11 "$env_dir"
fi
uv pip install --python "$env_dir/bin/python" bpy==4.5.18 numpy==1.26.4 Pillow==13.0.0
"$env_dir/bin/python" tools/panel.py
"$env_dir/bin/python" tools/sculpt.py
