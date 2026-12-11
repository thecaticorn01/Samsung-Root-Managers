# SusFS Guard Autoload (Samsung)

A small KernelSU module that loads the **fork-agnostic SusFS guard LKM** matching
your device's KMI, so SusFS works under **any** of the Samsung manager builds —
KernelSU Next, BakaSU, or FinaSU — not just KernelSU Next.

The guard LKM is self-contained: it reconstructs kernel symbols at runtime and
resolves whichever KernelSU fork is loaded, so one module serves all three
managers.

## Install

Install this zip from your manager (**Modules → Install from storage**), enable
it, and **fully reboot**. From then on, every time root becomes active the module
loads the right SusFS guard for your running kernel.

The module's **enable/disable toggle is the on/off switch**: enabled → SusFS
auto-loads each session; disabled → it is skipped. Reboot fully after toggling.

## Manual load

For an LKM late-load session where the module's scripts don't run, load it by
hand after root is active:

```
su -c 'sh /data/adb/modules/susfs_guard_autoload/load-susfs.sh'
```

It is idempotent — it will not load a second copy without a reboot.

## What works on a locked Samsung bootloader

SusFS loads and the RKP-safe features work: **mount/stat hiding** and
**symbol / cmdline spoofing**. The features that require writing RKP-protected
kernel tables — **SUS path visibility** and **priority-UID filtering** — remain
blocked by Samsung's RKP, the same ceiling that applies to KernelSU Next here.
This brings BakaSU and FinaSU to parity with KernelSU Next's SusFS-on-Samsung
behaviour; it does not defeat RKP.

## Tuning (optional)

Create `/data/adb/susfs_guard_autoload.conf` to override load parameters, e.g.:

```sh
SU_CTX="u:r:su:s0"
PARAMS_EXTRA="uname_spoof_enabled=1"
```

Load activity is logged to `/data/adb/susfs_guard_autoload.log`.
