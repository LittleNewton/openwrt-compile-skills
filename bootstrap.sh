#!/usr/bin/env bash
# Manage symlinks between this skill store and an OpenWrt repository.
#
# Usage:
#   ./bootstrap.sh [--clean] [/path/to/openwrt-repo]
#
# Without --clean: create symlinks (prompts before overwriting non-symlinks).
# With    --clean: remove only symlinks that point exactly into this store.
#                  Real files and foreign symlinks are never touched.
#
# Default target repo: sibling directory named 'openwrt'

set -euo pipefail

STORE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE=link
OPENWRT_ARG=""

while (( $# )); do
  case "$1" in
    --clean) MODE=clean; shift ;;
    *)       OPENWRT_ARG="$1"; shift ;;
  esac
done

OPENWRT="${OPENWRT_ARG:-${STORE}/../openwrt}"
OPENWRT="$(cd "${OPENWRT}" && pwd)"

die() { echo "[ERROR] $*" >&2; exit 1; }

[[ -f "${OPENWRT}/Makefile" && -f "${OPENWRT}/rules.mk" ]] || \
  die "${OPENWRT} does not look like an OpenWrt repository root"

echo "Skill store : ${STORE}"
echo "OpenWrt root: ${OPENWRT}"
echo

# Each entry is "store-source:repo-destination"
# .claude/skills/ is where Claude Code loads skills; skills/ at root is for Codex/other agents.
LINKS=(
  "${STORE}/skills:${OPENWRT}/.claude/skills"
  "${STORE}/skills:${OPENWRT}/skills"
  "${STORE}/index.md:${OPENWRT}/CLAUDE.md"
  "${STORE}/index.md:${OPENWRT}/AGENTS.md"
)

do_link() {
  local target="$1" dst="$2"

  mkdir -p "$(dirname "${dst}")"

  if [[ -L "${dst}" ]]; then
    rm "${dst}"
  elif [[ -e "${dst}" ]]; then
    echo "[WARN] ${dst} exists and is not a symlink"
    read -r -p "  Remove it and create the symlink? [y/N] " answer
    [[ "${answer}" =~ ^[Yy]$ ]] || { echo "[SKIP] leaving ${dst} unchanged"; return; }
    rm -rf "${dst}"
  fi

  ln -sf "${target}" "${dst}"
  echo "[OK]   $(basename "${dst}") -> ${target}"
}

do_unlink() {
  local target="$1" dst="$2"

  if [[ ! -L "${dst}" ]]; then
    echo "[SKIP] ${dst} is not a symlink — not touching"
    return
  fi

  local actual
  actual="$(readlink "${dst}")"
  if [[ "${actual}" != "${target}" ]]; then
    echo "[SKIP] ${dst} -> ${actual} (expected ${target}) — not touching"
    return
  fi

  rm "${dst}"
  echo "[OK]   removed ${dst}"
}

for entry in "${LINKS[@]}"; do
  target="${entry%%:*}"
  dst="${entry##*:}"
  if [[ "${MODE}" == clean ]]; then
    do_unlink "${target}" "${dst}"
  else
    do_link "${target}" "${dst}"
  fi
done

echo
if [[ "${MODE}" == clean ]]; then
  echo "Clean done."
else
  echo "Bootstrap done. Verify with:"
  echo "  ls -la ${OPENWRT}/skills"
  echo "  cat ${OPENWRT}/CLAUDE.md"
fi
