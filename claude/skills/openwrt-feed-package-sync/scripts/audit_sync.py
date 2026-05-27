#!/usr/bin/env python3

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path


PACKAGE_STATE_RE = re.compile(r"^CONFIG_PACKAGE_([^=]+)=(y|m)$")
UPDATE_RE = re.compile(
    r"cd\s+(?P<path>[^\s&]+)\s+&&\s+git\s+pull\s+origin\s+(?P<branch>[^\s&]+)"
)
DEFINE_PACKAGE_RE = re.compile(r"^define\s+Package/([^/\s]+)")
PKG_NAME_RE = re.compile(r"^PKG_NAME:=(\S+)$")
CONFIG_PACKAGE_RE = re.compile(r"^config\s+PACKAGE_([A-Za-z0-9_.+-]+)$")
DEFAULT_Y_IF_RE = re.compile(r"^default\s+y\s+if\s+(.+)$")


@dataclass
class Feed:
    name: str
    source_type: str
    url: str
    revision: str | None


@dataclass
class UpdateTarget:
    path: str
    branch: str


@dataclass
class PackageInfo:
    name: str
    root: Path
    makefile: Path
    direct_deps: set[str] = field(default_factory=set)
    config_defaults: list[tuple[str, str]] = field(default_factory=list)


def parse_enabled_packages(config_path: Path) -> dict[str, str]:
    enabled: dict[str, str] = {}

    for line in config_path.read_text().splitlines():
        match = PACKAGE_STATE_RE.match(line.strip())
        if match:
            enabled[match.group(1)] = match.group(2)

    return enabled


def parse_feeds(feeds_path: Path) -> list[Feed]:
    feeds: list[Feed] = []

    for raw_line in feeds_path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 3:
            continue
        source_type, name, location = parts[:3]
        if "^" in location:
            url, revision = location.split("^", 1)
        else:
            url, revision = location, None
        feeds.append(Feed(name=name, source_type=source_type, url=url, revision=revision))

    return feeds


def parse_update_script(update_path: Path) -> list[UpdateTarget]:
    if not update_path.exists():
        return []

    targets: list[UpdateTarget] = []
    for raw_line in update_path.read_text().splitlines():
        match = UPDATE_RE.search(raw_line)
        if match:
            targets.append(
                UpdateTarget(path=match.group("path"), branch=match.group("branch"))
            )
    return targets


def logical_lines(makefile: Path) -> list[str]:
    lines: list[str] = []
    buffer = ""

    for raw_line in makefile.read_text().splitlines():
        line = raw_line.rstrip()
        if buffer:
            line = buffer + line.lstrip()
        if line.endswith("\\"):
            buffer = line[:-1] + " "
            continue
        lines.append(line)
        buffer = ""

    if buffer:
        lines.append(buffer)

    return lines


def extract_dep_token(token: str) -> str | None:
    token = token.strip()
    if not token or not token.startswith("+"):
        return None

    dep = token[1:]
    if dep.startswith("@"):
        return None
    if ":" in dep:
        dep = dep.split(":", 1)[1]
    dep = dep.strip()
    if not dep:
        return None
    if re.search(r"[\(\)\|&><=]", dep):
        return None
    return dep


def normalize_condition(condition: str, package_name: str) -> str:
    return condition.replace("PACKAGE_$(PKG_NAME)", f"PACKAGE_{package_name}")


def parse_makefile_info(makefile: Path, root: Path) -> list[PackageInfo]:
    lines = logical_lines(makefile)
    explicit_names: list[str] = []
    defined_names: list[str] = []

    for line in lines:
        line = line.strip()
        match = PKG_NAME_RE.match(line)
        if match:
            explicit_names.append(match.group(1))
        match = DEFINE_PACKAGE_RE.match(line)
        if match:
            defined_names.append(match.group(1))

    if explicit_names:
        primary_name = explicit_names[0]
    elif defined_names:
        primary_name = defined_names[0]
    else:
        return []

    package_names = explicit_names + defined_names
    normalized_names = []
    for name in package_names:
        normalized_names.append(name.replace("$(PKG_NAME)", primary_name))

    package_names = sorted(dict.fromkeys(normalized_names))
    if not package_names:
        return []
    infos = {
        name: PackageInfo(name=name, root=root, makefile=makefile) for name in package_names
    }

    current_config_option: str | None = None
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        config_match = CONFIG_PACKAGE_RE.match(line)
        if config_match:
            current_config_option = config_match.group(1)
            continue

        if line.startswith("config ") or line == "endef":
            current_config_option = None

        if line.startswith("DEPENDS:=") or line.startswith("LUCI_DEPENDS:="):
            _, dep_expr = line.split(":=", 1)
            for token in dep_expr.split():
                dep = extract_dep_token(token)
                if dep:
                    infos[primary_name].direct_deps.add(dep)

        if current_config_option:
            default_match = DEFAULT_Y_IF_RE.match(line)
            if default_match:
                condition = normalize_condition(default_match.group(1), primary_name)
                infos[primary_name].config_defaults.append((current_config_option, condition))

    return list(infos.values())


def discover_local_package_roots(repo_root: Path, update_targets: list[UpdateTarget]) -> list[Path]:
    roots: set[Path] = set()

    for target in update_targets:
        roots.add((repo_root / target.path).resolve())

    package_root = repo_root / "package"
    if package_root.exists():
        for child in package_root.iterdir():
            if (child / ".git").exists():
                roots.add(child.resolve())

    return sorted(path for path in roots if path.exists())


