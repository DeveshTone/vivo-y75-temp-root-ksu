#!/usr/bin/env python3
"""und_abs for Y75: rewrite UND symtab entries of kernelsu-y75.ko to SHN_ABS.

The 4.14 module loader's simplify_symbols() treats SHN_ABS entries as
already-done and skips resolve_symbol()/check_version entirely -> no kernel
export lookup, no "Unknown symbol" failure, for the vendor-pruned / unexported
symbols the KernelSU LKM references.

Per entry: st_shndx 0 (SHN_UNDEF) -> 0xFFF1 (SHN_ABS)   [+6, 2 bytes]
           st_value  0 -> link_addr + slide            [+8, 8 bytes]

Addresses are LINK-space (KIMAGE base 0xffffff8008080000, slide=0) measured
from symbols/vmlinux_389.elf / kallsyms_389.txt / offsets_389.json for
PD2150F_EX_A_38.21.9 (4.14.186-gc22a764f2-dirty). The Y75 kernel applies a
per-boot KASLR slide (e.g. 0x174ca00000, 0x8458000000), so RUN THIS PER BOOT
with the slide leaked by the stable root helper:

    python3 p1_und_abs_y75.py --in kernelsu-y75.ko --out kernelsu-final.ko --slide 0x8458000000

Usage:
  p1_und_abs_y75.py --in X.ko --out Y.ko [--slide 0xHEX]
  p1_und_abs_y75.py --verify Y.ko
"""
import argparse, os, struct, sys

Y75_ADDRS = {
    # ---- recovered from symbols/kallsyms_389.txt (unexported, pruned or not exported) ----
    "__flush_dcache_area":    0xffffff80080a5b18,
    "__get_task_comm":        0xffffff80082aae04,
    "__put_task_struct":      0xffffff80080b14bc,
    "__rcu_read_unlock":      0xffffff8008153144,
    "alloc_uid":              0xffffff80080c6eb4,
    "anon_inode_getfile":     0xffffff80082fd59c,
    "ext4_unregister_sysfs":  0xffffff80083aa2b8,
    "find_vpid":              0xffffff80080e064c,
    "free_uid":               0xffffff80080c6e24,
    "fsnotify_add_mark":      0xffffff80082f8760,
    "fsnotify_alloc_group":   0xffffff80082f7aec,
    "fsnotify_destroy_mark":  0xffffff80082f82a8,
    "fsnotify_init_mark":     0xffffff80082f8c88,
    "fsnotify_put_group":     0xffffff80082f7a80,
    "fsnotify_put_mark":      0xffffff80082f7ce4,
    "get_pid_task":           0xffffff80080e0ab0,
    "init_pid_ns":            0xffffff800a44b888,
    "kallsyms_lookup":        0xffffff800819d848,
    "kallsyms_lookup_name":   0xffffff800819d3c0,
    "kfree_call_rcu":         0xffffff8008157a08,
    "kick_all_cpus_sync":     0xffffff8008194708,
    "ktime_get":              0xffffff8008179ce0,
    "probe_kernel_read":      0xffffff800822ac1c,
    "probe_kernel_write":     0xffffff800822ad00,
    "register_kretprobe":     0xffffff80081c2a90,
    "static_key_initialized": 0xffffff800a42db04,
    "stop_machine":           0xffffff80081b39a4,
    "strncpy_from_unsafe":    0xffffff800822ade4,
    "synchronize_rcu":        0xffffff8008157cec,
    "task_work_add":          0xffffff80080e1078,
    "unregister_kretprobe":   0xffffff80081c2e60,
    # ---- measured by disasm (pruned from kallsyms; see PHASE1_BUILD_FINDINGS.md) ----
    "register_kprobe":        0xffffff80081c1c6c,  # bl target in register_kretprobe+0x160; addr/mutex/kprobe_table shape
    "unregister_kprobe":      0xffffff80081c2400,  # thunk: mov w1,#1; str x0,[sp]; bl unregister_kprobes(0x81c22e8)
    "__set_fixmap":           0xffffff80080a6364,  # BUG_ON(sub w8,w0,#1;cmp #0x5ca); __fix_to_virt; bm_pte store; dsb/tlbi
    # ---- from symbols/offsets_389.json (not in .symtab) ----
    "init_mm":                0xffffff800a4b3d68,  # init_task.active_mm RELA chain
    # ---- module-own CRC (harmless; nothing imports it) ----
    "__crc_ksu_koreloc_resolve": 1,
}

