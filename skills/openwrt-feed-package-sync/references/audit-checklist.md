# Feed and Package Audit Checklist

Use this reference when feeds, local packages, or `.config` selections may be out of sync.

## Feed Policy

- `feeds.conf.default` pins major feeds to exact revisions with `^<commit>`.
- Preserve that policy unless the user explicitly asks to move the feed baseline.
- If a package issue appears after a feed update, record which feed moved and why.

## Repo-Local Packages

This repository currently carries local package trees outside the pinned feeds:

- `package/OpenClash`
- `package/homeproxy`
- `package/chinadns-ng`

`update.sh` updates those directories with `git pull origin <branch>`. That means they can drift even when feed pins stay fixed.

## Dependency Hotspots

### OpenClash

- package path: `package/OpenClash/luci-app-openclash`
- direct dependencies include `dnsmasq-full`, `bash`, `curl`, `ca-bundle`, `ip-full`, `ruby`, `ruby-yaml`, `kmod-tun`, and `unzip`
- config defaults also toggle `kmod-nft-tproxy` and `dnsmasq_full_nftset` when `firewall4` is enabled

### HomeProxy

- package path: `package/homeproxy`
- depends on `sing-box`, `firewall4`, `kmod-nft-tproxy`, and `ucode-mod-digest`

### ChinaDNS-NG

- package path: `package/chinadns-ng`
- fetches source from an external git repository
- depends on `ipset`

## What To Fix First

1. broken local git checkout
2. enabled local package with missing direct dependencies
3. config-default package that should be enabled but is absent
4. unexpected feed baseline change
