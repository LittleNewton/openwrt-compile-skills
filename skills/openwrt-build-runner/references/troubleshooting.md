# OpenWrt Build Failure Patterns

Use this reference only after a build fails or when asked for diagnosis.

## Read Order

1. Open the log written by `scripts/run_build.sh`.
2. Jump to the fallback `-j1 V=s` phase if it exists.
3. Find the first real failure, not the final `make: ***` wrapper line.

## Failure Types

### Download or checksum failure

Signals:

- `Failed to download`
- `Hash of the downloaded file does not match`
- `Permission denied` under `dl/`

Typical next step:

```bash
rm -f dl/<broken-file>
skills/openwrt-build-runner/scripts/run_build.sh package/<pkg>/download V=s
```

### Feed or package metadata failure

Signals:

- `No rule to make target`
- `Package/<name> is missing dependencies`
- `tmp/.config-package.in` or `package/feeds/...` errors

Typical next step:

Use `openwrt-feed-package-sync` before editing `.config`.

### Toolchain or target contamination

Signals:

- failures immediately after a target switch
- wrong architecture under `staging_dir/target-*`
- host tools succeed but target compile paths look stale

Typical next step:

Use `openwrt-target-switch-hygiene` to compare the current config and the previous target, then remove only stale target artifacts.

### Package compile failure

Signals:

- `Entering directory ... package/<name>`
- compiler messages such as `error:` or `undefined reference`

Typical next step:

```bash
skills/openwrt-build-runner/scripts/run_build.sh \
  package/<name>/clean \
  package/<name>/compile
```

### Image assembly failure

Signals:

- `ImageBuilder`, `mkfs`, `grub`, or `fakeroot` failures near the end
- rootfs size or partition size errors

Typical next step:

Inspect image settings in `.config` and rerun only the image phase if the package set is already stable.

## Repo-Specific Notes

- The current working `.config` targets `x86_64`.
- A snapshot for `GL.iNet GL-MT6000` exists under `config/.config.GL-iNet-MT6000_23.05.5`; switching between them should go through the target-switch skill first.
