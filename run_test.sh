#!/usr/bin/env bash
# JWT test: three runs, each in a fresh throwaway container, no published ports, a random signing key every run.
# Needs Docker. Each run takes about 30 seconds. Results go to ./out (the numbers we measured are in ./results).
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; OUT="$HERE/out"; mkdir -p "$OUT"
for n in 1 2 3; do
  docker run --rm -v "$HERE:/t:ro" -w /t python:3.14-slim sh -c 'pip install -q -r /t/requirements.txt >/dev/null 2>&1; cd /tmp && cp /t/app.py /t/run_test.py . && python run_test.py' > "$OUT/run$n.json" 2> "$OUT/run$n.err"
  echo "run $n: $(cat "$OUT/run$n.json")"
done
