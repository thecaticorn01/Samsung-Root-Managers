#!/usr/bin/env bash
#
# package_susfs_module.sh — assemble the fork-agnostic SusFS Guard Autoload
# KernelSU module zip from the template + the per-KMI guard LKMs.
#
# Usage:
#   package_susfs_module.sh <lkm_dir> <version> <versioncode> <out_zip>
#
#   <lkm_dir>     directory holding <kmi>_susfs_guard_lkm.ko files
#   <version>     human version string for module.prop (e.g. "v24333d04")
#   <versioncode> integer versionCode for module.prop (e.g. 20261211)
#   <out_zip>     output zip path (e.g. release-assets/susfs-guard-autoload.zip)
#
set -euo pipefail

LKM_DIR=${1:?lkm dir}
VERSION=${2:?version}
VERSIONCODE=${3:?versioncode}
OUT_ZIP=${4:?out zip}

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
TEMPLATE="$ROOT/modules/susfs-guard-autoload"
[ -d "$TEMPLATE" ] || { echo "::error::module template missing: $TEMPLATE" >&2; exit 1; }

STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT

# Copy template, excluding the build-time-only module.prop.in.
cp "$TEMPLATE"/load-susfs.sh "$TEMPLATE"/post-fs-data.sh "$TEMPLATE"/service.sh \
   "$TEMPLATE"/customize.sh "$TEMPLATE"/README.md "$STAGE/"

# Render module.prop from the template.
sed -e "s/__VERSION__/${VERSION}/" -e "s/__VERSIONCODE__/${VERSIONCODE}/" \
    "$TEMPLATE/module.prop.in" > "$STAGE/module.prop"

# Stage the guard LKMs.
mkdir -p "$STAGE/lkm"
shopt -s nullglob
kos=("$LKM_DIR"/*_susfs_guard_lkm.ko)
[ ${#kos[@]} -gt 0 ] || { echo "::error::no *_susfs_guard_lkm.ko found in $LKM_DIR" >&2; exit 1; }
cp "${kos[@]}" "$STAGE/lkm/"
echo "staged ${#kos[@]} guard LKM(s):"
ls -1 "$STAGE/lkm/"

# Normalize perms, then zip.
chmod 0755 "$STAGE"/*.sh
mkdir -p "$(dirname "$OUT_ZIP")"
rm -f "$OUT_ZIP"
# Resolve an absolute output path so the `cd "$STAGE"` below can't misplace it.
OUT_ABS=$(cd "$(dirname "$OUT_ZIP")" && pwd)/$(basename "$OUT_ZIP")
( cd "$STAGE" && zip -rq -X "$OUT_ABS" . )
echo "built $OUT_ZIP"
unzip -l "$OUT_ABS" | tail -n +2
