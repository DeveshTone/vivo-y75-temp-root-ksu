# Contributing

## About this project

This repository documents a RAM-only temporary root and KernelSU late-load
setup for the **vivo Y75 4G (`V2117`)** on firmware
`PD2150F_EX_A_38.21.9` and kernel `4.14.186-gc22a764f2-dirty`.

It contains:

- the reproducible GhostLock (`CVE-2026-43499`) root payload and source;
- the device-built 4.14 KernelSU kernel module, patches and rebuild notes;
- device (Termux) and laptop (adb) starters;
- measured evidence, hashes and limitations.

The project targets the exact device, firmware and kernel documented in
[docs/DEVICE_AND_TARGET.md](docs/DEVICE_AND_TARGET.md). It is not a
general-purpose root tool or a bootloader-unlock method.

## Ways to contribute

- **Verification reports** from owners of the same model, firmware, kernel
  and page size (4096).
- **Documentation fixes** — unclear steps, broken links, incorrect hashes.
- **Script improvements** that preserve the RAM-only design.
- **Bug reports** with the exact command, output and boot state.

Ports for other devices or firmware builds belong in their own repositories;
this project stays tied to its documented target.

## Ground rules

1. **Authorized hardware only.** Test only on devices you own or are
   permitted to test.
2. **RAM-only scope.** Do not add boot, system or vendor image writes,
   bootloader unlocking, OTA modification, or persistent root/LKM installs.
   KernelSU late-load here is cleared by a manual reboot.
3. **Evidence over claims.** Include the firmware build, kernel, page size,
   `boot_id`, the commands and their output, and state what was not verified.
4. **Keep builds reproducible.** Changes under `src/` must rebuild
   `payload/y75_full` with `tools/build.sh` and update the pinned hashes and
   `checkpoints/20261225_STABLE/MANIFEST.txt`.
5. **KernelSU layer is GPL-2.0.** `kernelsu/kit/tmp/kernelsu-y75.ko` and
   `kernelsu/patches/` derive from MengWanYu's GPL-2.0 4.14 port. Keep the
   patch series and [kernelsu/BUILD.md](kernelsu/BUILD.md) in sync.
6. **No re-hosting third-party binaries.** Link to the official upstream
   releases for the KernelSU Manager APK and `ksud`. Do not bundle modules or
   third-party APKs.
7. **Privacy.** Never post serial numbers, IMEIs, account names or personal
   data.

## Submitting a change

1. Open an issue for larger changes or a new verification result.
2. Keep pull requests focused and explain what changed and how it was tested.
3. Run the repository checks before submitting:

   ```sh
   ./tools/verify_hashes.sh
   ```

   For module changes, follow [kernelsu/BUILD.md](kernelsu/BUILD.md) and
   confirm the baked module passes `kernelsu/kit/tmp/_ko_check.py`
   (`KO_STATIC_OK`).

## Safety

Temporary root exercises a kernel memory-corruption bug. A failed attempt can
panic or reboot the device. Back up data you cannot lose and read
[docs/LIMITATIONS.md](docs/LIMITATIONS.md) before running or changing
anything.
