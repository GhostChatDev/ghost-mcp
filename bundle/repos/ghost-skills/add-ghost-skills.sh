#!/usr/bin/env bash
# Copies skills from this repository into a project of yours, where an agent finds them.
#
#   git clone https://github.com/GhostChatDev/ghost-skills
#   ghost-skills/add-ghost-skills.sh <your project> [--only name,name] [--dest <folder>]
#
#   --only   only these skills, or whole packs (default: all)       e.g. --only 3-motion,pdf-files
#   --dest   where in the project (default: .claude/skills)
set -euo pipefail
from="$(cd "$(dirname "$0")" && pwd)/skills"; target=""; only=""; dest=".claude/skills"
while [ $# -gt 0 ]; do
  case "$1" in
    --only) only="${2:?--only needs names}"; shift 2 ;;
    --dest) dest="${2:?--dest needs a folder}"; shift 2 ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    -*) echo "Unknown option: $1" >&2; exit 1 ;;
    *) target="$1"; shift ;;
  esac
done
[ -n "$target" ] && [ -d "$target" ] || { echo "Say which project folder: add-ghost-skills.sh <folder>" >&2; exit 1; }
found=" "; copied=0
while IFS= read -r file; do
  dir="$(dirname "$file")"; name="$(basename "$dir")"; pack="$(basename "$(dirname "$dir")")"
  if [ -n "$only" ]; then case ",$only," in *",$name,"*) found="$found$name " ;; *",$pack,"*) found="$found$pack " ;; *) continue ;; esac; fi
  to="$target/$dest/$name"
  if [ -e "$to" ]; then echo "kept  $name (is there already)"; continue; fi
  mkdir -p "$target/$dest"; cp -R "$dir" "$to"; echo "ok    $name"; copied=$((copied + 1))
done < <(find "$from" -name SKILL.md | sort)
if [ -n "$only" ]; then for n in ${only//,/ }; do case "$found" in *" $n "*) ;; *) echo "Not here: $n" >&2; exit 1 ;; esac; done; fi
echo "Copied $copied skills to $target/$dest"
