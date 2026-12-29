# Evidence

Real on-device measurements, "evidence over claims". Every log below was
captured on the owner's **vivo Y75 V2117** (PD2150F_EX, `PD2150F_EX_A_38.21.9`,
kernel `4.14.186-gc22a764f2-dirty`), boot `a5d9b330…`, 2026-12-29.

| File | Proves | How to re-verify |
| :-- | :-- | :-- |
| `bake_determinism.txt` | the baker reproduces the on-device-verified module byte-for-byte | offline: `kernelsu/kit/tmp/` + python3 (no device) |
| `gateB_insmod.log` | `insmod` of the baked module → `KSU_LIVE`, `version 32525`, no panic, Enforcing kept | on a rooted device: `ksu-up-laptop.sh` |
| `gateD_lateload.log` | `ksud late-load` activates services + sepolicy + system.prop + Manager | on a rooted device: after Gate B |
| `manager_working_32525.jpg` | Manager UI: **Working [Jailbreak mode]**, version `32525-6`, Manager `3.2.5-CoolAPK-MengWanYu (32525-6)`, kernel `4.14.186-gc22a764f2-dirty`, device `vivo V2117`, SELinux **Enforcing** (fingerprint `vivo/2116i/2116:13/TP1A.220624.014/compiler09011945:user/release-keys`) | visual check; cross-reference Gate D |

Root-side stability evidence (2-hour soak, 24/24 samples) is in
[`docs/STABLE_CHECKPOINT_20261225.md`](../docs/STABLE_CHECKPOINT_20261225.md).

## Note on the test module

`gateD_lateload.log` shows a test module (a performance-tuning module, named in
its own log output) being started by late-load. It was installed on the test
device **only to demonstrate** that late-load runs a module's `service.sh`,
loads its `sepolicy.rule`, and applies its `system.prop`. **That module is not
part of this repo** — modules are user-specific. The late-load mechanism itself
is generic and module-agnostic.

## Reproducing the determinism check (no device)

```sh
cd kernelsu/kit/tmp
python3 p1_und_abs_y75.py --in kernelsu-y75.ko --out /tmp/b.ko --slide 0x1e2d800000
sha256sum /tmp/b.ko     # must equal b8be7fb55672582b77f290280b4b730f68e83c9be5254836969f4713c81b0a45
python3 _ko_check.py /tmp/b.ko 0x1e2d800000   # must print KO_STATIC_OK
```