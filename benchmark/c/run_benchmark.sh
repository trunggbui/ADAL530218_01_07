#!/usr/bin/env bash
# Run the C benchmark suite.
# Usage: ./run_benchmark.sh [--synthetic] [--special] [--real] [--all] [--verify]
#        (default: --synthetic --special)

set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# Build if binary is missing or sources are newer
if [ ! -f benchmark ] || [ benchmark.c -nt benchmark ] || [ algorithms.c -nt benchmark ]; then
    echo "[build] compiling..."
    make -s
    echo "[build] done"
fi

BIN_DIR="$SCRIPT_DIR/../data/synthetic_bin"
ARGS=("$@")

# Default to synthetic + special when no mode flag given
HAS_MODE=0
for a in "${ARGS[@]}"; do
    case "$a" in --synthetic|--special|--real|--all) HAS_MODE=1;; esac
done
if [ "$HAS_MODE" -eq 0 ]; then
    ARGS=(--synthetic --special)
fi

echo "[run] ./benchmark --bin-dir $BIN_DIR ${ARGS[*]}"
./benchmark --bin-dir "$BIN_DIR" "${ARGS[@]}" 2>&1 | tee "$SCRIPT_DIR/../../results/c_results.txt"
echo ""
echo "[done] results saved to benchmark/results/c_results.txt"
