# openwrt-skills

Agent-neutral skill store for an OpenWrt build environment. Symlinked into the OpenWrt repository; managed independently.

## Structure

```
claude/
  CLAUDE.md           index for Claude Code (symlinked from openwrt/CLAUDE.md)
  skills/             skill definitions (symlinked from openwrt/skills/)
    openwrt-build-runner/
    openwrt-feed-package-sync/
    openwrt-target-switch-hygiene/
agents/
  AGENTS.md           index for Codex/OpenAI agents (symlinked from openwrt/AGENTS.md)
bootstrap.sh          create symlinks in the openwrt repository
```

`claude/` contains everything Claude Code reads: its index file and the skills it loads on demand.
`agents/` contains everything Codex reads: its index file (skills are read directly from `claude/skills/`).

## Bootstrap

```bash
cd /path/to/openwrt-skills
./bootstrap.sh /path/to/openwrt
```

Defaults to the sibling `../openwrt` directory if no argument is given. Requires an interactive TTY for the overwrite prompt.

## Design principles

- **Agent-neutral skills**: no Claude Code or Codex specific language inside `claude/skills/`
- **Symmetric thin wrappers**: `CLAUDE.md` and `AGENTS.md` are identical in role — both are one-table indices that let the agent locate the right skill
- **Single source of truth**: edit once in `claude/skills/`; both agent contexts pick up the change via the shared symlink
- **Separate git history**: skill content evolves independently from OpenWrt source code
