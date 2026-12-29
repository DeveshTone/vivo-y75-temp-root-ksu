#!/usr/bin/env bash
# ============================================================================
# ksu-up-laptop.sh - vivo Y75 V2117: KernelSU bring-up FROM LAPTOP (adb).
# adb-side mirror of the device-side `ksu-up` (Termux). Same RAM-only flow:
#   read this boot's KASLR slide -> bake kernelsu-y75.ko -> static-verify
#   (KO_STATIC_OK) -> ONE insmod -> `ksud late-load` activation -> status.
#
# Prereq: device rooted once this boot (repo `root` in Termux+Shizuku, or
#         `adb shell sh /data/local/tmp/rootme.sh`). A miss needs a reboot.
# Usage:  ./ksu-up-laptop.sh [serial]     (serial optional; uses default device)
# Env:    ADB   adb command (default: adb)
# ============================================================================
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
KIT="$HERE/tmp"
KO_TPL="$KIT/kernelsu-y75.ko"
BAKE="$KIT/p1_und_abs_y75.py"
KOCHECK="$KIT/_ko_check.py"
L=/data/local/tmp
ADB=${ADB:-adb}
SER=${1:-${ANDROID_SERIAL:-}}
[ -n "$SER" ] && ADB="$ADB -s $SER"
shl(){ $ADB shell "$1" </dev/null 2>&1; }
rsu(){ $ADB shell "$L/rootsu -c '$1'" </dev/null 2>&1; }
say(){ echo "[*] $*"; }
die(){ echo "[!] $*"; exit 1; }

[ -f "$KO_TPL" ] || die "kit missing: $KO_TPL"
command -v python3 >/dev/null 2>&1 || die "python3 required (bake/verify)"

say "== 0. pre-state =="
shl 'echo boot=$(cat /proc/sys/kernel/random/boot_id); echo up=$(cut -d. -f1 /proc/uptime)s; echo enforce=$(getenforce)'

say "== 1. root (ONE attempt only if not already rooted) =="
if rsu 'id' 2>/dev/null | grep -q 'uid=0'; then
  say "  root already live - skip"
else
  say "  running rootme.sh (a miss needs a REBOOT before retry)"
  shl "sh $L/rootme.sh" | tail -5
  rsu 'id' 2>/dev/null | grep -q 'uid=0' || die "ROOT FAILED - reboot, then run once on a fresh boot"
fi
BOOT=$(shl 'cat /proc/sys/kernel/random/boot_id' | tr -d '\r\n')

if rsu '[ -d /sys/module/kernelsu ] && echo Y' 2>/dev/null | grep -q Y; then
  say "== KernelSU already live - nothing to do (reboot to set up again) =="
else
  if rsu "cat $L/ksu_up_bootid 2>/dev/null" 2>/dev/null | grep -q "$BOOT"; then
    die "insmod already attempted this boot and is not live - REBOOT, then run once"
  fi
  say "== 2. read KASLR slide =="
  SLIDE=$(rsu "$L/y75_full perfslide" | grep -o 'slide=0x[0-9a-f]*' | tail -1 | cut -d= -f2)
  [ -n "$SLIDE" ] || die "  NO SLIDE - abort"
  say "  SLIDE=$SLIDE"
  say "== 3. bake + static verify =="
  KO="$KIT/baked.ko"
  python3 "$BAKE" --in "$KO_TPL" --out "$KO" --slide "$SLIDE" | tail -1
  CHK=$(python3 "$KOCHECK" "$KO" "$SLIDE" | tail -1)
  [ "$CHK" = "KO_STATIC_OK" ] || die "  static check failed ($CHK) - NOT loading"
  say "  KO_STATIC_OK"
  say "== 4. push + insmod (ONE attempt) =="
  rsu "echo $BOOT > $L/ksu_up_bootid" >/dev/null 2>&1
  $ADB push "$KO" "$L/ksu-baked.ko" 2>&1 | tail -1
  shl "chmod 644 $L/ksu-baked.ko"
  rsu "insmod $L/ksu-baked.ko; echo INSMOD_RC=\$?"
  rsu '[ -d /sys/module/kernelsu ] && echo Y' 2>/dev/null | grep -q Y || die "  not live after insmod - do NOT retry this boot"
  rm -f "$KO"
  say "== 5. activate (ksud late-load) =="
  rsu '/data/adb/ksud late-load --package-name me.weishu.kernelsu' >/dev/null 2>&1
  sleep 5
fi

say "== 6. status =="
rsu 'echo kernelsu=$(grep -c "^kernelsu " /proc/modules); echo enforce=$(getenforce); /data/adb/ksud debug info 2>/dev/null | sed -n "1p;7p;8p"'
say "done - open the KernelSU Manager app; it should show Working."