def rd_sections(data):
    e_shoff = struct.unpack_from("<Q", data, 0x28)[0]
    e_shentsize = struct.unpack_from("<H", data, 0x3a)[0]
    e_shnum = struct.unpack_from("<H", data, 0x3c)[0]
    e_shstrndx = struct.unpack_from("<H", data, 0x3e)[0]
    secs = []
    for i in range(e_shnum):
        o = e_shoff + i * e_shentsize
        (name, stype, flags, addr, off, size, link, info, align, entsize) = struct.unpack_from("<IIQQQQIIQQ", data, o)
        secs.append(dict(idx=i, name_off=name, type=stype, off=off, size=size, link=link, entsize=entsize))
    stro = secs[e_shstrndx]["off"]
    for s in secs:
        end = data.index(b"\0", stro + s["name_off"])
        s["name"] = data[stro + s["name_off"]:end].decode()
    return secs

_HERE = os.path.dirname(os.path.abspath(__file__))
EXPORTS = set()
try:
    for ln in open(os.path.join(_HERE, "exported_symbols_389.txt")):
        EXPORTS.add(ln.split()[0])
except FileNotFoundError:
    pass  # empty -> every unknown UND is reported

def process(path_in, path_out, slide):
    data = bytearray(open(path_in, "rb").read())
    secs = rd_sections(bytes(data))
    syms = [s for s in secs if s["type"] == 2][0]  # SHT_SYMTAB
    stro = secs[syms["link"]]["off"]
    n = syms["size"] // 24
    baked, missed = [], []
    for i in range(n):
        o = syms["off"] + i * 24
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", data, o)
        if st_shndx != 0:  # only UND
            continue
        end = bytes(data).index(b"\0", stro + st_name)
        nm = bytes(data[stro + st_name:end]).decode("utf-8", "replace")
        if nm in Y75_ADDRS:
            val = (Y75_ADDRS[nm] + slide) & 0xFFFFFFFFFFFFFFFF
            struct.pack_into("<H", data, o + 6, 0xFFF1)
            struct.pack_into("<Q", data, o + 8, val)
            baked.append((nm, val))
        elif nm in EXPORTS or not nm:
            pass  # resolvable against vendor __ksymtab; leave UND
        else:
            missed.append(nm)
    print("baked %d UND -> SHN_ABS (slide=0x%x)" % (len(baked), slide))
    for nm, v in sorted(baked):
        print("  %-32s -> %#018x" % (nm, v))
    if missed:
        print("ERROR: UND symbols not in Y75 table (loader will fail on these):")
        for nm in missed:
            print("   ", nm)
        return 1
    open(path_out, "wb").write(bytes(data))
    print("wrote", path_out)
    return 0

def verify(path):
    data = open(path, "rb").read()
    secs = rd_sections(data)
    syms = [s for s in secs if s["type"] == 2][0]
    stro = secs[syms["link"]]["off"]
    n = syms["size"] // 24
    und, ab = [], []
    for i in range(n):
        o = syms["off"] + i * 24
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", data, o)
        if st_shndx == 0:
            end = data.index(b"\0", stro + st_name)
            und.append(data[stro + st_name:end].decode("utf-8", "replace"))
        elif st_shndx == 0xFFF1:
            end = data.index(b"\0", stro + st_name)
            ab.append((data[stro + st_name:end].decode("utf-8", "replace"), st_value))
    print("SHN_ABS entries: %d" % len(ab))
    for nm, v in sorted(ab):
        print("  %-32s %#018x" % (nm, v))
    print("remaining UND (must all be real exports): %d" % len(und))
    for nm in sorted(und):
        print("   ", nm)
    return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--out")
    ap.add_argument("--slide", default="0")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    if a.verify:
        sys.exit(verify(a.inp))
    sys.exit(process(a.inp, a.out, int(a.slide, 0)))
