"""Keep FoundIt running.

Called by `foundit-start.vbs` from the Startup folder, so it is invisible:
one `pythonw.exe` process that

  1. gives up if port 8000 is already being served (no double servers),
  2. pushes the DuckDNS record to whatever LAN address this machine has today,
  3. runs app.py --lan, and restarts it if it ever dies,
  4. stops for good when `stop.flag` exists (see stop-foundit.cmd).

Everything it prints goes to logs/foundit.log, which is the first place to look
when the site "just stopped working".
"""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
PY = BASE / ".venv" / "Scripts" / "python.exe"
LOG = BASE / "logs" / "foundit.log"
STOP = BASE / "stop.flag"
PORT = 8000

CREATE_NO_WINDOW = 0x08000000          # keep pythonw's child invisible too


def log(msg):
    LOG.parent.mkdir(exist_ok=True)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(f"{stamp} [supervise] {msg}\n")
    rotate()


def rotate(limit=5 * 1024 * 1024):
    try:
        if LOG.stat().st_size > limit:
            backup = LOG.with_suffix(".log.1")
            backup.unlink(missing_ok=True)
            LOG.rename(backup)
    except OSError:
        pass


def port_busy(port=PORT):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.4)
        return s.connect_ex(("127.0.0.1", port)) == 0


def run(script, *args):
    """Run one of our own python files and wait for it. Returns the exit code."""
    with open(LOG, "ab") as fh:
        proc = subprocess.Popen(
            [str(PY), str(BASE / script), *args],
            cwd=str(BASE), stdout=fh, stderr=subprocess.STDOUT,
            creationflags=CREATE_NO_WINDOW,
        )
        return proc.wait()


def main():
    if port_busy():
        log(f"port {PORT} already busy - another server is running, leaving it alone")
        return 0
    if not PY.exists():
        log(f"no interpreter at {PY}")
        return 1

    log(f"start, machine address {_lan_ip()}")
    backoff = 5
    while True:
        if STOP.exists():
            STOP.unlink(missing_ok=True)
            log("stop.flag seen - not restarting")
            return 0

        run("sync_dns.py", "--force")

        started = time.time()
        code = run("app.py", "--lan")
        lived = time.time() - started

        if STOP.exists():
            STOP.unlink(missing_ok=True)
            log("stopped by stop.flag")
            return 0

        # a real crash loops fast; a clean exit after a long life starts fresh
        backoff = 5 if lived > 60 else min(backoff * 2, 60)
        log(f"server exited (code {code}) after {int(lived)}s - restart in {backoff}s")
        time.sleep(backoff)


def _lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.settimeout(0.3)
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "?"
    finally:
        s.close()


if __name__ == "__main__":
    sys.exit(main())
