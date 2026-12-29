# KernelSU module: what we changed and why

The base is MengWanYu's GPL-2.0 **4.14 KernelSU port**
([`4.14-GhostLock-Root`](https://github.com/MengWanYu/4.14-GhostLock-Root),
`build/ksu-src`). Build steps are in [`kernelsu/BUILD.md`](../kernelsu/BUILD.md).
This page documents the **four deltas** in [`kernelsu/patches/`](../kernelsu/patches/)
— everything that is *our* work on top of his base, and the reason each exists.

All four were required to load KernelSU on the vivo Y75's **vendor 4.14.186
non-GKI kernel** and to make the **Manager's module installer** work.

## 0001 — `feature/sucompat.c`: driver-fd install after exec (P84 / P84b)

**The problem.** The Manager's Java layer (`libsu`) spawns the root helper as
`<nativeLibraryDir>/libksud.so debug su`. That child needs the `[ksu_driver]`
file descriptor to talk to the kernel module, but:

1. Android's `UNIXProcess`/`ProcessBuilder` calls `closeDescriptors()` on the
   child, so the inherited fd is gone; and
2. the app's seccomp filter blocks the magic-reboot fallback that upstream
   `ksucalls` would otherwise use to re-acquire it.

Result: `libksud` dies with *"blocked by seccomp"* / *"kernel=0"*, and the
Manager's **module install / update / soft-restart silently fails** (the flash
child, running as uid 0, has no driver fd).

**The fix.** After a successful `exec`, re-install the driver fd into the child:

- **P84** — for the Manager app uid running its bundled `libksud.so`.
- **P84b** — extended to **any uid-0 `libksud.so` / `ksud` exec** (the module
  install/update child path), which is what actually unblocked the Manager.

Verified: `dbg_mgrlib`/`dbg_mgrlibhit` counters, dmesg `y7s P84: libksud exec
uid=0 fd=3`, and a test module updating **from the Manager** on boot
`8f2e0f41…`. This is the patch that made "install a module in the Manager"
work on this port.

## 0002 — `selinux/selinux.c`: vendor SELinux compat

The vendor 4.14 kernel's SELinux internals differ from upstream GKI assumptions:

- **policydb offsets** — the vendor policydb layout needs corrected offsets so
  the module can read/patch policy (P62).
- **`setenforce` is `ro_after_init`** — the module must not assume it can write
  the enforce flag directly; use the supported path.
- **`is_ksu_domain` fallback** — domain detection for the rooted/ksu context
  needs a fallback when the vendor policy lacks the expected hook.

Without these the module loaded but SELinux handling misbehaved on this kernel.

## 0003 — `infra/symbol_resolver.c`: cred donor for `ksu_filp_open_nonotify`

`ksu_filp_open_nonotify` opens files using `current_cred()`. On this vendor
kernel that path needs the module's own cred (`ksu_cred`) as a donor at a
specific offset; the resolver was pointed at the measured donor offset so file
opens by the module resolve with the right credentials.

## 0004 — `include/util.h`: helper declarations

Supporting declarations used by 0002/0003.

## Provenance of the rest

Everything else in the `.ko` (superblock/dispatch, supercall, policy, profile,
sulog, preinit, the `KSU_VERSION=32525` + manager-signature pins in `Kbuild`)
is MengWanYu's base, unmodified by us. His `Kbuild` defaults already pin
`KSU_VERSION`/`KSU_EXPECTED_SIZE`/`KSU_EXPECTED_HASH` to match his published
Manager + `ksud`; we build with those (see BUILD.md) so the `.ko` accepts his
signed Manager.

## Symbol ground truth (device-specific)

The 35 UND→SHN_ABS symbols baked per boot, and the `security_hook_heads`
offset, are measured from **this** kernel's `vmlinux` / `kallsyms` (symbol map
in [`kernelsu/kit/tmp/exported_symbols_389.txt`](../kernelsu/kit/tmp/exported_symbols_389.txt),
addresses encoded in [`kernelsu/kit/tmp/p1_und_abs_y75.py`](../kernelsu/kit/tmp/p1_und_abs_y75.py)).
They are not portable to another build — which is why the `.ko` is bound to one
firmware.