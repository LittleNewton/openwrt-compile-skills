#!/usr/bin/env bash
# Create symlinks from an OpenWrt repository into this skill store.
#
# Usage: ./bootstrap.sh [/path/to/openwrt-repo]
# Default target: sibling directory named 'openwrt'

set -euo pipefail

STORE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OPENWRT="${1:-${STORE}/../openwrt}"
OPENWRT="$(cd "${OPENWRT}" && pwd)"

die() { echo "[ERROR] $*" >&2; exit 1; }

link() {
  local target="$1" dst="$2"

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

echo "Skill store : ${STORE}"
echo "OpenWrt root: ${OPENWRT}"
echo

[[ -f "${OPENWRT}/Makefile" && -f "${OPENWRT}/rules.mk" ]] || \
  die "${OPENWRT} does not look like an OpenWrt repository root"

link "${STORE}/claude/skills"        "${OPENWRT}/skills"
link "${STORE}/claude/CLAUDE.md"    "${OPENWRT}/CLAUDE.md"
link "${STORE}/agents/AGENTS.md"    "${OPENWRT}/AGENTS.md"

echo
echo "Done. Verify with:"
echo "  ls -la ${OPENWRT}/skills"
echo "  cat ${OPENWRT}/CLAUDE.md"
