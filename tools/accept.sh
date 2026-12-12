#!/usr/bin/env bash
# tools/accept.sh <task-id>: the ONLY way changes are committed to project/
set -euo pipefail
ID=${1:?usage: tools/accept.sh <task-id>}
OWN=tools/ownership.tsv
fail() { git reset -q -- project/ proposals/ 2>/dev/null || true; echo "REJECTED: $1"; exit 1; }

[ -f "$OWN" ] || fail "missing $OWN"
CHANGELOG=$(awk -F'\t' '!/^#/ && $2=="gate" {print $1; exit}' "$OWN")
[ -n "$CHANGELOG" ] || fail "no gate-owned changelog in $OWN"

[ -f "reviews/$ID-critic.md" ] || fail "no critic review"
head -1 "reviews/$ID-critic.md" | grep -q "^VERDICT: PASS" || fail "critic did not pass"
[ -f "reviews/$ID-cert.md" ]   || fail "no certifier review"

git add -A -- project/ proposals/
CHANGED=$(git diff --cached --name-only -- project/ proposals/)
[ -n "$CHANGED" ] || fail "nothing changed"

while IFS= read -r f; do
  owner=""
  while IFS=$'\t' read -r prefix o; do
    [[ -z "$prefix" || "$prefix" == \#* ]] && continue
    case "$f" in "$prefix"*) owner=$o; break ;; esac
  done < "$OWN"
  [ -n "$owner" ]        || fail "$f has no owner in $OWN"
  [ "$owner" != "gate" ] || fail "$f is written only by accept.sh"
  if [ "$owner" = "shared" ]; then
    cat results/$ID/*.files 2>/dev/null | grep -qxF "$f" || fail "$f not claimed by anyone"
  else
    grep -qxF "$f" "results/$ID/$owner.files" 2>/dev/null || fail "$f not claimed by $owner"
  fi
done <<< "$CHANGED"

if [ -f "results/$ID/designer.files" ] && grep -q '^project/' "results/$ID/designer.files"; then
  fail "designer claims changes in project/"
fi

echo "- $(date +%F) · task $ID · see tasks/$ID.md" >> "$CHANGELOG"
git add "$CHANGELOG"
git commit -qm "task $ID: accepted (critic PASS, certifier reviewed)"
echo "ACCEPTED $ID"
