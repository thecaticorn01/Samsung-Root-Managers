#!/system/bin/sh
#
# load-susfs.sh — load the KMI-matched, fork-agnostic SusFS guard LKM.
#
# Works under any KernelSU-family manager (KernelSU Next, BakaSU, FinaSU): the
# guard module resolves the loaded manager's allow predicate at run time, so it
# does not link against a specific fork. Safe to run more than once — it refuses
# to load a second copy without a reboot.
#
# Called automatically from post-fs-data.sh / service.sh (gated by the module's
# enable/disable toggle in your manager), and can also be run by hand:
#   su -c 'sh /data/adb/modules/susfs_guard_autoload/load-susfs.sh'
#
# Optional overrides: create /data/adb/susfs_guard_autoload.conf with shell
# assignments, e.g.  PARAMS_EXTRA="uname_spoof_enabled=1"  or  SU_CTX="u:r:su:s0"
#
MODDIR=${0%/*}
LKMDIR="$MODDIR/lkm"
LOG=/data/adb/susfs_guard_autoload.log
CONF=/data/adb/susfs_guard_autoload.conf

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG" 2>/dev/null; }

# Keep the log from growing without bound across boots.
[ -f "$LOG" ] && [ "$(wc -c < "$LOG" 2>/dev/null || echo 0)" -gt 65536 ] && : > "$LOG"

# Already loaded? Never reload the guard without a full reboot — a second load
# on a live module is the failure mode SusFS warns about.
if grep -q '^susfs_guard_lkm ' /proc/modules 2>/dev/null; then
    log "susfs_guard_lkm already loaded; nothing to do"
    exit 0
fi

# Derive the KMI from the running kernel, e.g. 6.12.69-android16-6 -> android16-6.12
REL=$(uname -r)
KVER=${REL%%-*}          # 6.12.69
KVER=${KVER%.*}          # 6.12
ANDROID=$(echo "$REL" | grep -oE 'android[0-9]+' | head -n1)
if [ -z "$ANDROID" ] || [ -z "$KVER" ]; then
    log "could not parse a KMI from kernel release '$REL'; aborting"
    exit 1
fi
KMI="${ANDROID}-${KVER}"
KO="$LKMDIR/${KMI}_susfs_guard_lkm.ko"
if [ ! -f "$KO" ]; then
    log "no guard LKM bundled for KMI '$KMI' (looked for ${KMI}_susfs_guard_lkm.ko); aborting"
    exit 1
fi

# The root/su SELinux context the guard should treat as privileged. Default to
# this script's own context (the manager's exec domain), overridable via conf.
SU_CTX=$(id -Z 2>/dev/null)
[ -n "$SU_CTX" ] || SU_CTX="u:r:su:s0"
PARAMS_EXTRA=""
# shellcheck disable=SC1090
[ -f "$CONF" ] && . "$CONF"

# uname spoofing OFF by default (keep the genuine kernel string unless asked);
# hide the root + guard + nomount module names from lsmod/proc.
PARAMS="uname_spoof_enabled=0 hide_modules=kernelsu,susfs_guard_lkm,nomount su_ctx=$SU_CTX or_su_ctx=$SU_CTX avc_su_ctx=$SU_CTX $PARAMS_EXTRA"

log "loading $KMI guard (ctx=$SU_CTX)"
# The module's root shell has busybox/toybox insmod on PATH; fall back to ksud.
if insmod "$KO" $PARAMS 2>>"$LOG"; then
    log "loaded ${KMI}_susfs_guard_lkm.ko"
elif command -v ksud >/dev/null 2>&1 && ksud insmod "$KO" "$PARAMS" 2>>"$LOG"; then
    log "loaded ${KMI}_susfs_guard_lkm.ko via ksud"
else
    log "insmod failed for $KO (see lines above)"
    exit 1
fi
exit 0
