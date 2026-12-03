#!/usr/bin/env bash
# Install the Engineering Quality & Security Framework either into one project,
# or its skills globally for every project on this machine.
#
# Usage:
#   ./install.sh project <path-to-project-root>   # copy framework + skills into one project
#   ./install.sh global                            # install skills for every project (~/.claude/skills)
#
# Project-level install copies everything (policies, checklists, standards,
# templates, architecture, quality-gates, backend-spring, frontend-angular,
# .claude/skills) into the target project, and only creates
# project/project-profile.yml and CLAUDE.md if they do not already exist
# there (never overwrites a project's own decisions).
#
# Global install only copies .claude/skills/* into ~/.claude/skills, so the
# skills become available in every project you open with Claude Code. Each
# project still needs its own policies/checklists/project-profile.yml for the
# skills to read (run this script in "project" mode per project too, or copy
# those folders manually).

set -euo pipefail

REPO_URL="https://github.com/suprac0de/engineering-standards.git"
MODE="${1:-}"
TARGET="${2:-.}"

usage() {
  echo "Usage:"
  echo "  $0 project <path-to-project-root>"
  echo "  $0 global"
  exit 1
}

[ -n "$MODE" ] || usage

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

git clone --depth 1 "$REPO_URL" "$TMP/fw" >/dev/null

case "$MODE" in
  project)
    [ -d "$TARGET" ] || { echo "Target directory not found: $TARGET"; exit 1; }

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
      echo "CLAUDE.md already exists — left untouched. Merge manually with $TMP/fw/CLAUDE.md before it is deleted, or re-run and inspect $REPO_URL directly; do not overwrite existing project decisions."
    fi

    echo "Done. Installed into: $TARGET"
    ;;
  global)
    GLOBAL_SKILLS="${HOME}/.claude/skills"
    mkdir -p "$GLOBAL_SKILLS"
    cp -r "$TMP/fw/.claude/skills/." "$GLOBAL_SKILLS/"
    echo "Skills installed globally in $GLOBAL_SKILLS — available in every project opened with Claude Code."
    echo "Reminder: each project still needs its own policies/checklists/project-profile.yml for the skills to read."
    echo "Run '$0 project <path>' per project for that part, or copy those folders manually."
    ;;
  *)
    usage
    ;;
esac
