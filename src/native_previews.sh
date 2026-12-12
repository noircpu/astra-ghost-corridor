#!/bin/sh
# Run on a Vork-capable host. For supported Linux software Vulkan use VORK_GPU=cpu.
set -eu
vork check scene/study.json --profile scene/preview.json --shaders
for frame in 012 100 136 180 214; do
  vork render scene/study.json --profile scene/preview.json --at "${frame#0}/24" --set denoise=true --out "keyframes/$frame.png"
done
vork render scene/study.json --profile scene/preview.json --set resolution=320x180 --set samples=3 --set denoise=true --frame-start 0 --frame-end 239 --no-audio --out notes/proxy.mp4
