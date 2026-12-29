# Research timeline (authorized V2117 device)

Chronological record of the authorized-device work on the owner's vivo Y75
V2117. **Official firmware retrieval was the first step**, before any exploit
or root work. Only artifacts published in this repository are linked; other
work was captured in device session logs.

| Date | Milestone | Repository evidence |
| :--- | :--- | :--- |
| 2026-12-16 | **Official firmware retrieval (first step).** Protocol analysis of stock `com.bbk.updater` `v3.1.6.8_eu`; global host `sysupgrade-api.vivoglobal.com`, AES `jvq_param=`, `/pk/redirPost.do`. Retrieved full block OTA for `PD2150F_EX_A_38.21.9` (`4,888,240,015` B, SHA-256 `2ff7a295…`), 3 delta packages, and diagnosed `retcode 210` | [`FIRMWARE_RETRIEVAL_GUIDE.md`](FIRMWARE_RETRIEVAL_GUIDE.md) |
| 2026-12-17..18 | Kernel extraction from the official OTA `boot.img`; `vmlinux_389.elf` produced, `targets/y75_389/target.h` pinned from it | [`targets/y75_389/target.h`](../targets/y75_389/target.h) |
| 2026-12-18 | Gates 6a/6b: KASLR slide and read primitive verified; keeper processes needed `setsid()` + ignore SIGHUP/TERM/INT/PIPE + `/dev/null` after adb shell exit killed them. Gate 7 `retain` NO-GO (3 post-chain panics); fake-PGD route retired | [`STABILITY_RESEARCH.md`](STABILITY_RESEARCH.md) |
| 2026-12-19 | Direct-chain cred experiments (`credswap_full`, `credswap2_full`), AVC and `permmap` stage runs | device session logs |
| 2026-12-20 | Capability-set and confined uid-0 iteration (`capbset`, `capd`, `auto_perm`) | device session logs |
| 2026-12-21 | Kernel symbol offsets finalised; Phase A deployed and device-tested: Termux + Shizuku `rish`, Bionic `rootclient`, framed/pty `su`, `root-status`, `allowed_uids`; second root attempt in one boot caused a reboot → one-attempt-per-boot rule confirmed | [`TERMUX_SHIZUKU_SETUP.md`](TERMUX_SHIZUKU_SETUP.md) |
| 2026-12-22 | Direct real-cred graft + `Y75_LINGER`; first kernel-domain root helper (`u:r:kernel:s0`); targeted SELinux permissive map implemented with libsepol type IDs from this device's policy | [`STABILITY_RESEARCH.md`](STABILITY_RESEARCH.md) |
| 2026-12-23 | `Y75_KEEP_ENFORCING=1` + `Y75_PERM_TARGETED=1`: root with `getenforce=Enforcing`; type `1441` added for Termux `su`; proven build `25260419…` | [`STABLE_CHECKPOINT_20261225.md`](STABLE_CHECKPOINT_20261225.md) |
| 2026-12-24 | Multiple experimental builds and checkpoints; `25260419…` confirmed as the last known working deployed build; `98b36241…` adds chain-park / validated-node / permmap retry | device session logs |
| 2026-12-25 ~06:55 | Dec 23 zip root succeeded on boot `9566ad5c…`; after Termux exited the helper died (`root helper gone`, stale socket, uid-0 zombie `27006` exit 0) | device session logs |
| 2026-12-25 ~14:56 | **Stable checkpoint:** minimal `rootd_serve()` detach patch built as `01f287e5…`, installed via Termux `install.sh`, root once on boot `8860e919…`; anchor `10276` survived `am force-stop com.termux`; selective Enforcing verified; 2-hour read-only soak **passed 24/24** (15:13–17:13 IST) | [`STABLE_CHECKPOINT_20261225.md`](STABLE_CHECKPOINT_20261225.md) |
| 2026-12-26 ~17:00 | **Bug A fix:** `permmap_run()` detached with `setsid()`, `SIG_IGN`, `/dev/null` so session teardown cannot kill the two `permmap` keepers; payload `185cce05…`, complete 12-file zip `40d5dfbf…` verified on boot `39d752e3…` with `Enforcing=1` | [`src/rootchain.c`](../src/rootchain.c), [`packages/y75_rootkit_20261225_stable.zip`](../packages/y75_rootkit_20261225_stable.zip) |
| 2026-12-26..27 | **KernelSU path opened.** Upstream KernelSU dropped non-GKI after v0.9.5; sourced MengWanYu's GPL-2.0 4.14 port (`build/ksu-src`) + signed Manager/`ksud` (`KSU_VERSION=32525`); Gate A `hello-y75.ko` insmod OK with Enforcing kept | [`kernelsu/BUILD.md`](../kernelsu/BUILD.md), [`NOTICE`](../NOTICE) |
| 2026-12-28 | **Gates B/C/D + P84/P84b.** `kernelsu.ko` insmod stable on boot `b90ed70d` after 4 vendor-compat fixes (policydb offsets, `setenforce` ro_after_init, `is_ksu_domain`, `filp_open` cred donor); Manager "Working" + `su`; a module installed from the Manager; **P84/P84b** driver-fd-after-exec fixed Manager module install/update; template `452c88eb…` → baked `b8be7fb5…` | [`kernelsu/patches/`](../kernelsu/patches/), [`evidence/gateB_insmod.log`](../evidence/gateB_insmod.log), [`evidence/gateD_lateload.log`](../evidence/gateD_lateload.log) |
| 2026-12-29 | **Late-load activation + starter kit.** Identified `ksud late-load` as the canonical activation (mount-ns + `sepolicy.rule` + `system.prop` + services + Manager refresh); built device (`ksu-up`) + laptop (`ksu-up-laptop.sh`) starters; verified on boot `a5d9b330`: insmod RC=0 version 32525, late-load started module daemon + sockets + props, Manager 32525 == module; bake determinism reproduces `b8be7fb5…`; Manager UI screenshot captured | [`kernelsu/kit/`](../kernelsu/kit/), [`evidence/`](../evidence/), [`KERNELSU_LATELOAD.md`](KERNELSU_LATELOAD.md) |

## Key lessons carried into the stable checkpoint

1. Official firmware provenance first: exact-build kernel/platform verification
   came from vivo's own OTA server, not third-party mirrors.
2. A root helper must be a proper daemon (`setsid()`, signal ignores, `/dev/null`
   stdio) or Termux/adb session teardown kills it and leaves a stale socket.
3. The CVE's dangling waiter stacks require `Y75_LINGER` to park the
   coordinator forever; two `permmap` keepers pin the fake SELinux node.
4. Targeted per-domain permissive keeps `Enforcing=1` while allowing the
   kernel/shell/Termux domains; global permissive is not needed.
5. One root attempt per boot; in-boot retries risk kernel panics/reboots.
6. Keep RAM-only: no flashing, no partition writes; the KernelSU LKM is loaded
   in RAM only through late-load, and a manual reboot restores stock.
