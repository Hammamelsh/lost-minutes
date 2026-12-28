#!/usr/bin/env bash
# Copy the warehouse for the arrival evaluation, only where the disk has room for it.
#
# Run by lost-minutes-refresh while the collector is stopped, so the copy is consistent. The evaluation deletes the copy
# when it ends. Skipping is not a failure: the timetable rebuild has already succeeded by this step, and without a copy
# the evaluation does not run (its ConditionPathExists).
#
#   LM_ROOT        where the app is (default /srv/lost-minutes/app)
#   LM_RESERVE_MB  what must stay free after the copy (default 6000)
set -euo pipefail
ROOT="${LM_ROOT:-/srv/lost-minutes/app}"
RESERVE="${LM_RESERVE_MB:-6000}"
SOURCE="$ROOT/data/warehouse/lost-minutes.duckdb"
TARGET="$ROOT/data/evaluation/snapshot.duckdb"
rm -f "$TARGET" "$TARGET.wal"
need=$(( $(stat -c %s "$SOURCE") / 1000000 ))
free=$(( $(df -P -B1 "$ROOT/data" | awk 'NR==2 {print $4}') / 1000000 ))
if (( free < need + RESERVE )); then
  echo "snapshot skipped: ${free} MB free, the copy needs ${need} MB and ${RESERVE} MB must stay free"
  exit 0
fi
cp "$SOURCE" "$TARGET"
echo "snapshot: ${need} MB copied, $(( free - need )) MB left free"
