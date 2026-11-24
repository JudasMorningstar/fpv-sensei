#!/usr/bin/env python3
"""Start the coach automatically whenever Liftoff opens.

Installs a macOS login item (a launchd agent) that runs start_coach.sh every few seconds. That
script only checks whether Liftoff is open; if it is and the coach isn't running, it starts the
coach. The coach stops by itself when you quit Liftoff, after the session summary and report.

Usage:
  python3 coach_service.py install     turn it on (also after moving the fpv-sensei folder)
  python3 coach_service.py uninstall   turn it off
  python3 coach_service.py status      is it on, and is the coach running right now?
"""
import os
import plistlib
import subprocess
import sys
from pathlib import Path

LABEL = "dev.fpv-sensei.coach"
PLIST = Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"
SCRIPT = Path(__file__).resolve().parent / "start_coach.sh"
CHECK_EVERY_S = 5        # how often to look for Liftoff (each check takes a few milliseconds)
DOMAIN = f"gui/{os.getuid()}"


def _launchctl(*args):
    return subprocess.run(["launchctl", *args], capture_output=True, text=True)


def install():
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_bytes(plistlib.dumps({
        "Label": LABEL,
        "ProgramArguments": ["/bin/bash", str(SCRIPT)],
        "StartInterval": CHECK_EVERY_S,
        "RunAtLoad": True,
        "AbandonProcessGroup": True,     # keep the coach running after the check script exits
        "StandardOutPath": "/dev/null",
        "StandardErrorPath": "/dev/null",
    }))
    _launchctl("bootout", DOMAIN, str(PLIST))          # reload if it was already installed
    r = _launchctl("bootstrap", DOMAIN, str(PLIST))
    if r.returncode:
        sys.exit(f"launchctl failed: {r.stderr.strip()}")
    print(f"On. The coach will start whenever Liftoff opens (checks every {CHECK_EVERY_S} s).")
    print(f"Its output goes to {SCRIPT.parent / 'sessions/coach.log'}")


def uninstall():
    _launchctl("bootout", DOMAIN, str(PLIST))
    PLIST.unlink(missing_ok=True)
    print("Off. Start the coach by hand with: python3 fpv_logger.py --coach")


def status():
    on = _launchctl("print", f"{DOMAIN}/{LABEL}").returncode == 0
    running = subprocess.run(["pgrep", "-f", "fpv_logger.py"], capture_output=True).returncode == 0
    print(f"Auto-start with Liftoff: {'on' if on else 'off'}")
    print(f"Coach running now: {'yes' if running else 'no'}")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"install": install, "uninstall": uninstall, "status": status}.get(cmd, lambda: sys.exit(__doc__))()


if __name__ == "__main__":
    main()
