# openwrt-skills

Agent-neutral skill store for an OpenWrt build environment. Symlinked into the OpenWrt repository; managed independently.

## Structure

```
skills/        agent-neutral skill definitions
  openwrt-build-runner/
  openwrt-feed-package-sync/
  openwrt-target-switch-hygiene/
index.md       single context file; bootstrap distributes it as CLAUDE.md and AGENTS.md
bootstrap.sh   create or remove symlinks in the openwrt repository
README.md      this file
```

## Bootstrap

```bash
cd /path/to/openwrt-skills

# Create symlinks (prompts before overwriting non-symlinks)
./bootstrap.sh /path/to/openwrt

# Remove symlinks created by bootstrap (safe: only removes exact matches)
./bootstrap.sh --clean /path/to/openwrt
```

Defaults to the sibling `../openwrt` directory if no path is given.
Requires an interactive TTY when `--clean` is not used (overwrite prompt).

## Symlinks created

| Repo path | Points to |
|---|---|
| `openwrt/skills` | `openwrt-skills/skills/` |
| `openwrt/CLAUDE.md` | `openwrt-skills/index.md` |
| `openwrt/AGENTS.md` | `openwrt-skills/index.md` |

## Design principles

- **Agent-neutral skills**: `skills/` has no Claude Code or Codex specific language
- **Single index**: `index.md` is the one context file; both CLAUDE.md and AGENTS.md are symlinks to it — edit once, both agent contexts pick it up
- **Safe clean**: `--clean` only removes symlinks that point exactly into this store; real files and foreign symlinks are never touched
- **Separate git history**: skill content evolves independently from OpenWrt source code
