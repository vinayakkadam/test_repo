#!/usr/bin/env bash
# AIDLC testing checks for a pull request into dev.
# Usage: tools/aidlc-test/run_test_checks.sh [base-branch]   (default: origin/dev)
# Checks only what the pull request touches: the strategy, the SRs whose test files changed, runs, defects, reports.
set -u
BASE="${1:-origin/dev}"
PY="${PYTHON:-python3}"
T="tools/aidlc-test/test_tools.py"
fail=0

if [ ! -f docs/test/TEST-STRATEGY.md ]; then
  echo "No test strategy yet - testing checks skipped."
  exit 0
fi
changed=$(git diff --name-only "$BASE"...HEAD)

echo "== Test strategy =="
"$PY" "$T" strategy --check || fail=1

# SRs touched by this PR: test cases, data, scripts (IDs with hyphens or underscores), or the SR itself
srs=$(echo "$changed" | grep -oE '[A-Z][A-Z0-9]*[-_]SR[-_][0-9]{2}[-_][0-9]{3}' | tr '_' '-' | sort -u)
for sr in $srs; do
  if [ -f "docs/test/cases/$sr.md" ]; then
    echo "== $sr: test cases, data, scripts =="
    "$PY" "$T" cases "$sr" --check || fail=1
    if [ -f "docs/test/data/$sr/DATA.md" ]; then "$PY" "$T" data "$sr" --check || fail=1; fi
    "$PY" "$T" scripts "$sr" --check || fail=1
  fi
done

for run in $(echo "$changed" | grep -oE 'docs/test/runs/[A-Z][A-Z0-9]*-TR-[0-9]{3}' | sort -u); do
  echo "== Run $(basename "$run") =="
  "$PY" "$T" run "$(basename "$run")" --check || fail=1
done
for d in $(echo "$changed" | grep -oE 'docs/test/defects/[A-Z][A-Z0-9]*-DEF-[0-9]{3}\.md' | sort -u); do
  echo "== Defect $(basename "$d" .md) =="
  "$PY" "$T" defect "$(basename "$d" .md)" --check || fail=1
done
for r in $(echo "$changed" | grep -oE 'docs/test/reports/[A-Z][A-Z0-9]*-TSR-[0-9]{2}\.md' | sort -u); do
  echo "== Report $(basename "$r" .md) =="
  "$PY" "$T" report summary "$(basename "$r" .md)" --check || fail=1
done

[ "$fail" -eq 0 ] && echo "AIDLC testing checks: PASS" || echo "AIDLC testing checks: FAIL"
exit "$fail"
