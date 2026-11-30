#!/usr/bin/env bash
# Idempotently apply the OpenSim server config changes required for the
# headless mesh-import pipeline:
#
#   1. Standalone.ini  [Modules]  ->  WorldViewModule = "WorldViewModule"
#      (server-side world snapshot for headless screenshots)
#   2. OpenSim.ini     REST console credentials
#      (ConsoleUser / ConsolePass on the console_port the scripts talk to)
#
# The server must also be launched with `-console=rest`; that is already done
# by opensim-mcp/scripts/start-opensim.sh.
#
# Credentials are never hardcoded here.  They are read from OPENSIM_CONSOLE_USER
# / OPENSIM_CONSOLE_PASS; if unset and not already present in OpenSim.ini, the
# script leaves them untouched and prints a note instead of writing a secret.
#
# Usage:  setup_opensim.sh [path/to/opensimulator/bin]   (default below)
set -euo pipefail

OS_BIN="${1:-/home/rjodouin/opensimulator/bin}"
STANDALONE="$OS_BIN/config-include/Standalone.ini"
OPEN_SIM="$OS_BIN/OpenSim.ini"

[ -f "$STANDALONE" ] || { echo "missing $STANDALONE"; exit 1; }
[ -f "$OPEN_SIM" ]  || { echo "missing $OPEN_SIM";  exit 1; }

# ---------------------------------------------------------------------------
# 1. WorldView module (headless rendering)
# ---------------------------------------------------------------------------
if grep -q '^\s*WorldViewModule\s*=' "$STANDALONE"; then
    echo "[ok] WorldViewModule already set in Standalone.ini"
else
    cp "$STANDALONE" "$STANDALONE.bak"
    # insert right after the first [Modules] section header line
    awk '
        /^\[Modules\]/ && !done {
            print
            print "    WorldViewModule = \"WorldViewModule\""
            done = 1
            next
        }
        { print }
    ' "$STANDALONE.bak" > "$STANDALONE"
    echo "[set] WorldViewModule = \"WorldViewModule\" added to [Modules]"
fi

# ---------------------------------------------------------------------------
# 2. REST console credentials
# ---------------------------------------------------------------------------
user="${OPENSIM_CONSOLE_USER:-}"
pass="${OPENSIM_CONSOLE_PASS:-}"

if [ -z "$user" ] || [ -z "$pass" ]; then
    cat <<EOF
[note] OPENSIM_CONSOLE_USER / OPENSIM_CONSOLE_PASS not both set.
       Skipping credential writes.  If ConsoleUser/ConsolePass are already in
       OpenSim.ini they are left as-is; otherwise set the env vars and re-run:
         OPENSIM_CONSOLE_USER=... OPENSIM_CONSOLE_PASS=... $0
EOF
else
    cp "$OPEN_SIM" "$OPEN_SIM.bak"
    python3 - "$OPEN_SIM" "$user" "$pass" <<'PY'
import re, sys
path, user, passw = sys.argv[1], sys.argv[2], sys.argv[3]
txt = open(path).read()
if re.search(r'^\s*ConsoleUser\s*=', txt, re.M):
    txt = re.sub(r'^\s*ConsoleUser\s*=.*$',
                 'ConsoleUser = "' + user + '"', txt, flags=re.M)
else:
    txt += f'\n    ConsoleUser = "{user}"\n'
if re.search(r'^\s*ConsolePass\s*=', txt, re.M):
    txt = re.sub(r'^\s*ConsolePass\s*=.*$',
                 'ConsolePass = "' + passw + '"', txt, flags=re.M)
else:
    txt += f'    ConsolePass = "{passw}"\n'
open(path, "w").write(txt)
print("[set] ConsoleUser / ConsolePass updated in OpenSim.ini")
PY
fi

echo "done.  (restart OpenSim to pick up changes)"
