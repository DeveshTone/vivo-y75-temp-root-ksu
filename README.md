# vivo Y75 V2117 — Temporary Root + KernelSU Late-Load

RAM-only, locked-bootloader **temporary root** that goes all the way to a
working **KernelSU Manager** (apps get `su`, modules install/run) — via
`CVE-2026-43499` (GhostLock, futex PI UAF) for the root, and a self-built
4.14 **KernelSU LKM** loaded in **late-load / jailbreak mode** for the Manager.
A manual reboot restores stock. No flashing, no bootloader unlock, no
partition writes.

[![Device](https://img.shields.io/badge/device-V2117%20PD2150F--EX-blue)](docs/DEVICE_AND_TARGET.md)
[![Kernel](https://img.shields.io/badge/kernel-4.14.186--gc22a764f2--dirty-green)](docs/DEVICE_AND_TARGET.md)
[![Root](https://img.shields.io/badge/root-Tested-brightgreen)](evidence/)
[![KernelSU](https://img.shields.io/badge/KernelSU-late--load%20Tested-brightgreen)](docs/KERNELSU_LATELOAD.md)
[![SELinux](https://img.shields.io/badge/SELinux-Enforcing-success)](docs/STABILITY_RESEARCH.md)
[![License](https://img.shields.io/badge/license-Apache--2.0%20%2B%20GPL--2.0-blue)](LICENSE)

> **Status: Tested** on the owner's vivo Y75 4G (`V2117` / `PD2150F_EX`,
> firmware `PD2150F_EX_A_38.21.9`, kernel `4.14.186-gc22a764f2-dirty`,
> Android 13). Root: `uid=0`, SELinux **Enforcing** (targeted permissive map).
> KernelSU: `insmod` live, `ksud debug info` → `version 32525`, `late_load true`;
> Manager shows **Working**; modules install/update from the Manager.

## The chain

```
 CVE-2026-43499 (GhostLock, futex PI UAF)
        │  y75_full: permmap (targeted permissive) -> credswap
        ▼
 uid=0 root shell  (RAM-only, one attempt/boot, SELinux Enforcing)
        │  y75_full perfslide        leak this boot's KASLR slide
        ▼
 bake kernelsu-y75.ko                35 pruned UND symbols -> SHN_ABS @ link+slide
        │  _ko_check.py              KO_STATIC_OK gate
        ▼
 insmod (one attempt/boot)           kernelsu.ko live, version 32525
        │  ksud late-load            mount-ns + sepolicy.rule + system.prop + services
        ▼
 KernelSU Manager "Working"          apps get su; modules install & run
```

Full detail: [docs/KERNELSU_LATELOAD.md](docs/KERNELSU_LATELOAD.md).

## ⚠ Match your device exactly — or stop

This works on **one** firmware build. The offsets, the 35 baked symbol
addresses, the module vermagic, and the `security_hook_heads` value are all
measured from it. A different model, build, kernel, or page size **will not
work**. Collect and compare **all** of these first:

```sh
adb shell getprop ro.product.model        # V2117
adb shell getprop ro.build.display.id     # PD2150F_EX_A_38.21.9
adb shell uname -r                        # 4.14.186-gc22a764f2-dirty
adb shell getconf PAGE_SIZE               # 4096
adb shell getprop ro.build.version.security_patch
```

If any differ from the table in
[docs/DEVICE_AND_TARGET.md](docs/DEVICE_AND_TARGET.md), **stop**. Full
fingerprint, kconfig and target constants are there.

> **Authorized-device research and education only.** Run this only on hardware
> you own or are permitted to test. Exploitation can panic, reboot, or erase
> data. No liability is assumed. Never post IMEIs or serial numbers. This is
> **not** a bootloader-unlock tool.

## AI-assisted adaptation

The device-specific adaptation, the KernelSU 4.14 vendor-compat fixes, the
Manager module-install fix (P84/P84b), the bake/verify tooling and this
documentation were produced **with AI assistance (OpenCode)** on the owner's
authorized device — not a human line-by-line-audited production tool. Review
source, offsets and hashes before running. Every result here was measured on
the owner's V2117 and is backed by hashes and logs in [`evidence/`](evidence/).

## Results (measured)

| Stage | Result | Evidence |
| :-- | :-- | :-- |
| Root | `uid=0`, Enforcing, 2-hour soak **24/24** (no reboot/panic/helper death) | [STABLE_CHECKPOINT](docs/STABLE_CHECKPOINT_20261225.md) |
| Bake | template + verified slide reproduces the on-device module **byte-for-byte** (`b8be7fb5…`) | [evidence/bake_determinism.txt](evidence/bake_determinism.txt) |
| `insmod` | `INSMOD_RC=0`, `KSU_LIVE`, `version 32525`, `late_load true`, no panic | [evidence/gateB_insmod.log](evidence/gateB_insmod.log) |
| `late-load` | module daemon started, `sepolicy.rule` sockets alive, `system.prop` applied | [evidence/gateD_lateload.log](evidence/gateD_lateload.log) |
| Manager | **Working [Jailbreak mode]**, version `32525-6`; Manager `3.2.5-CoolAPK-MengWanYu (32525-6)`; modules install/update from Manager | [screenshot](evidence/manager_working_32525.jpg), [gateD](evidence/gateD_lateload.log) |

## Quick start

### Part 1 — Root (Termux + Shizuku)

Requires `shizuku_server` running and `rish` in Termux (`$PREFIX/bin/rish`,
"Use Shizuku in terminal apps" enabled).

```sh
unzip packages/y75_rootkit_20261225_stable.zip
cd y75_rootkit
sh install.sh          # inside Termux, not adb
root                   # attach to live helper, or ONE bring-up attempt
su -c id               # uid=0(root) ... context=u:r:kernel:s0
```

**One root attempt per boot.** A miss may reboot; start Shizuku and run `root`
once on the fresh boot. Never kill `y75_full permmap` / `credswap`.

### Part 2 — KernelSU Manager (after root)

One-time: get **MengWanYu's signed Manager APK + `ksud`** (see
[credits](#credits)) onto the device, then install this repo's kit.

**Device (Termux):**
```sh
# one-time: install the kit  (needs: pkg install python)
unzip packages/y75_ksu_starter_20261229.zip && cd y75_ksu_starter_20261229
sh install.sh
# daily, after each reboot:
root                   # Part 1
ksu-up                 # bakes + loads KernelSU + late-load + status
```
then open the **KernelSU Manager** app → *Working*.

**Laptop (adb):**
```sh
kernelsu/kit/ksu-up-laptop.sh [serial]
```

`ksu-up` is idempotent (skips when KernelSU is already live) and gates the
`insmod` behind `KO_STATIC_OK`. **One `insmod` per boot** — if it misses,
reboot and run once.

### Manual reproduction (no starter)

Every step by hand — root side and KernelSU side — is written out in
[docs/KERNELSU_LATELOAD.md](docs/KERNELSU_LATELOAD.md#daily-use--path-b-manual-by-hand).

## Reproducibility

| Artifact | SHA-256 | Verify |
| :-- | :-- | :-- |
| `payload/y75_full` (root) | `185cce0526f1efcc61b718a524c2221d02e27465d47e7c3391107a63518d95ee` | `tools/build.sh` / `tools/verify_hashes.sh` |
| `packages/y75_rootkit_20261225_stable.zip` | `40d5dfbfefe412e9673fa2b6d208cf543362f1c6fd9ebb6aaeede5064b6e9ef5` | `tools/verify_hashes.sh` |
| `kernelsu/kit/tmp/kernelsu-y75.ko` (template) | `452c88eb103f8bc0a54375bc737d3aec6bbd6d9e91cb2a493770913b9f0cd432` | `kernelsu/kit/tmp/_ko_check.py` |
| `packages/y75_ksu_starter_20261229.zip` | `f8f5919b0a56f64d605feaef793aae18bf9184930fb0a76b0d2e9d56b2c8db2c` | `packages/SHA256SUMS.txt` |

- **Root**: `./tools/build.sh` rebuilds `payload/y75_full` (asserts the hash
  above); `./tools/verify_hashes.sh` checks every tracked file.
- **KernelSU module**: rebuild from MengWanYu's GPL-2.0 base + our
  [`kernelsu/patches/`](kernelsu/patches/) — steps in
  [kernelsu/BUILD.md](kernelsu/BUILD.md), rationale in
  [docs/KERNELSU_MODULE_BUILD.md](docs/KERNELSU_MODULE_BUILD.md). The per-boot
  bake is deterministic ([evidence](evidence/bake_determinism.txt)).
- **Manager APK + `ksud`**: MengWanYu's signed artifacts — fetched from his
  Releases, **not** re-hosted here (hashes recorded in
  [packages/SHA256SUMS.txt](packages/SHA256SUMS.txt) for verification).

## Limitations

Read [docs/LIMITATIONS.md](docs/LIMITATIONS.md). In short: RAM-only; one
attempt per boot; **no Zygisk** (the minimal 4.14 port has no Zygisk hooks), so
**no HMA-OSS / Shamiko / LSPosed / PlayIntegrityFix and no runtime root
hiding**; the Manager package is detectable by package scans; **banking /
Play Integrity are not guaranteed**. Modules are user-specific and **not
bundled**.

## Credits

- **[MengWanYu](https://github.com/MengWanYu/4.14-GhostLock-Root)** — the 4.14
  KernelSU port, the signed Manager APK + `ksud` (`KSU_VERSION=32525`), the
  9-stage guide and the port tools (`modpatch.py`, `und_abs.py`, `ksu_build.sh`)
  this repo builds on. **Without his 4.14 work, the KernelSU Manager would not
  run on this kernel.** (GPL-2.0)
- **[tiann/KernelSU](https://github.com/tiann/KernelSU)** — upstream KernelSU
  (non-GKI integration; v0.9.5 was the last non-GKI).
- **[NebuSec/CyberMeowfia (IonStack)](https://github.com/NebuSec/CyberMeowfia)** —
  original GhostLock `CVE-2026-43499` research/PoC.
- Prior same-CVE 4.14 MTK art:
  [bxafhss/iqoo-z6-temp-root](https://github.com/bxffhss/iqoo-z6-temp-root),
  [barmxds6ch/ghostlock-pd2156](https://github.com/barmxds6ch/ghostlock-pd2156).
- [awesome-temporary-root](https://github.com/fynks/awesome-temporary-root) —
  method/compat taxonomy.

## Documentation

| Document | Contents |
| :-- | :-- |
| [KERNELSU_LATELOAD.md](docs/KERNELSU_LATELOAD.md) | late-load flow, daily use, manual repro |
| [KERNELSU_MODULE_BUILD.md](docs/KERNELSU_MODULE_BUILD.md) | the 4 patches: what & why |
| [kernelsu/BUILD.md](kernelsu/BUILD.md) | rebuilding `kernelsu-y75.ko` |
| [LIMITATIONS.md](docs/LIMITATIONS.md) | what this cannot do (Zygisk/hiding/banking) |
| [DEVICE_AND_TARGET.md](docs/DEVICE_AND_TARGET.md) | fingerprint, kconfig, target constants |
| [FIRMWARE_RETRIEVAL_GUIDE.md](docs/FIRMWARE_RETRIEVAL_GUIDE.md) | official vivo OTA provenance |
| [STABLE_CHECKPOINT_20261225.md](docs/STABLE_CHECKPOINT_20261225.md) | root checkpoint, diff, soak |
| [STABILITY_RESEARCH.md](docs/STABILITY_RESEARCH.md) | local stability rules |
| [TERMUX_SHIZUKU_SETUP.md](docs/TERMUX_SHIZUKU_SETUP.md) | Termux/Shizuku daily commands |
| [RESEARCH_TIMELINE.md](docs/RESEARCH_TIMELINE.md) | dated milestones |
| [evidence/](evidence/) | measured logs (root soak, insmod, late-load, determinism) |

## Layout

```
payload/  src/  targets/  third_party/   root exploit (reproducible build)
checkpoints/20261225_STABLE/             root installer + Termux clients
tools/                                    build + hash verification (root)
kernelsu/
  kit/        install.sh · bin/ksu-up · ksu-up-laptop.sh · tmp/ (template.ko, baker, checker, symbols)
  patches/    our 4 deltas vs MengWanYu's base (P84/P84b, vendor compat)
  BUILD.md    rebuild instructions
evidence/     measured logs + determinism proof
docs/         all documentation
packages/     root kit zip + KernelSU starter zip + SHA256SUMS
```

## License

Apache-2.0 ([LICENSE](LICENSE)) for this repo's original docs/scripts/root
source. The KernelSU module is a **GPL-2.0** derivative of MengWanYu's
4.14 port — corresponding source = his repo + [`kernelsu/patches/`](kernelsu/patches/)
(see [NOTICE](NOTICE) and [kernelsu/BUILD.md](kernelsu/BUILD.md#6-corresponding-source)).