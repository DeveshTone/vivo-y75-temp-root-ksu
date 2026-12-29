# Limitations (read this first)

This is RAM-only temporary root + KernelSU late-load on **one exact device
build**. Being explicit about what it is *not* is part of the work.

## Scope

- **RAM-only.** A full reboot reloads the stock kernel and clears root, the
  KernelSU module, and `su`. The Manager APK and any installed modules stay on
  `/data` but are **inactive** without root. Nothing is flashed; the bootloader
  stays locked; no boot/system/vendor partition is written.
- **One attempt per boot.** The root chain and the `insmod` are each single-shot
  per boot. A miss can panic/reboot — reboot and try once more. Never retry
  inside the same boot, and never kill the `y75_full permmap` / `credswap`
  keeper processes during a live session (they pin the CVE state).
- **One firmware build.** The `.ko` is bound to `4.14.186-gc22a764f2-dirty` on
  `PD2150F_EX_A_38.21.9` (vivo Y75 V2117). A different model, firmware build,
  kernel, or page size will **not** load it. Match all of them first.

## What this CANNOT do

### No Zygisk → no runtime root/app hiding

Our KernelSU port is a **minimal 4.14 backport with no Zygisk hooks** (the
source and the compiled module contain zero Zygisk references — only generic
`zygote` app-mount hooks). Therefore, on this setup:

- Zygisk providers (**ZygiskNext, NeoZygisk, NyaZygisk, ZNNext, Zygisk
  Assistant**) have nothing to attach to.
- Everything that rides on Zygisk/LSPosed is out of reach: **HMA-OSS
  (Hide My Applist), Shamiko, LSPosed, PlayIntegrityFix, Zygisk Assistant**,
  etc.

Adding Zygisk would mean writing Zygote-fork hooks into `kernelsu-y75.ko` — a
separate kernel project, not part of this repo.

### The Manager package is detectable

`me.weishu.kernelsu` installed on `/data` is visible to package scans even
when root is off — root detectors (e.g. Securify's `SUSPICIOUS_APP_INSTALLED`)
flag it. There is **no clean hide** here:

- HMA-OSS / Zygisk hiding is unavailable (above).
- Repackaging the Manager under a random package name is *possible in theory*
  but risks breaking the Manager↔`ksud` signature/handshake and is **unverified
  on this port**.
- Uninstalling the Manager when not in use removes the package name, but the
  modules/`ksud` remain and you lose Manager access.

### Banking apps / Play Integrity: not guaranteed

Per the [awesome-temporary-root](https://github.com/fynks/awesome-temporary-root)
FAQ and our own testing: root, the Manager package, module files, and SELinux
state are all detectable. **Strong integrity verdicts (Play Integrity HARD,
strict bank root-detection) usually fail.** A locked bootloader helps some
checks. Test any specific app before relying on it. We do not promise banking
or Play Integrity here.

## Modules

- **None are bundled.** Modules are user-specific. Whatever you install must be
  a *late-load-compatible* module (mounts files / hooks apps at runtime).
- Modules needing **early boot, boot-script replacement, a kernel driver, or
  partition writes** will not work (there is no `init.rc` injection, no
  `post-fs-data` boot event, no `preinit`).
- **Zygisk/Xposed-based modules will not work** (no Zygisk). See the
  [awesome-temporary-root modules list](https://github.com/fynks/awesome-temporary-root/blob/main/docs/modules/index.md)
  for the general late-load compatibility landscape.

## Honest status

The root + KernelSU late-load + Manager + module-install path is **verified
working on the owner's device** (see [`evidence/`](../evidence/)). Hiding,
banking bypass, and Zygisk are **not** achieved and are out of scope for a
RAM-only temporary root on a minimal 4.14 port.