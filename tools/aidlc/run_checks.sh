#!/usr/bin/env bash
# Runs the AIDLC checks for a pull request into dev.
# Usage: tools/aidlc/run_checks.sh [base-branch]   (default: origin/dev)
#
# The phase and stage come from docs/AIDLC-STATE.md (section 1, Current Position)
# as it is on the branch being checked, so CI needs no per-stage settings.
# AIDLC_PHASE / AIDLC_STAGE, if set, override them (for example to re-run an old check).
# Phase 3 inputs, passed by CI when available:
#   AIDLC_BRANCH    source branch of the pull request (default: the current branch)
#   AIDLC_PR_BODY   file holding the pull request description
#   AIDLC_COVERAGE  LCOV (or Cobertura with methods) coverage report
# PYTHON           Python command (default: python3; on Windows runners: py)
set -u
BASE="${1:-origin/dev}"
PY="${PYTHON:-python3}"
HERE="$(cd "$(dirname "$0")" && pwd)"
fail=0

if ! POS=$("$PY" "$HERE/id_registry.py" position) && [ -z "${AIDLC_PHASE:-}" ]; then
  echo "Fix 'Current phase' and 'Current stage' in docs/AIDLC-STATE.md section 1 (for example '1 - Requirements' and 'Stage 2')."
  fail=1
fi
read -r POS_PHASE POS_STAGE <<EOF
$POS
EOF
PHASE="${AIDLC_PHASE:-${POS_PHASE:-0}}"
STAGE="${AIDLC_STAGE:-${POS_STAGE:-1}}"
SRC="docs/AIDLC-STATE.md"
if [ -n "${AIDLC_PHASE:-}${AIDLC_STAGE:-}" ]; then SRC="AIDLC_PHASE / AIDLC_STAGE override"; fi
echo "== Position: phase $PHASE, stage $STAGE (from $SRC) =="

echo "== Template checks on changed AIDLC documents (base: $BASE) =="
changed=$(git diff --name-only --diff-filter=AM "$BASE"...HEAD -- 'docs/*.md')
if [ -z "$changed" ]; then
  echo "No AIDLC documents changed."
fi
for f in $changed; do
  if head -1 "$f" | grep -q 'AIDLC-TEMPLATE:'; then
    "$PY" "$HERE/check_template.py" --artifact "$f" || fail=1
  fi
done

BRANCH="${AIDLC_BRANCH:-$(git rev-parse --abbrev-ref HEAD)}"
IDPHASE="$PHASE"
if [ "$IDPHASE" -lt 1 ]; then IDPHASE=1; fi
if [ "$PHASE" -ge 3 ]; then IDPHASE=2; STAGE=3; fi
echo "== ID registry and trace-back check (phase $IDPHASE, stage $STAGE) =="
if [ "$PHASE" -ge 3 ] && echo "$BRANCH" | grep -q '^feature/'; then
  echo "Feature branch in Phase 3 - generated planning files are refreshed on dev; skipped."
elif [ -f docs/specs/ID-REGISTRY.md ]; then
  "$PY" "$HERE/id_registry.py" check --phase "$IDPHASE" --stage "$STAGE" || fail=1
else
  echo "No ID registry yet - Phase 0 checks (project initiation, codebase baseline, gates)."
  "$PY" "$HERE/id_registry.py" phase0 || fail=1
fi

if [ "$PHASE" -ge 3 ]; then
  echo "== Phase 3 checks (branch $BRANCH) =="
  "$PY" "$HERE/sr.py" check || fail=1
  "$PY" "$HERE/sr.py" ci --branch "$BRANCH" \
      ${AIDLC_PR_BODY:+--pr-body "$AIDLC_PR_BODY"} \
      ${AIDLC_COVERAGE:+--coverage-report "$AIDLC_COVERAGE"} || fail=1
fi

if [ "$fail" -eq 0 ]; then echo "AIDLC checks: PASS"; else echo "AIDLC checks: FAIL"; fi
exit "$fail"
