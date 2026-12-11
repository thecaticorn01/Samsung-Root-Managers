#!/system/bin/sh
#
# Runs early (before apps start) when the module is ENABLED. Disabling the
# module in your manager is the "off" switch — the manager then skips this
# script entirely. Loading is idempotent, so running at both post-fs-data and
# service is harmless.
#
MODDIR=${0%/*}
sh "$MODDIR/load-susfs.sh"
