#!/usr/bin/env bash
# Repository gate for jcheng-skills. Run locally or from CI; it touches no
# robot, no device, no DDS graph and no network service.
#
#   bash scripts/check_repo_gate.sh
#
# It checks: required files, no LICENSE, shell/Python syntax, the no-hardware
# boundary, secret/weight scans, the eight schemas, the registered catalog,
# capability matching, every mock fixture, the test suite and documentation
# links.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

fail() { printf 'GATE FAIL: %s\n' "$*" >&2; exit 1; }
step() { printf '== %s\n' "$*"; }

step "required files"
while IFS= read -r path; do
    [[ -e "$path" ]] || fail "missing $path"
done <<'EOF'
README.md
README.zh-CN.md
ROADMAP.md
CHANGELOG.md
ACCEPTANCE.md
VERSION
LICENSE-REVIEW.md
SCHEMA_OWNERSHIP.md
capability.yaml
pyproject.toml
.github/CODEOWNERS
.github/workflows/ci.yml
docs/ARCHITECTURE.md
docs/ARCHITECTURE_AUDIT_20261205.md
docs/ADMISSION_PLAN.md
docs/SKILL_MODEL.md
docs/PROVIDER_CONTRACT.md
docs/SOURCE_OF_TRUTH.md
docs/DEPENDENCIES.md
docs/SAFETY_BOUNDARIES.md
docs/CROSS_EMBODIMENT.md
docs/LAB_REFERENCE.md
docs/BENCHMARK_INTEGRATION.md
docs/adr/0001-skills-layer-and-authority.md
docs/adr/0002-repo-local-skill-contract.md
registry/README.md
registry/skills.yaml
registry/providers.yaml
registry/bindings.yaml
skills/README.md
skills/manipulation/pick.yaml
skills/manipulation/transport.yaml
skills/precision/align.yaml
skills/precision/insert.yaml
skills/verification/verify_insertion.yaml
skills/recovery/retreat.yaml
profiles/README.md
profiles/embodiments/mock.embodiment.armpi5.yaml
profiles/embodiments/mock.embodiment.piper6.yaml
profiles/bindings/binding.mock.armpi5.yaml
profiles/bindings/binding.mock.piper6.yaml
profiles/bindings/binding.mock.armpi_arm_only.yaml
schemas/skill-definition.v1.schema.json
schemas/skill-registry.v1.schema.json
schemas/provider-registry.v1.schema.json
schemas/binding-registry.v1.schema.json
schemas/embodiment-binding.v1.schema.json
schemas/embodiment-profile.v1.schema.json
schemas/skill-invocation.v1.schema.json
schemas/skill-result.v1.schema.json
src/jcheng_skills/__init__.py
src/jcheng_skills/__main__.py
src/jcheng_skills/bindings.py
src/jcheng_skills/capability.py
src/jcheng_skills/cli.py
src/jcheng_skills/errors.py
src/jcheng_skills/evidence.py
src/jcheng_skills/hashing.py
src/jcheng_skills/loader.py
src/jcheng_skills/model.py
src/jcheng_skills/providers.py
src/jcheng_skills/registry.py
src/jcheng_skills/results.py
src/jcheng_skills/schema.py
src/jcheng_skills/validation.py
tests/test_capability.py
tests/test_cli.py
tests/test_contract.py
tests/test_dependencies.py
tests/test_docs.py
tests/test_evidence.py
tests/test_hashing.py
tests/test_invocation.py
tests/test_mock_provider.py
tests/test_no_hardware.py
tests/test_registry.py
tests/test_results.py
tests/test_schemas.py
tests/test_skill_content.py
tests/fixtures/invocations/pick_armpi5_small_object.yaml
tests/fixtures/invocations/pick_piper6_wide_object.yaml
tests/fixtures/invocations/transport_piper6_segment.yaml
tests/fixtures/invocations/align_armpi5_inside_tolerance.yaml
tests/fixtures/invocations/insert_piper6_clearance_ok.yaml
tests/fixtures/invocations/verify_piper6_seated.yaml
tests/fixtures/invocations/retreat_armpi5_clear_contact.yaml
evidence/README.md
evidence/20261205_m0_m3_scaffold/README.md
scripts/check_repo_gate.sh
EOF

step "no LICENSE before the review closes"
[[ ! -e LICENSE ]] || fail "LICENSE must not exist before the license review closes"

step "shell syntax"
while IFS= read -r script; do
    bash -n "$script" || fail "bash -n $script"
done < <(find scripts -name '*.sh' -type f | sort)

step "python syntax"
python3 -m compileall -q src tests

step "no hardware, DDS, device or execution access"
python3 -m pytest -q tests/test_no_hardware.py

step "secret scan"
if grep -rInE \
        'ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' \
        --exclude-dir=.git --exclude-dir=.venv --exclude-dir=__pycache__ \
        --exclude='check_repo_gate.sh' . >/dev/null 2>&1; then
    fail "possible secret material found"
fi
if find . -path ./.git -prune -o -path ./.venv -prune -o \
        -name '*.env' -print | grep -q .; then
    fail "*.env files must stay outside the repository"
fi
if find . -path ./.git -prune -o -path ./.venv -prune -o \
        \( -name '*.pt' -o -name '*.onnx' -o -name '*.engine' \
        -o -name '*.bag' -o -name '*.db3' -o -name '*.mcap' \) \
        -print | grep -q .; then
    fail "model weights and recorded bags must stay outside the repository"
fi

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
precision.align binding.mock.armpi5 tests/fixtures/invocations/align_armpi5_inside_tolerance.yaml
precision.insert binding.mock.piper6 tests/fixtures/invocations/insert_piper6_clearance_ok.yaml
verification.verify_insertion binding.mock.piper6 tests/fixtures/invocations/verify_piper6_seated.yaml
recovery.retreat binding.mock.armpi5 tests/fixtures/invocations/retreat_armpi5_clear_contact.yaml
EOF

step "tests"
python3 -m pytest -q

step "documentation links"
python3 -m pytest -q tests/test_docs.py

step "gate OK"
