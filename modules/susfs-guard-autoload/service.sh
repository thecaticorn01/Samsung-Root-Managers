#!/system/bin/sh
#
# Late trigger (after boot has progressed), a fallback for setups where the
# main manager module becomes ready after post-fs-data — common with LKM
# late-load. load-susfs.sh is idempotent: if post-fs-data already loaded the
# guard, this is a no-op.
#
MODDIR=${0%/*}
sh "$MODDIR/load-susfs.sh"