def discover_local_packages(repo_root: Path, update_targets: list[UpdateTarget]) -> dict[str, PackageInfo]:
    package_infos: dict[str, PackageInfo] = {}

    for root in discover_local_package_roots(repo_root, update_targets):
        for makefile in root.rglob("Makefile"):
            relative_depth = len(makefile.relative_to(root).parts)
            if relative_depth > 3:
                continue
            for info in parse_makefile_info(makefile, root):
                package_infos[info.name] = info

    return package_infos


def condition_is_true(condition: str, enabled_packages: dict[str, str]) -> bool:
    tokens = condition.replace("(", " ").replace(")", " ").split()
    if not tokens:
        return False

    state: bool | None = None
    pending_op = "and"
    negate_next = False

    for token in tokens:
        if token == "&&":
            pending_op = "and"
            continue
        if token == "||":
            pending_op = "or"
            continue

        if token == "!":
            negate_next = True
            continue

        negate = negate_next
        negate_next = False

        if token.startswith("!"):
            negate = True
            token = token[1:]

        if token.startswith("PACKAGE_"):
            package_name = token[len("PACKAGE_") :]
            value = package_name in enabled_packages
            if negate:
                value = not value
        else:
            return False

        if state is None:
            state = value
        elif pending_op == "and":
            state = state and value
        else:
            state = state or value

    return bool(state)


def audit(repo_root: Path, config_path: Path, strict: bool) -> int:
    feeds_path = repo_root / "feeds.conf.default"
    update_path = repo_root / "update.sh"

    if not config_path.exists():
        print(f"[ERROR] Config not found: {config_path}", file=sys.stderr)
        return 1
    if not feeds_path.exists():
        print(f"[ERROR] feeds.conf.default not found: {feeds_path}", file=sys.stderr)
        return 1

    enabled_packages = parse_enabled_packages(config_path)
    feeds = parse_feeds(feeds_path)
    update_targets = parse_update_script(update_path)
    local_packages = discover_local_packages(repo_root, update_targets)

    warnings: list[str] = []

    print("Feeds:")
    for feed in feeds:
        revision = feed.revision or "unpinned"
        print(f"  - {feed.name}: {revision} ({feed.url})")

    print()
    print("Updater targets:")
    if not update_targets:
        print("  - none")
    for target in update_targets:
        target_path = repo_root / target.path
        git_state = "git repo" if (target_path / ".git").exists() else "missing .git"
        print(f"  - {target.path}: branch {target.branch}, {git_state}")
        if not target_path.exists():
            warnings.append(f"update target is missing: {target.path}")
        elif not (target_path / ".git").exists():
            warnings.append(f"update target is not a git repo: {target.path}")

    print()
    print("Local packages:")
    if not local_packages:
        print("  - none discovered")

    for package_name in sorted(local_packages):
        info = local_packages[package_name]
        enabled = enabled_packages.get(package_name)
        enabled_label = enabled if enabled else "n"
        print(
            f"  - {package_name}: state={enabled_label}, root={info.root.relative_to(repo_root)}, "
            f"makefile={info.makefile.relative_to(repo_root)}"
        )

        if info.direct_deps:
            deps_text = ", ".join(sorted(info.direct_deps))
            print(f"    direct deps: {deps_text}")

        missing_direct = sorted(dep for dep in info.direct_deps if dep not in enabled_packages)
        if enabled and missing_direct:
            warnings.append(
                f"{package_name} is enabled but direct deps are not enabled: {', '.join(missing_direct)}"
            )

        missing_defaults: list[str] = []
        for option_name, condition in info.config_defaults:
            if condition_is_true(condition, enabled_packages) and option_name not in enabled_packages:
                missing_defaults.append(f"{option_name} if {condition}")
        if missing_defaults:
            print("    config defaults missing:")
            for item in missing_defaults:
                print(f"      - {item}")
            if enabled:
                warnings.append(
                    f"{package_name} is enabled but config-default packages are absent: "
                    + ", ".join(missing_defaults)
                )

    updater_roots = {Path(target.path).name for target in update_targets}
    unmanaged_git_roots = []
    for root in discover_local_package_roots(repo_root, update_targets):
        if root.name not in updater_roots and (root / ".git").exists():
            unmanaged_git_roots.append(root.relative_to(repo_root))
    if unmanaged_git_roots:
        print()
        print("Local git roots not referenced by update.sh:")
        for root in unmanaged_git_roots:
            print(f"  - {root}")

    print()
    if warnings:
        print("Warnings:")
        for warning in warnings:
            print(f"  - {warning}")
        return 2 if strict else 0

    print("Warnings: none")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit pinned feeds, local packages, and .config selections before building.",
    )
    parser.add_argument(
        "--repo",
        default=".",
        help="OpenWrt repo root. Default: current directory",
    )
    parser.add_argument(
        "--config",
        default=".config",
        help="Config path relative to --repo. Default: .config",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Return a non-zero status if warnings are present",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo).resolve()
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = (repo_root / config_path).resolve()

    return audit(repo_root, config_path, args.strict)


if __name__ == "__main__":
    raise SystemExit(main())
