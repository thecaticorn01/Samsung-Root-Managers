#!/usr/bin/env python3
"""Verify a manager APK is a valid `me.weishu.kernelsu` AOSP-testkey variant.

Checks two things that OneSU's loaded kernel module requires before it will
crown a manager:
  1. installed package name == me.weishu.kernelsu
  2. the APK v2-scheme signing cert (DER) matches the AOSP testkey

Usage:
  verify_weishu_variant.py <apk> [--package me.weishu.kernelsu] \
      [--cert-sha256 a40da80a...]

Exits non-zero (and prints a reason) on any mismatch. The v2 cert is parsed
from the APK Signing Block directly, so no apksigner is needed for that check.
Package name is read via aapt2/aapt discovered from ANDROID_SDK_ROOT/ANDROID_HOME
when available; if neither is found the package check is skipped with a warning.
"""
import argparse
import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

AOSP_TESTKEY_SHA256 = "a40da80a59d170caa950cf15c18c454d47a39b26989d8b640ecd745ba71bf5dc"
DEFAULT_PACKAGE = "me.weishu.kernelsu"
V2_ID = 0x7109871A
V3_ID = 0xF05368C0


def find_sig_block(data: bytes) -> bytes:
    eocd = data.rfind(b"PK\x05\x06")
    if eocd < 0:
        raise SystemExit("verify: no EOCD record (not a zip/apk)")
    cd_off = struct.unpack_from("<I", data, eocd + 16)[0]
    if data[cd_off - 16:cd_off] != b"APK Sig Block 42":
        raise SystemExit("verify: no APK Signing Block (unsigned or v1-only?)")
    blk_size_end = struct.unpack_from("<Q", data, cd_off - 24)[0]
    blk_start = cd_off - 8 - blk_size_end
    return data[blk_start + 8:cd_off - 24]


def iter_pairs(pairs: bytes):
    o = 0
    while o + 12 <= len(pairs):
        ln = struct.unpack_from("<Q", pairs, o)[0]
        idv = struct.unpack_from("<I", pairs, o + 8)[0]
        yield idv, pairs[o + 12:o + 8 + ln]
        o += 8 + ln


def lp_u32(buf: bytes, o: int):
    n = struct.unpack_from("<I", buf, o)[0]
    return buf[o + 4:o + 4 + n], o + 4 + n


def parse_scheme(val: bytes):
    out = []
    signers, _ = lp_u32(val, 0)
    o = 0
    while o + 4 <= len(signers):
        signer, o = lp_u32(signers, o)
        signed_data, _ = lp_u32(signer, 0)
        so = 0
        _digests, so = lp_u32(signed_data, so)
        certs, so = lp_u32(signed_data, so)
        co = 0
        while co + 4 <= len(certs):
            cert, co = lp_u32(certs, co)
            out.append(cert)
    return out


def v2_certs(apk: Path):
    data = apk.read_bytes()
    pairs = find_sig_block(data)
    v2, v3 = [], []
    for idv, val in iter_pairs(pairs):
        if idv == V2_ID:
            v2 += parse_scheme(val)
        elif idv == V3_ID:
            v3 += parse_scheme(val)
    return v2, v3


def find_aapt():
    for name in ("aapt2", "aapt"):
        found = shutil.which(name)
        if found:
            return Path(found)
    sdk = os.environ.get("ANDROID_SDK_ROOT") or os.environ.get("ANDROID_HOME")
    if not sdk:
        return None
    bt = Path(sdk) / "build-tools"
    if not bt.exists():
        return None
    def key(d):
        return tuple(int(n) for n in re.findall(r"\d+", d.name)) or (0,)
    for vdir in sorted((d for d in bt.iterdir() if d.is_dir()), key=key, reverse=True):
        for name in ("aapt2", "aapt"):
            c = vdir / name
            if c.exists():
                return c
    return None


def read_package(apk: Path):
    tool = find_aapt()
    if tool is None:
        print("verify: [WARN] aapt/aapt2 not found; skipping package-name check", file=sys.stderr)
        return None
    if tool.name == "aapt2":
        out = subprocess.run([str(tool), "dump", "packagename", str(apk)],
                             capture_output=True, text=True)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip().splitlines()[0].strip()
    out = subprocess.run([str(tool), "dump", "badging", str(apk)],
                         capture_output=True, text=True)
    if out.returncode == 0:
        m = re.search(r"package: name='([^']+)'", out.stdout)
        if m:
            return m.group(1)
    print(f"verify: [WARN] could not read package name via {tool.name}", file=sys.stderr)
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("apk")
    ap.add_argument("--package", default=DEFAULT_PACKAGE)
    ap.add_argument("--cert-sha256", default=AOSP_TESTKEY_SHA256)
    args = ap.parse_args()

    apk = Path(args.apk)
    if not apk.exists():
        print(f"verify: APK not found: {apk}", file=sys.stderr)
        return 1

    ok = True

    v2, v3 = v2_certs(apk)
    if not v2:
        print("verify: FAIL no v2-scheme signing cert found", file=sys.stderr)
        ok = False
    else:
        hashes = [hashlib.sha256(c).hexdigest() for c in v2]
        if args.cert_sha256 not in hashes:
            print(f"verify: FAIL v2 cert mismatch: got {hashes}, want {args.cert_sha256}",
                  file=sys.stderr)
            ok = False
        else:
            print(f"verify: OK v2 cert sha256={args.cert_sha256}")
    if v3:
        print(f"verify: [WARN] APK carries a v3 signature ({len(v3)} cert(s)); "
              "OneSU reads v2 and KSU-family kernels reject v3-only — v2 match above is what matters",
              file=sys.stderr)

    pkg = read_package(apk)
    if pkg is not None:
        if pkg != args.package:
            print(f"verify: FAIL package '{pkg}' != '{args.package}'", file=sys.stderr)
            ok = False
        else:
            print(f"verify: OK package {pkg}")

    print("verify: PASS" if ok else "verify: FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
