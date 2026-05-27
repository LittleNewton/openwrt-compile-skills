#!/usr/bin/env python3

"""
Preview or apply OpenWrt target-switch cleanup.

Modes:
  minimal (default) — required for correctness:
      tmp/                                         (buildroot metadata cache)
      bin/targets/<NEW_BOARD>/<NEW_SUB>/           (this target's image output dir)

  full — disk reclamation, requires --old-arch or --old-config:
      everything in minimal, plus:
      build_dir/toolchain-<OLD_ARCH>*
      build_dir/target-<OLD_ARCH>*
      staging_dir/toolchain-<OLD_ARCH>*
      staging_dir/target-<OLD_ARCH>*

Cross-arch directory names already prevent interference between targets, so old
build_dir/staging_dir trees are reusable cache, not stale state. Only delete them
under genuine disk pressure. See references/workflow.md for the full rationale.
"""

from __future__ import annotations

import argparse
import glob
import os
import shutil
import sys
from pathlib import Path


KEEP_PATHS = (
    "dl",
    "feeds",
    "build_dir/host",
    "build_dir/hostpkg",
    "staging_dir/host",
    "staging_dir/hostpkg",
    "staging_dir/packages",
    "build_dir/target-<NEW_ARCH>*  (incremental cache for the build you're about to run)",
    "staging_dir/target-<NEW_ARCH>*",
    "Orphan build_dir/<pkg>-<oldversion>/ directories  (free rollback cache; buildroot ignores them)",
)


def parse_config(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}

    for raw_line in path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        data[key] = value.strip().strip('"')

    return data


def config_summary(data: dict[str, str]) -> dict[str, str]:
    return {
        "board": data.get("CONFIG_TARGET_BOARD", "unknown"),
        "subtarget": data.get("CONFIG_TARGET_SUBTARGET", "unknown"),
        "profile": data.get("CONFIG_TARGET_PROFILE", "unknown"),
        "arch_packages": data.get("CONFIG_TARGET_ARCH_PACKAGES", "unknown"),
    }


def minimal_paths(repo_root: Path, current: dict[str, str]) -> list[Path]:
    """Cleanup paths required for correctness regardless of old target."""
    matches: list[Path] = []
    seen: set[Path] = set()

    candidates = ["tmp"]
    board = current.get("board", "")
    sub = current.get("subtarget", "")
    if board and sub and board != "unknown" and sub != "unknown":
        candidates.append(f"bin/targets/{board}/{sub}")

    for pattern in candidates:
        full_pattern = repo_root / pattern
        for match in glob.glob(str(full_pattern)):
            path = Path(match)
            if path not in seen:
                seen.add(path)
                matches.append(path)

    return sorted(matches)


def full_extra_paths(repo_root: Path, old_arch: str) -> list[Path]:
    """Additional disk-reclamation paths — only valid with --mode full."""
    patterns = (
        f"build_dir/toolchain-{old_arch}*",
        f"build_dir/target-{old_arch}*",
        f"staging_dir/toolchain-{old_arch}*",
        f"staging_dir/target-{old_arch}*",
    )

    matches: list[Path] = []
    seen: set[Path] = set()

    for pattern in patterns:
        full_pattern = repo_root / pattern
        for match in glob.glob(str(full_pattern)):
            path = Path(match)
            if path not in seen:
                seen.add(path)
                matches.append(path)

    return sorted(matches)


def remove_path(path: Path) -> None:
    if not path.exists():
        return
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
        return
    path.unlink()


def print_summary(label: str, summary: dict[str, str]) -> None:
    print(f"{label}:")
    print(f"  board: {summary['board']}")
    print(f"  subtarget: {summary['subtarget']}")
    print(f"  profile: {summary['profile']}")
    print(f"  arch_packages: {summary['arch_packages']}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Preview or apply OpenWrt target-switch cleanup. "
            "Default mode is 'minimal' (correctness only); use --mode full only "
            "when you genuinely need to reclaim disk."
        ),
    )
    parser.add_argument(
        "--repo",
        default=".",
        help="OpenWrt repo root. Default: current directory",
    )
    parser.add_argument(
        "--current-config",
        default=".config",
        help="Current config path relative to --repo. Default: .config",
    )
    parser.add_argument(
        "--mode",
        choices=("minimal", "full"),
        default="minimal",
        help=(
            "minimal: clear tmp/ and bin/targets/<NEW>/<SUB>/ only (default, safe). "
            "full: also drop old-arch toolchain/target trees (requires --old-arch or --old-config)."
        ),
    )
    parser.add_argument(
        "--old-config",
        help="Old config path (used by --mode full to derive the old TARGET_ARCH_PACKAGES)",
    )
    parser.add_argument(
        "--old-arch",
        help="Explicit old CONFIG_TARGET_ARCH_PACKAGES value (used by --mode full)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Delete the matched paths. Without --apply, the script only previews.",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo).resolve()
    current_config = (repo_root / args.current_config).resolve()

    if not (repo_root / "Makefile").exists() or not (repo_root / "rules.mk").exists():
        print("[ERROR] --repo does not look like an OpenWrt root", file=sys.stderr)
        return 1

    if not current_config.exists():
        print(f"[ERROR] Current config not found: {current_config}", file=sys.stderr)
        return 1

    current_summary = config_summary(parse_config(current_config))

    print_summary("Current target", current_summary)

    old_summary: dict[str, str] | None = None
    old_arch = args.old_arch

    if args.old_config:
        old_config = Path(args.old_config)
        if not old_config.is_absolute():
            old_config = repo_root / old_config
        old_config = old_config.resolve()
        if not old_config.exists():
            print(f"[ERROR] Old config not found: {old_config}", file=sys.stderr)
            return 1
        old_summary = config_summary(parse_config(old_config))
        old_arch = old_summary["arch_packages"]

    if old_summary is not None:
        print()
        print_summary("Old target (from snapshot)", old_summary)

    if args.mode == "full":
        if not old_arch:
            print(
                "[ERROR] --mode full requires --old-arch or --old-config",
                file=sys.stderr,
            )
            return 1
        if old_arch == current_summary["arch_packages"]:
            print(
                "[ERROR] Old and current CONFIG_TARGET_ARCH_PACKAGES are identical; refusing --mode full",
                file=sys.stderr,
            )
            return 2

    print()
    print(f"Mode: {args.mode}")
    print()
    print("Always keep:")
    for keep_path in KEEP_PATHS:
        print(f"  - {keep_path}")
    print()

    matches = minimal_paths(repo_root, current_summary)
    extras: list[Path] = []
    if args.mode == "full":
        extras = full_extra_paths(repo_root, old_arch)  # type: ignore[arg-type]

    print("Will remove (minimal — correctness):")
    if matches:
        for match in matches:
            print(f"  - {os.path.relpath(match, repo_root)}")
    else:
        print("  (none — already clean)")

    if args.mode == "full":
        print()
        print(f"Will remove (full — disk reclamation, OLD_ARCH={old_arch}):")
        if extras:
            for match in extras:
                print(f"  - {os.path.relpath(match, repo_root)}")
        else:
            print("  (none — no old-arch artifacts present)")

    all_targets = matches + extras

    if not args.apply:
        print()
        print("Dry run only. Re-run with --apply to delete.")
        return 0

    for match in all_targets:
        remove_path(match)
        print(f"[OK] Removed {os.path.relpath(match, repo_root)}")

    print("[OK] Cleanup complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
