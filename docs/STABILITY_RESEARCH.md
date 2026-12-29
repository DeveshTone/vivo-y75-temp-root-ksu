# Stability research and rules

Findings and operating rules from authorized-device testing that govern the
daily-use checkpoint.

## Session teardown (fixed in 2026-12-25 checkpoint)

- Device testing on 2026-12-18 showed keeper processes died when `adb shell`
  exited (`SIGHUP`). The pattern adopted was `setsid()` + ignore
  `SIGHUP`/`TERM`/`INT`/`PIPE` + `/dev/null` stdio.
- A Termux read agent was also killed on shell exit when its pipe read end
  closed; its child now calls `setsid()` and redirects stdio to `/dev/null`.
- `setsid(2)` / `signal(7)`: session leader / controlling process teardown
  sends `SIGHUP` to the foreground process group; default actions of `SIGHUP`,
  `SIGTERM`, `SIGINT` terminate; ignored signals survive `execve`.

The Dec 23 root helper had only `SIGPIPE` ignored and no `setsid()`. The
2026-12-25 checkpoint applies the pattern above in `rootd_serve()`, plus a
never-exit supervisor loop on the anchor. See
[STABLE_CHECKPOINT_20261225.md](STABLE_CHECKPOINT_20261225.md).

## Dangling kernel state pinned until manual reboot

- `Y75_LINGER=1` parks the coordinator forever so the CVE's dangling
  `pi_blocked_on` stack pointers stay valid.
- The fake SELinux `permissive_map` pointer points into a userspace skb page
  pinned by two `permmap` holder processes; killing them or letting the page be
  reclaimed can crash the kernel. The two holder processes must stay alive
  until reboot; do not kill `y75_full permmap`.
- The anchor holds a grafted root credential copied from `init_cred` without an
  incremented usage count; it is supervised to never exit and OOM-protected by
  `rootd_protect()`.

## One attempt per boot

`rootme.sh` records `boot_id` in `/data/local/tmp/rootme_bootid` and refuses a
second attempt in the same boot. In-boot retries corrupted kernel state and
rebooted the phone during development. A cold-boot miss (or a panic/reboot
from the intermittent rt_mutex placement race) costs one reboot cycle: start
Shizuku and run `root` once on the fresh boot.

## Soak gate and honest limits

- Stability is gated on a 2–4 hour soak with periodic `su -c id`, `uptime`,
  `getenforce` and helper-alive checks.
- An older Dec 22 Permissive build (8 samples passed from 41 min to 1:16
  uptime, then rebooted) failed this gate. That failure is why the 2-hour soak
  (24/24 samples) on the stable build is treated as the final gate rather than
  an unconditional guarantee.
- `init_cred.usage` is not incremented, and cold-boot acquisition remains a
  race (one attempt per boot), so arbitrary untested uptime is not claimed.

## Access control and RAM-only scope

- `rootd_serve()` checks `SO_PEERCRED` against uid 0, uid 2000 and
  `/data/local/tmp/allowed_uids` (Termux uid `10228` added by `install.sh`).
- Symlink `/data/local/tmp/rootsu -> /data/local/tmp/y75_full` is required:
  a literal file named `su` under `/data/local/tmp` gets `EPERM` on this ROM.
- Static glibc binaries (including `y75_full`) get `SIGSYS` inside the Termux
  app seccomp filter, so Termux `su` uses the small NDK/Bionic `rootclient`.
- Everything is RAM-only: no `boot`, `system`, `persist` or `vendor` writes and
  no bootloader unlock. The KernelSU LKM is loaded only in RAM through
  late-load and is cleared by a manual reboot.
