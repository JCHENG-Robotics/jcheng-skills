#!/usr/bin/env bash
# Repository gate for jcheng-skills. Run locally or from CI:
#
#   bash scripts/check_repo_gate.sh
#
# It looks at tracked files and at new files that are not ignored. It touches no robot or device.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

fail() { printf 'GATE FAIL: %s\n' "$*" >&2; exit 1; }
step() { printf '== %s\n' "$*"; }
repo_files() { git -c core.quotePath=off ls-files --cached --others --exclude-standard "$@"; }

step "secrets"
rc=0
hits="$(git grep --untracked -IlE 'ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----')" || rc=$?
# 1 is "no match"; anything else is a hit or a failed scan.
[[ "$rc" -eq 1 ]] || fail "possible secret material (git grep rc=$rc): $hits"

# A sourced ROS setup injects pytest plugins that break or silently skip this
# suite; these tests need no ROS.
unset PYTHONPATH

step "no weights, recordings, run data or env files"
bad="$(repo_files | grep -E '\.(pt|onnx|engine|bag|mcap|db3|env)$' || true)"
[[ -z "$bad" ]] || fail "keep these outside the repository:"$'\n'"$bad"

step "shell syntax"
repo_files '*.sh' | while IFS= read -r f; do bash -n "$f" || fail "bash -n $f"; done

step "schema self-check"
PYTHONPATH=src python3 - <<'PY'
from jcheng_skills.schema import check_all_schemas

problems = check_all_schemas()
if problems:
    raise SystemExit("\n".join(problems))
print("all schemas are valid Draft 2020-12 documents")
PY

step "catalog validation"
PYTHONPATH=src python3 -m jcheng_skills validate --root .
PYTHONPATH=src python3 -m jcheng_skills list --root .

step "capability matching"
PYTHONPATH=src python3 -m jcheng_skills compatibility --root .

step "mock runs"
while read -r skill binding fixture; do
    printf -- '-- %s / %s\n' "$skill" "$binding"
    PYTHONPATH=src python3 -m jcheng_skills test-mock --root . \
        --skill "$skill" --binding "$binding" --invocation "$fixture"
done <<'EOF'
manipulation.pick binding.mock.armpi5 tests/fixtures/invocations/pick_armpi5_small_object.yaml
manipulation.pick binding.mock.piper6 tests/fixtures/invocations/pick_piper6_wide_object.yaml
manipulation.transport binding.mock.piper6 tests/fixtures/invocations/transport_piper6_segment.yaml
manipulation.move_to_pose binding.mock.piper6 tests/fixtures/invocations/move_to_pose_piper6.yaml
manipulation.place binding.mock.piper6 tests/fixtures/invocations/place_piper6_target.yaml
precision.align binding.mock.armpi5 tests/fixtures/invocations/align_armpi5_inside_tolerance.yaml
precision.insert binding.mock.piper6 tests/fixtures/invocations/insert_piper6_clearance_ok.yaml
verification.verify_insertion binding.mock.piper6 tests/fixtures/invocations/verify_piper6_seated.yaml
verification.verify_grasp binding.mock.piper6 tests/fixtures/invocations/verify_grasp_piper6_close58.yaml
verification.verify_retention binding.mock.piper6 tests/fixtures/invocations/verify_retention_piper6_retained.yaml
recovery.retreat binding.mock.armpi5 tests/fixtures/invocations/retreat_armpi5_clear_contact.yaml
EOF

step "traditional provider runs"
for row in \
    "precision.align binding.mock.armpi5 tests/fixtures/invocations/align_armpi5_inside_tolerance.yaml" \
    "verification.verify_insertion binding.mock.piper6 tests/fixtures/invocations/verify_piper6_seated.yaml" \
    "verification.verify_grasp binding.mock.piper6 tests/fixtures/invocations/verify_grasp_piper6_close58.yaml"; do
    set -- $row
    printf -- '-- %s / %s\n' "$1" "$2"
    PYTHONPATH=src python3 -m jcheng_skills test-provider --root . \
        --skill "$1" --binding "$2" --provider traditional.geometric --invocation "$3"
done
# An admitted insertion is UNKNOWN, not a success: the offline provider did not
# execute or observe it. This run must exit 1 and carry the explicit code.
set +e
insert_output=$(PYTHONPATH=src python3 -m jcheng_skills test-provider --root . \
    --skill precision.insert --binding binding.mock.piper6 \
    --provider traditional.geometric \
    --invocation tests/fixtures/invocations/insert_piper6_clearance_ok.yaml 2>&1)
insert_code=$?
set -e
[[ $insert_code -eq 1 ]] || fail "traditional insert must exit 1 (unknown), got $insert_code"
grep -q physical_outcome_not_observed <<<"$insert_output" \
    || fail "traditional insert did not report physical_outcome_not_observed"

step "replay manifest"
python3 scripts/build_replay_manifest.py --check

step "replay regression"
PYTHONPATH=src python3 -m jcheng_skills replay --root . verify \
    --provider traditional.geometric

step "tests"
python3 -m pytest -q

step "relative links"
repo_files '*.md' | python3 -c '
import re, sys
from pathlib import Path

broken = []
for name in sys.stdin.read().splitlines():
    doc = Path(name)
    if not doc.is_file():
        continue
    for target in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
        path = target.split("#", 1)[0].split("?", 1)[0]
        if path and not re.match(r"[a-z]+:", target) and not (doc.parent / path).exists():
            broken.append(f"{name}: {target}")
sys.exit("broken relative links:\n" + "\n".join(broken) if broken else 0)
'

step "gate OK"
