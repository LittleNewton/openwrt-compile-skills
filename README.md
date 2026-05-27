# openwrt-skills

Agent-neutral skill store for an OpenWrt build environment. Symlinked into the OpenWrt repository; managed independently.

## Structure

```
skills/             agent-neutral skill definitions (the canonical content)
  openwrt-build-runner/
  openwrt-feed-package-sync/
  openwrt-target-switch-hygiene/
claude/
  CLAUDE.md         thin index for Claude Code
agents/
  AGENTS.md         thin index for Codex / OpenAI agents
bootstrap.sh        create or remove symlinks in the openwrt repository
```

`skills/` belongs to neither agent ecosystem — it is shared content.
`claude/` and `agents/` contain only the thin agent-specific entry points.
Bootstrap wires them together at install time.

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
| `openwrt/CLAUDE.md` | `openwrt-skills/claude/CLAUDE.md` |
| `openwrt/AGENTS.md` | `openwrt-skills/agents/AGENTS.md` |

## Design principles

- **Agent-neutral skills**: `skills/` has no Claude Code or Codex specific language
- **Symmetric thin wrappers**: `CLAUDE.md` and `AGENTS.md` are identical in role — one-table indices that let each agent locate the right skill
- **Safe clean**: `--clean` only removes symlinks that point exactly into this store; real files and foreign symlinks are never touched
- **Separate git history**: skill content evolves independently from OpenWrt source code
