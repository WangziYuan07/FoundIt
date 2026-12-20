"""Keep FoundIt running.

Called by `foundit-start.vbs` from the Startup folder, so it is invisible:
one `pythonw.exe` process that

  1. gives up if port 8000 is already being served (no double servers),
  2. pushes the DuckDNS record to whatever LAN address this machine has today,
  3. runs app.py --lan, and restarts it if it ever dies,
  4. stops for good when `stop.flag` exists (see stop-foundit.cmd),
  5. keeps watching the LAN address while the server runs, so a Wi-Fi or subnet
     change still updates DuckDNS without a restart.

Everything it prints goes to logs/supervise.log, and whatever the server itself
prints goes to logs/foundit.log. Two files on purpose: they cannot share one,
because the child process inherits its stdout handle and would overwrite
anything appended after it started. logs/supervise.log is the first place to
look when the site "just stopped working".
"""
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
PY = BASE / ".venv" / "Scripts" / "python.exe"
LOG = BASE / "logs" / "foundit.log"          # 服务自己打的东西（app.py / sync_dns.py）
SUP_LOG = BASE / "logs" / "supervise.log"    # 看门狗自己的记录，单独一份
STOP = BASE / "stop.flag"
PORT = 8000
DNS_INTERVAL = 60                      # 秒，地址变了以后多久发现

CREATE_NO_WINDOW = 0x08000000          # keep pythonw's child invisible too


def log(msg):
    """看门狗日志写自己的文件。

    不能跟 app.py 写同一份：app.py 的 stdout 继承的是启动时打开的句柄，
    它按自己记的位置往后写，会把后面 log() 追加的行覆盖掉。
    2026-11-27 踩到的——"dns watchdog started" 写了 0 次、"watching" 却有 2 次。
    """
    SUP_LOG.parent.mkdir(exist_ok=True)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(SUP_LOG, "a", encoding="utf-8") as fh:
        fh.write(f"{stamp} [supervise] {msg}\n")
    rotate(SUP_LOG)


def rotate(path, limit=5 * 1024 * 1024):
    try:
        if path.stat().st_size > limit:
            backup = path.with_suffix(".log.1")
            backup.unlink(missing_ok=True)
            path.rename(backup)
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


def push_dns():
    """同步一次 DuckDNS。输出自己吃掉，不跟主日志抢同一个句柄。"""
    try:
        subprocess.run(
            [str(PY), str(BASE / "sync_dns.py"), "--force"],
            cwd=str(BASE), capture_output=True, timeout=30,
            creationflags=CREATE_NO_WINDOW,
        )
    except Exception as exc:                       # noqa: BLE001
        log(f"dns watchdog: push failed ({exc})")


def dns_watchdog(interval=DNS_INTERVAL):
    """盯着本机地址。换 Wi-Fi、换网段都会变，服务不重启也要把域名跟过去。

    2026-11-27 加：那天电脑从 10.16 网段换到 10.17，服务照常跑着，
    域名就一直指着旧地址，外面打不开。之前只在服务启动时同步一次。
    """
    log("dns watchdog started")
    try:
        last = _lan_ip()
        log(f"dns watchdog watching {last}")
    except Exception as exc:                       # noqa: BLE001
        log(f"dns watchdog: cannot read own address ({exc})")
        last = "?"
    while True:
        time.sleep(interval)
        try:
            ip = _lan_ip()
        except Exception:                          # noqa: BLE001
            continue
        if ip == last or ip == "?":
            continue
        if ip.startswith("127.") or ip.startswith("169.254."):
            continue                               # 还没连上网，等下一轮
        log(f"dns watchdog: address {last} -> {ip}, pushing DNS")
        push_dns()
        last = ip


def main():
    if port_busy():
        log(f"port {PORT} already busy - another server is running, leaving it alone")
        return 0
    if not PY.exists():
        log(f"no interpreter at {PY}")
        return 1

    log(f"start, machine address {_lan_ip()}")
    threading.Thread(target=dns_watchdog, name="dns-watchdog", daemon=True).start()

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
