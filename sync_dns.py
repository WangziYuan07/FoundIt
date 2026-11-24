"""Point the DuckDNS record at whatever LAN address this machine has today.

Runs before the server starts. Silent when the address has not changed, so it
is safe to call on every launch.

The token is read from, in order:
  1. the DUCKDNS_TOKEN environment variable
  2. a file called duckdns.token next to this script (one line, no quotes)

Usage:
    python sync_dns.py           # update if the address changed
    python sync_dns.py --force   # push it even if it looks unchanged
"""
import os
import socket
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
STATE = BASE / ".dns_last_ip"
TOKEN_FILE = BASE / "duckdns.token"

DOMAIN = "westlake-foundit"          # the subdomain, without .duckdns.org


def lan_ip() -> str:
    """The address other devices on this network can reach us at.

    A UDP connect sends no packets; it only asks the OS which local address
    would be used to leave the machine.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.settimeout(0.3)
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"
    finally:
        s.close()


def read_token() -> str:
    tok = os.environ.get("DUCKDNS_TOKEN", "").strip()
    if tok:
        return tok
    if TOKEN_FILE.exists():
        return TOKEN_FILE.read_text(encoding="utf-8").strip()
    return ""


def main() -> int:
    force = "--force" in sys.argv

    ip = lan_ip()
    if ip.startswith("127.") or ip.startswith("169.254."):
        print("  dns: no LAN address right now, skipped")
        return 0

    if not force and STATE.exists() and STATE.read_text(encoding="utf-8").strip() == ip:
        print(f"  dns: unchanged ({ip})")
        return 0

    token = read_token()
    if not token:
        print("  dns: no token - put one line in duckdns.token")
        return 0

    url = (f"https://www.duckdns.org/update"
           f"?domains={DOMAIN}&token={token}&ip={ip}")

    try:
        with urlopen(url, timeout=10) as resp:
            answer = resp.read().decode("ascii", "ignore").strip()
    except URLError as exc:
        print(f"  dns: update failed ({exc.reason}) - starting anyway")
        return 0
    except Exception as exc:                       # noqa: BLE001
        print(f"  dns: update failed ({exc}) - starting anyway")
        return 0

    if answer.startswith("OK"):
        STATE.write_text(ip, encoding="utf-8")
        print(f"  dns: {DOMAIN}.duckdns.org -> {ip}")
    else:
        print(f"  dns: refused ({answer or 'empty reply'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
