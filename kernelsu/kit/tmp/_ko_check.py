#!/usr/bin/env python3
import os, struct, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
from p1_und_abs_y75 import Y75_ADDRS
KO = sys.argv[1]
EXPORTS = set(x.split()[0] for x in open(os.path.join(_HERE, "exported_symbols_389.txt")) if x.strip())
SLIDE = int(sys.argv[2], 16)
data = open(KO, "rb").read()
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
    s["name"] = data[stro+s["name_off"]:data.index(b"\0", stro+s["name_off"])].decode()
by = {s["name"]: s for s in secs}
modinfo = data[by[".modinfo"]["off"]:by[".modinfo"]["off"]+by[".modinfo"]["size"]]
vermagic = [l for l in modinfo.split(b"\0") if l.startswith(b"vermagic=")]
print("vermagic:", vermagic)
vv = by.get("__versions")
if vv:
    bad = sum(1 for i in range(vv["size"]//64)
              if (nm := data[vv["off"]+i*64+8:vv["off"]+i*64+64].split(b"\0")[0]) and not nm.startswith(b"X"))
    print("__versions entries:", vv["size"]//64, "non-junked:", bad)
rela = by.get(".rela.dyn") or by.get(".rela.init.text")
found = 0
for s in secs:
    if s["name"].startswith(".rela"):
        for j in range(s["size"]//24):
            r_off, r_info, r_add = struct.unpack_from("<QQQ", data, s["off"]+j*24)
            if r_off == 0x160:
                print("RELA @0x160 in", s["name"], "addend=%#x" % r_add)
                found += 1
syms = [s for s in secs if s["type"] == 2][0]
sstro = secs[syms["link"]]["off"]
und, abs_checked = [], 0
for i in range(syms["size"]//24):
    o = syms["off"]+i*24
    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", data, o)
    nm = data[sstro+st_name:data.index(b"\0", sstro+st_name)].decode("utf-8", "replace")
    if st_shndx == 0xFFF1 and nm and 0xffffff8000000000 <= st_value < 0xffffffffffffffff:
        abs_checked += 1
    if st_shndx == 0 and nm and nm not in EXPORTS:
        und.append(nm)
print("SHN_ABS address-bearing:", abs_checked, "unresolved UND not in exports:", und)
bad_slide = [(nm, hex(st_value), hex(Y75_ADDRS[nm] + SLIDE))
             for i in range(syms["size"]//24)
             for (st_name, st_info, st_other, st_shndx, st_value, st_size)
             in [struct.unpack_from("<IBBHQQ", data, syms["off"]+i*24)]
             for nm in [data[sstro+st_name:data.index(b"\0", sstro+st_name)].decode("utf-8", "replace")]
             if st_shndx == 0xFFF1 and nm in Y75_ADDRS and not nm.startswith("__crc_")
             and st_value != Y75_ADDRS[nm] + SLIDE]
print("bad slide addresses:", bad_slide)
assert vermagic and b"4.14.186-gc22a764f2-dirty" in vermagic[0]
assert found >= 1 and abs_checked >= 35 and not und and not bad_slide
print("KO_STATIC_OK")
