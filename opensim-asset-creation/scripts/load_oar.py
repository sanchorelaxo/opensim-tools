#!/usr/bin/env python3
"""Load a mesh OAR into a running OpenSim region and verify it (headless).

``load oar`` merges by default, so sending a one-object OAR (from
``build_mesh_oar.py``) adds the prim to the region without disturbing anything
else.

Usage:
    load_oar.py portal_cube.oar --verify "Portal Cube"

Credentials come from the environment (see ``opensim_console.py``).
"""

import argparse
import re
import sys
import time

import opensim_console


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Load a mesh OAR into the region via the REST console")
    ap.add_argument("oar", help="path to the .oar to load")
    ap.add_argument("--verify", default=None,
                    help="object name to confirm with `show object name` after "
                         "loading")
    ap.add_argument("--url", default=None,
                    help="console base URL (default $OPENSIM_CONSOLE_URL or "
                         "http://127.0.0.1:9000)")
    args = ap.parse_args(argv)

    # load (merge).  --merge is CRITICAL: a bare `load oar` clears all
    # existing scene objects before loading, which would wipe the region.
    out = opensim_console.run(f"load oar --merge {args.oar}", base=args.url)
    interesting = [t for _, t in out if re.search(
        r"ARCHIVER|mesh|llmesh|error|warn|fail|Load|Restored|created|rezzed",
        t, re.I)]
    print(f"=== load oar {args.oar} ===")
    for ln in (interesting or [t for _, t in out][-40:]):
        print(ln)
    print()

    if args.verify:
        time.sleep(3)
        out = opensim_console.run(
            f'show object name "{args.verify}"', base=args.url)
        print(f'=== show object name "{args.verify}" ===')
        for _, t in out[-30:]:
            print(t)
        print()

    print("DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
