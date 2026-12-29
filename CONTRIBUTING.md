# Contributing

This repository documents an authorized-device, RAM-only temporary root for the
vivo Y75 V2117. Contributions are welcome for documentation, verification logs,
defensive analysis and cleaner scripts, subject to:

1. **Authorized hardware only.** No instructions for devices you do not own or
   are not permitted to test.
2. **No persistence or flashing.** Do not propose boot/system/vendor writes,
   bootloader unlocks or OTA tampering. RAM-only KernelSU **late-load** (the
   `kernelsu/` layer) is in scope — it is cleared on reboot and writes nothing —
   but boot-integrated or permanent KernelSU/Magisk/LKM installs are not.
3. **Keep builds reproducible.** Any change to `src/` must rebuild
   `payload/y75_full` via `tools/build.sh`, refresh
   `checkpoints/20261225_STABLE/MANIFEST.txt`, and update the pinned hash in
   `README.md`, `NOTICE` and the relevant checkpoint doc.
4. **Safety first.** Do not disable thermal or charging protections in any
   module/profile config (thermal-off, charge-bypass, FPS thermal unlock);
   this repo ships no module configs. Do not kill `y75_full permmap` or
   `y75_full credswap` processes during a live root session.
5. **Evidence over claims.** Include boot_id, hashes, `/proc` or `dmesg`
   evidence, and state what was not verified.
6. **KernelSU layer is GPL-2.0.** `kernelsu/kit/tmp/kernelsu-y75.ko` and
   `kernelsu/patches/` derive from MengWanYu's GPL-2.0 4.14 port. Keep the
   Corresponding Source complete (upstream link + patches); refresh
   `kernelsu/BUILD.md`, `packages/SHA256SUMS.txt`, the repo MANIFEST and the
   README hash table when the module changes.

See [docs/STABILITY_RESEARCH.md](docs/STABILITY_RESEARCH.md) for the local
stability rules this checkpoint follows.
