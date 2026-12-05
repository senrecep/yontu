#!/bin/sh
# Build a skill zip for upload to claude.ai (Customize > Skills, or Settings > Capabilities).
# The zip holds one folder with SKILL.md directly inside it.
# Usage: scripts/package-skill.sh [--skill yontu|yontu-english] [OUTPUT.zip]
#   default skill: yontu, written to ./yontu-skill.zip
#   --skill yontu-english: english/yontu-english/ plus a copy of skills/yontu/scripts/yontu/
#   as yontu-english/scripts/yontu/, written to ./yontu-english-skill.zip
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
skill=yontu
if [ "${1:-}" = "--skill" ]; then
  [ $# -ge 2 ] || { echo "usage: $0 [--skill yontu|yontu-english] [OUTPUT.zip]" >&2; exit 2; }
  skill=$2
  shift 2
fi
case $skill in
  yontu|yontu-english) ;;
  *) echo "unknown skill: $skill (yontu or yontu-english)" >&2; exit 2 ;;
esac
out=${1:-$skill-skill.zip}
case $out in /*) ;; *) out=$(pwd)/$out ;; esac

command -v zip >/dev/null 2>&1 || { echo "zip not found" >&2; exit 1; }
rm -f "$out"
if [ "$skill" = yontu ]; then
  cd "$root/skills"
  zip -rq "$out" yontu -x '*/__pycache__/*' '*.pyc' '*.DS_Store'
else
  # The yontu copy lives only in the zip, built from the same commit.
  stage=$(mktemp -d)
  trap 'rm -rf "$stage"' EXIT
  cp -R "$root/english/yontu-english" "$stage/yontu-english"
  cp -R "$root/skills/yontu/scripts/yontu" "$stage/yontu-english/scripts/yontu"
  cd "$stage"
  zip -rq "$out" yontu-english -x 'yontu-english/pyproject.toml' 'yontu-english/CHANGELOG.md' 'yontu-english/README.md' \
    'yontu-english/server.json' 'yontu-english/dist/*' 'yontu-english/build/*' '*.egg-info/*' '*/__pycache__/*' '*.pyc' '*.DS_Store'
fi
echo "wrote $out"
