# Rebuilding `kernelsu-y75.ko`

The shipped template (`kit/tmp/kernelsu-y75.ko`, sha256 `452c88eb…`) is a
**KernelSU LKM backported to the non-GKI 4.14 vendor kernel** of the vivo Y75
V2117. It is built from MengWanYu's GPL-2.0 4.14 KernelSU port plus four
device/vendor fixes in [`patches/`](patches/). You only need to rebuild it if
you change the kernel, the Manager, or the patches.

> Upstream base + 9-stage guide + port tools:
> **https://github.com/MengWanYu/4.14-GhostLock-Root** (GPL-2.0).
> Read his `docs/` (esp. `04-module-build`, `05-module-load`) first. This file
> records only the V2117-specific deltas.

## 1. Prerequisites

| Need | Value / source |
| :-- | :-- |
| Kernel source tree | `linux-4.14.186` built for **PD2150F_EX_A_38.21.9** (vermagic must end `-gc22a764f2-dirty`); `Module.symvers` + `vmlinux` from the stock firmware |
| KernelSU base | MengWanYu `build/ksu-src` (GPL-2.0) |
| Our patches | `patches/0001…0004` (apply on top of his base) |
| Toolchain | `clang-21` (`--target=aarch64-linux-gnu`) + `aarch64-linux-gnu-{ld,ar,nm,objcopy}` + `ld.lld-21` |
| Symbol ground truth | `kit/tmp/exported_symbols_389.txt` and the addresses in `kit/tmp/p1_und_abs_y75.py` (measured from this build's `vmlinux`) |

## 2. Apply our patches

```sh
cd ksu-src                      # MengWanYu's base
patch -p1 < /path/to/patches/0001-sucompat-driver-fd-P84-P84b.patch
patch -p1 < /path/to/patches/0002-selinux-vendor-compat.patch
patch -p1 < /path/to/patches/0003-symbol_resolver-cred-donor.patch
patch -p1 < /path/to/patches/0004-util-h-helpers.patch
```

What each does (detail in `docs/KERNELSU_MODULE_BUILD.md`):
- **0001** `feature/sucompat.c` — install the `[ksu_driver]` fd after a `libksud.so`/`ksud` exec (P84/P84b). Without it the Manager's module-install/update child has no driver fd and the flash fails.
- **0002** `selinux/selinux.c` — vendor compat: policydb offsets, `setenforce` `ro_after_init`, `is_ksu_domain` fallback.
- **0003** `infra/symbol_resolver.c` — `ksu_filp_open_nonotify` cred donor (`current_cred` → `ksu_cred`) for the pruned vendor kernel.
- **0004** `include/util.h` — helper decls for the above.

## 3. Build (V2117 flags)

The flags below are the exact ones that produced the shipped template:

```sh
make -C linux-4.14.186 M=$PWD/ksu-src modules \
  ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- \
  CC="clang-21 --target=aarch64-linux-gnu" LD=ld.lld-21 \
  LOCALVERSION=-gc22a764f2-dirty \
  KSU_Y7S_NO_SYSCALL_TP=1 \
  KSU_Y7S_KORELOC_SHH=0xffffff8009997730 \
  KSU_GIT_VERSION=2525 KSU_GIT_VERSION_VALID=y \
  KSU_EXPECTED_SIZE=0x033b \
  KSU_EXPECTED_HASH=c1ceb9338fa240661e565603561d604652eabc6d06ee198eae382f3f66a14800
```

- `KSU_Y7S_NO_SYSCALL_TP=1` — mandatory: `__tracepoint_sys_enter/exit` exist in kallsyms but are **not exported** on this vendor kernel, so the no-syscall-tracepoint path must compile in.
- `KSU_Y7S_KORELOC_SHH=0xffffff8009997730` — measured `security_hook_heads` for this build.
- `KSU_VERSION=32525` + `KSU_EXPECTED_SIZE/HASH` — **must match MengWanYu's published Manager APK + `ksud`** (the `.ko` rejects a mismatched manager signature). Do not change these unless you re-sign his artifacts.

## 4. Verify

```sh
modinfo kernelsu.ko | grep vermagic     # must contain 4.14.186-gc22a764f2-dirty
sha256sum kernelsu.ko                    # record it; the shipped template is 452c88eb…
python3 kit/tmp/_ko_check.py kernelsu.ko 0   # static structure check
```

## 5. Per-boot bake (runtime, not part of the build)

The `.ko` references 35 vendor-pruned/unexported symbols. The kit bakes them to
`SHN_ABS` with **this boot's** KASLR slide before `insmod`:

```sh
python3 kit/tmp/p1_und_abs_y75.py --in kernelsu-y75.ko --out baked.ko --slide 0x<SLIDE>
python3 kit/tmp/_ko_check.py baked.ko 0x<SLIDE>   # expect KO_STATIC_OK
```

`ksu-up` (device) / `ksu-up-laptop.sh` (adb) do this automatically. The slide
comes from `y75_full perfslide`. See `docs/KERNELSU_LATELOAD.md`.

## 6. Corresponding source

GPL-2.0 requires source with the binary. The complete base source is MengWanYu's
`4.14-GhostLock-Root` (link above); our deltas are `patches/`. If that repository
is ever unavailable, the corresponding source (base + patches) is available on
request from the repository owner — see `NOTICE`.