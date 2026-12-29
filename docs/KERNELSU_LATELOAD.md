# KernelSU late-load (jailbreak mode) on the Y75 V2117

This repo's root gives a `uid=0` shell for the current boot. **KernelSU
late-load** adds the Manager layer on top: it loads a KernelSU kernel module
*after* Android has started (no boot-image patch, no `init.rc` injection), so
apps can use `su` and modules can run — all RAM-only, cleared by a reboot.

This is the "KernelSU late-load" method family described by
[awesome-temporary-root](https://github.com/fynks/awesome-temporary-root):
*"Manager-based root for the current boot … cleared by a full reboot."*

## The chain

```
GhostLock root (uid=0)            this repo, root side
        │
        ▼  y75_full perfslide      leak this boot's KASLR slide
   bake kernelsu-y75.ko            rewrite 35 pruned UND symbols -> SHN_ABS @ link+slide
        │
        ▼  _ko_check.py            KO_STATIC_OK gate (never insmod an unverified module)
   insmod (ONE attempt / boot)     kernelsu.ko live, ksud debug info version 32525
        │
        ▼  ksud late-load          mount-ns switch, install ksud, promote modules,
                                   load sepolicy.rule, apply system.prop,
                                   run service.sh, refresh Manager
        ▼
   KernelSU Manager -> "Working"   apps get su; modules run
```

## Why `late-load` and not just `insmod` + `services`

`ksud late-load` is the canonical activation. Plain `ksud services` only runs
the service-stage scripts; it does **not** switch to init's mount namespace,
load each module's `sepolicy.rule`, or apply `system.prop`. On this device that
matters: a module's abstract-socket SELinux rules and properties are applied by
`late-load`, so `late-load` is what makes modules fully functional.

## Daily use — Path A: the starter (automated)

Device (Termux), after each reboot:
```sh
root        # this repo's root command (Shizuku must be running)
ksu-up      # bakes + loads KernelSU + runs late-load + prints status
```
then open the **KernelSU Manager** app → *Working*.

Laptop (adb), same result:
```sh
kernelsu/kit/ksu-up-laptop.sh [serial]
```

`ksu-up` is idempotent: if KernelSU is already live it only prints status.
One `insmod` per boot — if it misses, reboot and run once.

## Daily use — Path B: manual (by hand)

Every step the starter automates, for people who want to do it themselves
(device-side; `su -c` is this repo's Termux root client):

```sh
# 0. root first (repo `root` command), then:
# 1. read this boot's KASLR slide
su -c '/data/local/tmp/y75_full perfslide'          # -> "... slide=0x........"
# 2. bake the module for that slide
python3 p1_und_abs_y75.py --in kernelsu-y75.ko --out baked.ko --slide 0x<SLIDE>
# 3. static-verify (MUST print KO_STATIC_OK)
python3 _ko_check.py baked.ko 0x<SLIDE>
# 4. load it (ONE attempt per boot)
su -c 'cp baked.ko /data/local/tmp/ksu-baked.ko && chmod 644 /data/local/tmp/ksu-baked.ko && insmod /data/local/tmp/ksu-baked.ko'
# 5. activate
su -c '/data/adb/ksud late-load --package-name me.weishu.kernelsu'
# 6. verify
su -c 'grep "^kernelsu " /proc/modules'             # -> kernelsu ... Live
su -c '/data/adb/ksud debug info'                   # -> version: 32525, late_load: true
```

The Manager APK and `ksud` are **MengWanYu's signed artifacts** (see
[credits](../NOTICE)); the `.ko` is built for `KSU_VERSION=32525` and his
manager-signature hash, so use his published Manager + `ksud` (linked from
[`kernelsu/BUILD.md`](../kernelsu/BUILD.md)).

## Requirements / matching

This `.ko` is bound to **one exact kernel**: `4.14.186-gc22a764f2-dirty` on
`PD2150F_EX_A_38.21.9`. The vermagic, the 35 baked symbol addresses, and the
`security_hook_heads` offset are all measured from that build. **A different
firmware build will not load it** — match model + build + `uname -r` first
(see [DEVICE_AND_TARGET.md](DEVICE_AND_TARGET.md)).