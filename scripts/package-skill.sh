#!/bin/sh
# Build a skill zip for upload to claude.ai (Customize > Skills, or Settings > Capabilities).
# The zip holds one folder with SKILL.md directly inside it.
# Usage: scripts/package-skill.sh [--skill yontu|yontu-english] [OUTPUT.zip]
#   default skill: yontu, written to ./yontu-skill.zip
#   --skill yontu-english: english/yontu-english/ with its scripts/yontu link to
#   skills/yontu/scripts/yontu/ resolved into a copy, written to ./yontu-english-skill.zip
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
  zip -rq "$out" yontu -x '*.egg-info/*' '*/__pycache__/*' '*.pyc' '*.DS_Store'
else
  # -L resolves scripts/yontu, so the zip carries this commit's yontu as plain files.
  stage=$(mktemp -d)
  trap 'rm -rf "$stage"' EXIT
  cp -RL "$root/english/yontu-english" "$stage/yontu-english"
  cd "$stage"
  zip -rq "$out" yontu-english -x 'yontu-english/pyproject.toml' 'yontu-english/CHANGELOG.md' 'yontu-english/README.md' \
    'yontu-english/server.json' 'yontu-english/commands/*' 'yontu-english/dist/*' 'yontu-english/build/*' '*.egg-info/*' '*/__pycache__/*' '*.pyc' '*.DS_Store'
fi
echo "wrote $out"
