#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for test in pp index gdp early; do
    g++ -pthread -std=c++17 -Wall -Wextra -Werror -O2 -fsanitize=undefined -fno-sanitize-recover=all "test_${test}67.cpp" -o "$tmp/$test"
    "$tmp/$test"
done
python3 calibrate67.py --self-test
python3 test_head67.py
python3 test_experts67.py
python3 report_experts67.py --self-test
python3 gpu_report67.py --self-test
python3 costs67.py --self-test
python3 test_mix67.py --sanitize
python3 test_field67_mix.py
python3 f0_67/test_f0_67.py
python3 ordinal67.py
