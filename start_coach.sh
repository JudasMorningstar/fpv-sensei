#!/bin/bash
# Start the fpv-sensei coach if Liftoff is open and the coach isn't already running.
#
# coach_service.py installs a macOS login item that runs this every few seconds. Each run is a
# quick check and exits; the coach itself (fpv_logger.py --with-liftoff) ends the session, opens
# your report and stops when you quit Liftoff. Its output goes to sessions/coach.log.

DIR="$(cd "$(dirname "$0")" && pwd)"

pgrep -x Liftoff >/dev/null || exit 0          # Liftoff isn't open
pgrep -f "fpv_logger.py" >/dev/null && exit 0  # coach (or a logger you started by hand) is running

cd "$DIR" || exit 1
mkdir -p sessions
echo "=== $(date '+%Y-%m-%d %H:%M:%S') Liftoff is open - starting the coach" >> sessions/coach.log
nohup /usr/bin/python3 -u fpv_logger.py --coach --with-liftoff >> sessions/coach.log 2>&1 &
