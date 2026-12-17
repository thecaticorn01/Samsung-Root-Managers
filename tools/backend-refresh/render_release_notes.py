#!/usr/bin/env python3
"""
render_release_notes.py — render a rolling release's notes from its state file.

The release notes are a pure function of state/<backend>.json, so the two update
paths stay trivial and consistent:
  * rebuild   -> workflow rewrites every field in state, then re-renders
  * heartbeat -> workflow bumps only last_run_utc in state, then re-renders
                 (assets/version/commit all stay exactly as the last build left them)

Usage:  render_release_notes.py state/<backend>.json  > notes.md
"""
import json
import sys
from pathlib import Path


def md(s: Path) -> str:
    st = json.loads(s.read_text())
    repo = st.get("upstream_repo", "")
    sha = st.get("last_built_sha", "")
    short = st.get("last_built_short") or (sha[:9] if sha else "")
    commit_url = f"https://github.com/{repo}/commit/{sha}" if (repo and sha) else ""
    commit_link = f"[`{short}`]({commit_url})" if commit_url else "(not built yet)"
    driver = st.get("driver_version", "?")
    uapi = st.get("uapi_version", "?")
    vname = st.get("version_name", "?")
    vcode = st.get("manager_version_code", driver)
    assets = st.get("assets", [])

    lines = []
    lines.append(f"# {st.get('display_name','')}")
    lines.append("")
    lines.append(
        "Rolling, continuously-rebuilt build of this manager with the Galaxy "
        "S26 Ultra (SM-S948U1) Samsung KDP/RKP/DEFEX late-load compatibility "
        "patches applied. This release is updated in place — the download links "
        "below always point at the newest build."
    )
    lines.append("")
    lines.append("| Field | Value |")
    lines.append("| --- | --- |")
    lines.append(f"| **Manager version** | `{vname}` (code `{vcode}`) |")
    lines.append(f"| **Kernel driver / UAPI** | `{driver}` / `{uapi}` |")
    lines.append(f"| **Upstream** | `{repo}` @ {commit_link} |")
    lines.append(f"| **Signing cert** | size `{st.get('cert_size_hex','?')}`, sha256 `{st.get('cert_hash','?')}` |")
    lines.append(f"| **Release last rebuilt** | {st.get('release_updated_utc','?')} |")
    lines.append(f"| **Last successful workflow run** | {st.get('last_run_utc','?')} |")
    lines.append("")
    lines.append("### Backend summary")
    lines.append("")
    lines.append("| Backend | Driver / UAPI | Upstream commit | Manager |")
    lines.append("| --- | --- | --- | --- |")
    lines.append(f"| {st.get('display_name','')} | {driver} / {uapi} | {commit_link} | `{vname}` |")
    lines.append("")
    if assets:
        lines.append("### Assets in this release")
        lines.append("")
        for a in assets:
            lines.append(f"- `{a}`")
        lines.append("")
    lines.append("### Which manager APK to install")
    lines.append("")
    lines.append(
        "Two manager APKs are attached for each build:"
    )
    lines.append("")
    lines.append(
        "- **Normally-signed** (e.g. `*_universal.apk`, no `_weishu` suffix) — "
        "the standard build, signed with this manager's own certificate. Install "
        "this if your kernel-side KernelSU/driver is this manager's own module."
    )
    lines.append(
        "- **`me.weishu.kernelsu` variant** (`*_weishu.apk`) — the same app rebuilt "
        "with application ID `me.weishu.kernelsu` and signed with the public AOSP "
        "test key (cert sha256 `a40da80a…`). Install **this one instead** if you "
        "gain root through a loader that stages OneSU's kernel module (e.g. "
        "**1Root**): that module only grants (\"crowns\") a manager whose package "
        "is `me.weishu.kernelsu` **and** whose signature is the AOSP test key, so "
        "the normally-signed build shows up as *Not installed* under it."
    )
    lines.append("")
    lines.append(
        "> Only one app with the package `me.weishu.kernelsu` can exist on a device "
        "at a time. The `_weishu` builds of the different managers — and OneSU's own "
        "manager — are therefore mutually exclusive; pick one manager per device. "
        "The AOSP test key is public, so a `_weishu` APK is **not** uniquely yours; "
        "anyone can produce an identically-signed build."
    )
    lines.append("")
    lines.append("### Install (Galaxy S26 Ultra)")
    lines.append("")
    lines.append(
        "1. Download the `arm64-v8a` manager APK below — the `_weishu` one for the "
        "OneSU/1Root path, otherwise the normally-signed one (see above) — and "
        "install it (uninstall any prior copy of this manager first — the signing "
        "key differs from upstream, so Android will reject an in-place update)."
    )
    lines.append(
        "2. Load the matching `android16-6.12_kernelsu.ko` late (e.g. DirtyFrag), "
        "then **fully reboot and re-load** before relying on it — a manager "
        "update alone does not replace the loaded kernel module."
    )
    lines.append(
        "3. *(Optional)* For SusFS, install `susfs-guard-autoload.zip` (attached "
        "to this release) from the manager's **Install from storage**, enable it, "
        "and fully reboot. The same fork-agnostic module works under all three "
        "managers."
    )
    lines.append("")
    lines.append("### Notes")
    lines.append("")
    lines.append(
        "- Each manager in this repository is signed with its **own** distinct "
        "certificate on purpose, so several can be registered as dynamic managers "
        "at once without a signature collision."
    )
    lines.append(
        "- `susfs-guard-autoload.zip` loads the fork-agnostic SusFS guard LKM for "
        "your KMI; its enable/disable toggle controls auto-loading each root "
        "session. On a locked Samsung bootloader, mount/stat hiding and "
        "symbol/cmdline spoofing work, while SUS-path visibility and priority-UID "
        "filtering stay blocked by RKP."
    )
    lines.append(
        "- These are automated builds. They are **not** hardware-validated by CI; "
        "the on-device result is your responsibility."
    )
    lines.append("")
    lines.append("_Generated automatically by the Samsung backend-refresh workflow._")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: render_release_notes.py state/<backend>.json")
    sys.stdout.write(md(Path(sys.argv[1])))
