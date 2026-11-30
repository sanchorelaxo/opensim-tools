#!/usr/bin/env python3
"""Thin client for the OpenSimulator REST console (headless).

The server is started with ``OpenSim.exe -console=rest`` (see
``opensim-mcp/scripts/start-opensim.sh``) which exposes three endpoints on the
console port (default 9000):

    /StartSession/     POST  USER=..&PASS=..          -> <SessionID>
    /SessionCommand/   POST  ID=..&COMMAND=..          -> runs one console line
    /ReadResponses/ID/ GET                              -> <Line Number="n">text</Line>

Credentials come from the environment (``OPENSIM_CONSOLE_USER`` /
``OPENSIM_CONSOLE_PASS``). They are NOT stored in source; the command fails with a clear message if they are unset.  The console also accepts HTTP
Basic auth; the header is sent with correct base64 (not hex) encoding.

Can also be run directly:
    opensim_console.py show object name "Portal Cube"
"""

import argparse
import base64
import os
import re
import sys
import time
import urllib.parse
import urllib.request


DEFAULT_URL = "http://127.0.0.1:9000"


def _env(name):
    return os.environ.get(name, "")


def creds(url=None):
    """(base_url, user, pass) resolved from env; no fallback credentials."""
    base = url or os.environ.get("OPENSIM_CONSOLE_URL", DEFAULT_URL)
    user = _env("OPENSIM_CONSOLE_USER")
    passw = _env("OPENSIM_CONSOLE_PASS")
    return base.rstrip("/"), user, passw


def _req(base, user, passw, path, data=None, timeout=60):
    url = base + path
    auth = "Basic " + base64.b64encode(f"{user}:{passw}".encode()).decode()
    req = urllib.request.Request(url, data=data)
    req.add_header("Authorization", auth)
    if data is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def start_session(base, user, passw):
    body = f"USER={urllib.parse.quote(user)}&PASS={urllib.parse.quote(passw)}"
    xml = _req(base, user, passw, "/StartSession/", body.encode())
    m = re.search(r"<SessionID>([^<]+)</SessionID>", xml)
    return m.group(1) if m else None


def session_command(base, user, passw, sid, command):
    body = urllib.parse.urlencode(
        {"ID": sid, "COMMAND": command}).encode()
    return _req(base, user, passw, "/SessionCommand/", body)


def read_responses(base, user, passw, sid):
    xml = _req(base, user, passw, "/ReadResponses/" + sid + "/")
    lines = []
    for m in re.finditer(r'<Line Number="(\d+)"[^>]*>(.*?)</Line>', xml, re.S):
        lines.append((int(m.group(1)), m.group(2)))
    return lines


def run(command, base=None, user=None, passw=None, settle=1.5):
    """Run one console command and return [(lineno, text)] for NEW lines only.

    ``base``/``user``/``passw`` override the env values; each defaults to
    ``OPENSIM_CONSOLE_*`` (which must be set; there is no fallback credential).
    """
    b = (base or os.environ.get("OPENSIM_CONSOLE_URL", DEFAULT_URL)).rstrip("/")
    u = user or _env("OPENSIM_CONSOLE_USER")
    p = passw or _env("OPENSIM_CONSOLE_PASS")
    if not u or not p:
        return [(-1, "OPENSIM_CONSOLE_USER / OPENSIM_CONSOLE_PASS not set")]
    sid = start_session(b, u, p)
    if not sid:
        return [(-1, "NO SESSION (REST console reachable? -console=rest?)")]
    # prime: record the current highest line so we only see our command's output
    last = max((n for n, _ in read_responses(b, u, p, sid)), default=0)
    session_command(b, u, p, sid, command)
    time.sleep(settle)
    return [(n, t) for n, t in read_responses(b, u, p, sid) if n > last]


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Run one command on the OpenSim REST console")
    ap.add_argument("command", nargs="+", help="console command to run")
    ap.add_argument("--url", default=None,
                    help="console base URL (default $OPENSIM_CONSOLE_URL or "
                         + DEFAULT_URL + ")")
    args = ap.parse_args(argv)

    b, u, p = creds(args.url)
    for n, text in run(" ".join(args.command), base=b, user=u, passw=p):
        print(f"[{n}] {text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
