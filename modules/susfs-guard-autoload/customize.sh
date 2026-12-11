#!/system/bin/sh
#
# Runs once at install time under the manager's module installer.
#
SKIPUNZIP=0

ui_print "- SusFS Guard Autoload (Samsung)"
ui_print "- Fork-agnostic: KernelSU Next / BakaSU / FinaSU"

# Report the KMI this device will use, and whether a guard is bundled for it.
REL=$(uname -r)
KVER=${REL%%-*}; KVER=${KVER%.*}
ANDROID=$(echo "$REL" | grep -oE 'android[0-9]+' | head -n1)
KMI="${ANDROID}-${KVER}"
ui_print "- Running kernel: $REL"
if [ -f "$MODPATH/lkm/${KMI}_susfs_guard_lkm.ko" ]; then
    ui_print "- Matched guard LKM: ${KMI}_susfs_guard_lkm.ko"
else
    ui_print "! No guard LKM bundled for KMI '$KMI'"
    ui_print "! SusFS will NOT load on this kernel."
fi

ui_print "- Enable this module to auto-load SusFS each root session;"
ui_print "  disable it to skip. Fully reboot after toggling."

set_perm_recursive "$MODPATH" 0 0 0755 0644
set_perm "$MODPATH/load-susfs.sh"   0 0 0755
set_perm "$MODPATH/post-fs-data.sh" 0 0 0755
set_perm "$MODPATH/service.sh"      0 0 0755
