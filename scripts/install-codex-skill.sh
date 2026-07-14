#!/usr/bin/env sh
set -eu

force=0
if [ "${1:-}" = "--force" ]; then
  force=1
elif [ "$#" -gt 0 ]; then
  echo "Usage: $0 [--force]" >&2
  exit 2
fi

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
source_dir="$repo_root/skills/auditable-synthetic-data"
codex_home="${CODEX_HOME:-$HOME/.codex}"
target="$codex_home/skills/auditable-synthetic-data"

if [ ! -d "$source_dir" ]; then
  echo "Skill source not found: $source_dir" >&2
  exit 1
fi
if [ -e "$target" ]; then
  if [ "$force" -ne 1 ]; then
    echo "Skill already exists at $target. Re-run with --force to replace it." >&2
    exit 1
  fi
  rm -rf -- "$target"
fi

mkdir -p -- "$(dirname -- "$target")"
cp -R -- "$source_dir" "$target"
echo "Installed auditable-synthetic-data at $target"
