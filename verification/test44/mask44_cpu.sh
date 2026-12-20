#!/usr/bin/env bash
set -eu
# Pass the patched llama.cpp checkout as the first argument.
source_dir=$(cd "${1:?usage: mask44_cpu.sh /path/to/merged}" && pwd)
case_dir=$(cd "$(dirname "$0")" && pwd)
temp_root=${TMPDIR:-$PWD}
[ -d "$temp_root" ] || temp_root=$PWD
work_dir=$(mktemp -d "$temp_root/mask44.XXXXXXXX")
trap 'rm -rf "$work_dir"' EXIT
cxx=${CXX:-g++}
"$cxx" -std=c++17 -O1 -ffunction-sections -fdata-sections -I"$source_dir/ggml/include" -I"$source_dir/ggml/src" -I"$source_dir/ggml/src/ggml-cpu" -c "$source_dir/ggml/src/ggml-cpu/ops.cpp" -o "$work_dir/ops.o"
"$cxx" -std=c++17 -O1 -ffunction-sections -fdata-sections -I"$source_dir/ggml/include" -I"$source_dir/ggml/src" -I"$source_dir/ggml/src/ggml-cpu" "$case_dir/mask44_cpu.cpp" "$case_dir/mask44_stubs.cpp" "$work_dir/ops.o" -Wl,--gc-sections -o "$work_dir/test"
"$work_dir/test"
