# openwrt-skills

Agent-neutral skill store for an OpenWrt build environment. Symlinked into the OpenWrt repository; managed independently.

## Structure

```
skills/
  openwrt-build-runner/           compile, rebuild, diagnose
  openwrt-feed-package-sync/      feed sync, dependency audit
  openwrt-target-switch-hygiene/  target switch, pre-build cleanup
claude/
  CLAUDE.md                       index for Claude Code (symlinked from openwrt/)
agents/
  AGENTS.md                       instructions for Codex/OpenAI agents (symlinked from openwrt/)
bootstrap.sh                      create symlinks in the openwrt repository
```

## Bootstrap

```bash
cd /path/to/openwrt-skills
./bootstrap.sh /path/to/openwrt
```

Defaults to the sibling `../openwrt` directory if no argument is given.

## Design principles

- **Agent-neutral**: no Claude Code or Codex specific language in skill content; each agent ecosystem gets its own thin wrapper (`claude/`, `agents/`)
- **Single source of truth**: edit once here, both agent contexts pick up the change via symlinks
- **Separate git history**: skill content evolves independently from OpenWrt source code
