#!/data/data/com.termux/files/usr/bin/sh
# ============================================================================
# Y75 KernelSU starter kit installer - run inside Termux:  sh install.sh
#
# Stages the bake kit into Termux home and installs the `ksu-up` daily command.
# This step needs NO root (it only copies files inside Termux). `ksu-up` needs
# root at runtime (run `root` first). One-time prerequisite: pkg install python.
# ============================================================================
set -u
D=$(cd "$(dirname "$0")" && pwd)
PREFIX=${PREFIX:-/data/data/com.termux/files/usr}
KIT=$PREFIX/share/y75_ksu_kit
TPL_EXPECT=452c88eb103f8bc0a54375bc737d3aec6bbd6d9e91cb2a493770913b9f0cd432
say() { echo "[*] $*"; }
die() { echo "[!] $*"; exit 1; }

[ "$(id -u)" = "0" ] && die "run this in Termux, not in a root shell"
for f in tmp/kernelsu-y75.ko tmp/p1_und_abs_y75.py tmp/_ko_check.py tmp/exported_symbols_389.txt bin/ksu-up; do
  [ -f "$D/$f" ] || die "package incomplete (missing $f)"
done

say "staging kit into $KIT"
mkdir -p "$KIT" || die "mkdir $KIT failed"
cp -f "$D"/tmp/kernelsu-y75.ko "$D"/tmp/p1_und_abs_y75.py "$D"/tmp/_ko_check.py "$D"/tmp/exported_symbols_389.txt "$KIT"/ || die "copy kit failed"
chmod 644 "$KIT"/kernelsu-y75.ko "$KIT"/p1_und_abs_y75.py "$KIT"/_ko_check.py "$KIT"/exported_symbols_389.txt 2>/dev/null

# integrity: the template module must be the verified P84b build
if command -v sha256sum >/dev/null 2>&1; then
  TPL=$(sha256sum "$KIT/kernelsu-y75.ko" | cut -d' ' -f1)
  [ "$TPL" = "$TPL_EXPECT" ] || die "template hash mismatch ($TPL) - package corrupted, re-copy the zip"
  say "template integrity OK"
fi

say "installing ksu-up -> $PREFIX/bin/ksu-up"
cp -f "$D/bin/ksu-up" "$PREFIX/bin/ksu-up" || die "copy ksu-up failed"
chmod 755 "$PREFIX/bin/ksu-up"

echo
if command -v python3 >/dev/null 2>&1; then
  say "python3 found: $(command -v python3)"
else
  echo "[!] WARNING: python3 not found. ksu-up needs it to bake the module."
  echo "    Run once:  pkg install python    then you're set."
fi

cat <<EOF

Installed. Daily use (a reboot = stock; repeat after each reboot):
  1. start Shizuku, then:   root          (your repo's root command)
  2. run:                   ksu-up        (loads KernelSU + readies Manager)
  3. open the KernelSU Manager app  ->  should show "Working"

Notes:
  - ONE insmod attempt per boot. If it misses, reboot then run ksu-up once.
  - ksu-up is safe to re-run: it skips the load when KernelSU is already live.
  - RAM-only: nothing is flashed; a manual reboot restores stock.
EOF