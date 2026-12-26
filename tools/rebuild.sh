#!/usr/bin/env bash
# Rebuild the optional depth assets. No models are needed to play the demo.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work
if [[ ! -d .work/DA360/.git ]]; then
  git clone --no-checkout https://github.com/antigravity-tech/DA360.git .work/DA360
fi
git -C .work/DA360 checkout --detach a0e9d33d9bcfabd6842b255e4ce0ba728db52853
fetch_weights() {
  if [[ ! -f ".work/$2" ]]; then
    curl -fsSL --retry 3 "https://huggingface.co/$1/$2" -o ".work/$2.part"
    mv ".work/$2.part" ".work/$2"
  fi
}
fetch_weights hljiang/DA360/resolve/b3bebecef1237c088b66034f5033ef628de5dc0a DA360_small.pth
fetch_weights depth-anything/Depth-Anything-V2-Small/resolve/03876f8651c73a60fe4c2c48294e09fcb6838fcf depth_anything_v2_vits.pth
if [[ ! -x .venv/bin/python ]]; then uv venv --python 3.11 .venv; fi
uv pip install --python .venv/bin/python torch==2.16.0 torchvision==0.29.2 numpy==2.3.5 opencv-python-headless==5.1.0.95
.venv/bin/python tools/reconstruct.py
