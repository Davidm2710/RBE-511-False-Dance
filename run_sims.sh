#!/usr/bin/env bash
# Python file requires pandas: pip install pandas
# Make executable: chmod +x run_sims.sh
# usage: ./run_sims.sh <num_runs> [parallel_jobs] 
# defaults to using all available threads for parallelization

set -euo pipefail
N=${1:-20}
JOBS=${2:-$(nproc)}          
OUT=results; mkdir -p "$OUT"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 1. compile once (add -I <path> if vec2.bzz isn't found)
bzzc -b main.bo -d main.bdb main.bzz

# 2. run all seeds in parallel
seq 1 "$N" | xargs -P "$JOBS" -I{} sh -c '
  sed "s/random_seed=\"[0-9]*\"/random_seed=\"{}\"/" arena.argos > '"$OUT"'/arena_{}.argos
  argos3 -c '"$OUT"'/arena_{}.argos -z > '"$OUT"'/run_{}.log 2>&1
'

# 3. parse FINAL lines after everything has finished
echo "seed,id,choice,location" > "$OUT/final.csv"
for seed in $(seq 1 "$N"); do
  sed 's/\x1b\[[0-9;]*m//g' "$OUT/run_$seed.log" \
    | grep '^FINAL,' | tr -d ' ' | sed "s/^FINAL,/$seed,/" >> "$OUT/final.csv"
done

# 4. per-seed summary (lost / green / red + final locations)
python3 "$HERE/summarize.py" "$OUT/final.csv" "$OUT/summary.csv"
