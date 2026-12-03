#!/usr/bin/env bash
# Install the Engineering Quality & Security Framework into one project.
#
# Usage:
#   ./install.sh <path-to-project-root>
#
# Copies everything (policies, checklists, standards, templates, architecture,
# quality-gates, backend-spring, frontend-angular, .claude/skills) into the
# target project, and only creates project/project-profile.yml and CLAUDE.md
# if they do not already exist there (never overwrites a project's own
# decisions). Safe to re-run to update: skills and reference docs are
# refreshed, project-profile.yml and CLAUDE.md are left untouched if present.

set -euo pipefail

REPO_URL="https://github.com/suprac0de/engineering-standards.git"
TARGET="${1:-}"

if [ -z "$TARGET" ]; then
  echo "Usage: $0 <path-to-project-root>"
  exit 1
fi

[ -d "$TARGET" ] || { echo "Target directory not found: $TARGET"; exit 1; }

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

git clone --depth 1 "$REPO_URL" "$TMP/fw" >/dev/null

mkdir -p "$TARGET/.claude/skills"
cp -r "$TMP/fw/.claude/skills/." "$TARGET/.claude/skills/"

for dir in policies checklists standards templates architecture quality-gates backend-spring frontend-angular; do
  mkdir -p "$TARGET/$dir"
  cp -r "$TMP/fw/$dir/." "$TARGET/$dir/"
done

mkdir -p "$TARGET/project"
if [ ! -f "$TARGET/project/project-profile.yml" ]; then
  cp "$TMP/fw/project/project-profile.yml" "$TARGET/project/project-profile.yml"
  echo "Created project/project-profile.yml — fill it with this project's real versions, data classification and ownership before using the skills."
else
  echo "project/project-profile.yml already exists — left untouched."
fi

if [ ! -f "$TARGET/CLAUDE.md" ]; then
  cp "$TMP/fw/CLAUDE.md" "$TARGET/CLAUDE.md"
  echo "Created CLAUDE.md."
else
  echo "CLAUDE.md already exists — left untouched. Merge manually with $REPO_URL's CLAUDE.md; do not overwrite existing project decisions."
fi

echo "Done. Installed into: $TARGET"
