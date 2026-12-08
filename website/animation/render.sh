#!/usr/bin/env bash
# Render the Manim scene and export site assets: out/brain-flow.mp4 and .gif
set -euo pipefail
cd "$(dirname "$0")"
uv run --no-project --with 'manim>=0.19' manim -qh --disable_caching -o brain-flow brain_flow.py BrainFlow
mp4=$(ls -t media/videos/brain_flow/*/brain-flow.mp4 | head -1)
mkdir -p out
cp "$mp4" out/brain-flow.mp4
ffmpeg -y -loglevel error -i "$mp4" -vf "fps=20,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=bayer" out/brain-flow.gif
ls -lh out/brain-flow.*
