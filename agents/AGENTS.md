# OpenWrt Build Skills

Run all skill scripts from the repository root.

## openwrt-build-runner

Compile firmware or rebuild a single package. Automatically retries with verbose output on failure.

For full firmware builds, always run pre-build cleanup first:

```bash
skills/openwrt-target-switch-hygiene/scripts/target_switch.py --apply && \
  skills/openwrt-build-runner/scripts/run_build.sh
```

Single package (no cleanup needed):

```bash
skills/openwrt-build-runner/scripts/run_build.sh \
  package/chinadns-ng/clean package/chinadns-ng/compile

skills/openwrt-build-runner/scripts/run_build.sh \
  --log-file tmp/openclash.log package/OpenClash/luci-app-openclash/compile
```

Log is written to `compile.log` by default. Diagnose failures by reading the fallback `-j1 V=s` phase in the log. See `skills/openwrt-build-runner/references/troubleshooting.md`.

## openwrt-feed-package-sync

Audit feed pins, local packages, and dependency drift before building.

```bash
skills/openwrt-feed-package-sync/scripts/audit_sync.py
skills/openwrt-feed-package-sync/scripts/audit_sync.py --strict
```

See `skills/openwrt-feed-package-sync/references/audit-checklist.md` for repo-specific packages.

## openwrt-target-switch-hygiene

Clean stale build artifacts before switching targets or starting a full firmware build.

```bash
# Preview (dry run — no changes)
skills/openwrt-target-switch-hygiene/scripts/target_switch.py

# Apply minimal cleanup (always safe)
skills/openwrt-target-switch-hygiene/scripts/target_switch.py --apply

# Drop old-arch trees (disk reclamation — confirm with user first)
skills/openwrt-target-switch-hygiene/scripts/target_switch.py \
  --mode full --old-arch aarch64_cortex-a53 --apply
```

See `skills/openwrt-target-switch-hygiene/references/workflow.md` for cleanup rationale.
