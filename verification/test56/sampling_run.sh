#!/usr/bin/env bash
set -euo pipefail
src="$(realpath "$1")"
objects="$(realpath "$2")"
base="$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
incs=(-I"$src/include" -I"$src/common" -I"$src/ggml/include" -I"$src/src" -I"$src/ggml/src")
flags=(-std=c++17 -O1 -ffunction-sections -fdata-sections)
g++ "${flags[@]}" "${incs[@]}" -c "$src/src/llama-sampler.cpp" -o "$tmp/llama-sampler.o"
g++ "${flags[@]}" "${incs[@]}" "$base/sampling_exact.cpp" "$tmp/llama-sampler.o" "$objects"/*.o -Wl,--gc-sections -pthread -ldl -o "$tmp/sampling_exact"
"$tmp/sampling_exact"
