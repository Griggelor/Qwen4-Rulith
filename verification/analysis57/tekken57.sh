#!/usr/bin/env bash
set -euo pipefail
# Run from any directory. Pass a full pinned llama.cpp checkout as the first
# argument; its src/unicode.cpp must contain the Test57 change.
here=$(cd -- "$(dirname -- "$0")" && pwd)
root=${1:-"$here/../../.."}
root=$(cd -- "$root" && pwd)
source_dir="$root/src"
if [[ ! -f "$source_dir/unicode.cpp" ]]; then source_dir="$root/engine/src"; fi
include_dir="$source_dir"
# This workspace is a partial checkout; tmp/tekken holds the pinned headers and
# unicode-data.cpp fetched read-only from e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944.
if [[ ! -f "$include_dir/unicode-data.cpp" ]]; then include_dir="$root/tmp/tekken"; fi
build_dir=$(mktemp -d "$here/.tekken57.XXXXXXXX")
trap 'rm -rf "$build_dir"' EXIT
"${CXX:-c++}" -std=c++17 -O2 -I "$include_dir" "$here/tekken57.cpp" "$source_dir/unicode.cpp" "$include_dir/unicode-data.cpp" -o "$build_dir/tekken57"
"$build_dir/tekken57"
