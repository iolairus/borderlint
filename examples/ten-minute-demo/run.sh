#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 1 ]; then
  echo "usage: $0 <output-dir>" >&2
  exit 2
fi

case "$1" in
  /*) out=$1 ;;
  *) out=$PWD/$1 ;;
esac
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd "$root"
mkdir -p "$out"

python_bin=${PYTHON:-python3}
profile=${PROFILE:-hkma}
demo_home=${DEMO_HOME:-hk}
case "$profile:$demo_home" in
  hkma:hk | mas:sg | pcpd:hk | oaic:au) ;;
  *)
    echo "unsupported PROFILE/DEMO_HOME pair: $profile/$demo_home" >&2
    echo "use hkma/hk, mas/sg, pcpd/hk, or oaic/au" >&2
    exit 2
    ;;
esac

sample=examples/gba-resident-app
providers=(--providers "$sample/internal-endpoints.json")
export SOURCE_DATE_EPOCH=0

expect_violation() {
  set +e
  "$@"
  rc=$?
  set -e
  if [ "$rc" -ne 1 ]; then
    echo "expected policy violation exit 1, got $rc" >&2
    if [ "$rc" -eq 0 ]; then
      return 1
    fi
    return "$rc"
  fi
}

printf '\n== 1. Inventory and remediation ==\n'
"$python_bin" -m borderlint scan "$sample" "${providers[@]}" --explain | tee "$out/inventory.txt"

printf '\n== 2. Create the %s starter policy ==\n' "$profile"
"$python_bin" -m borderlint init "$sample" --home "$demo_home" \
  --classes customer-pii,non-pii --profile "$profile" \
  --output "$out/starter-policy.json" --force

printf '\n== 3. Enforce the reviewed Hong Kong customer-PII policy ==\n'
expect_violation "$python_bin" -m borderlint scan "$sample" "${providers[@]}" \
  --policy "$sample/residency-hk.json" --classification customer-pii --explain \
  | tee "$out/policy-report.txt"

expect_violation "$python_bin" -m borderlint scan "$sample" "${providers[@]}" \
  --policy "$sample/residency-hk.json" --classification customer-pii --format sarif \
  > "$out/report.sarif"
"$python_bin" -m borderlint scan "$sample" "${providers[@]}" \
  --policy "$sample/residency-hk.json" --classification customer-pii --format evidence \
  > "$out/evidence.md"
"$python_bin" -c 'from pathlib import Path; import sys; p = Path(sys.argv[1]); p.write_text(p.read_text(encoding="utf-8").rstrip("\n") + "\n", encoding="utf-8")' \
  "$out/evidence.md"
"$python_bin" -m borderlint scan "$sample" "${providers[@]}" \
  --policy "$sample/residency-hk.json" --classification customer-pii --format html \
  > "$out/report.html"

for report in inventory.txt starter-policy.json policy-report.txt report.sarif evidence.md report.html; do
  if [ ! -s "$out/$report" ]; then
    echo "missing or empty report: $out/$report" >&2
    exit 1
  fi
done

printf '\nDemo complete. The policy violations above are intentional.\n'
printf 'Review the reports in %s\n' "$out"
printf 'Next: copy github-actions-sarif.yml for PR annotations or install the Claude Code plugin.\n'
