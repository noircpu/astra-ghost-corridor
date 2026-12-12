#!/bin/sh
# Fallback diagnostic only, using the locally installed macOS toolchain.
set -eu
python3 src/evaluate.py
clang++ -O3 -std=c++17 -fPIC -dynamiclib src/inspect.cpp -o src/inspect.dylib
python3 src/inspect_scene.py stills 36 12 100 136 180
python3 src/inspect_scene.py stills 48 214
python3 src/inspect_scene.py proxy 4
python3 src/measure.py proxy > notes/metrics.md
