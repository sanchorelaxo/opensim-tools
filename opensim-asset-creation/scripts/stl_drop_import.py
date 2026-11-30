#!/usr/bin/env python3
"""Drag-and-drop STL -> OpenSim importer (drop target + region-aware prompt).

Drop an ``.stl`` file onto this window.  The shim:

  1. Checks the live region via the REST console (``show region``); the
     import only proceeds when the running region name matches the one you
     are viewing (``--region``, default from ``OPENSIM_REGION``).
  2. Prompts you to choose INVENTORY (IAR) or WORLD (OAR).
  3. Runs the existing headless pipeline:
        stl_to_obj.py  ->  obj_to_llmesh.py  ->  build_mesh_{iar,oar}.py
     then loads it via the console (``load iar`` / ``load oar``).

All credentials come from the environment and are never stored in source:

    OPENSIM_CONSOLE_USER / OPENSIM_CONSOLE_PASS   REST console auth
    OPENSIM_CONSOLE_URL (optional)                default http://127.0.0.1:9000
    OPENSIM_AVATAR_FIRST / OPENSIM_AVATAR_LAST    avatar whose inventory gets
                                                  the IAR (IAR path only)
    OPENSIM_AVATAR_PASS                           avatar password (IAR path)
    OPENSIM_REGION                                expected running region name

The drop window uses tkinterdnd2 (the only dependency); the pipeline itself is
stdlib-only.  Run with the project venv, or any python3 with tkinterdnd2 +
ttk installed:

    python3 stl_drop_import.py
"""

import argparse
import os
import subprocess
import sys
import tempfile
import threading

SCRIPTS = os.path.dirname(os.path.abspath(__file__))

TEMPLATE_OAR = "/home/rjodouin/opensim-input/ariadne-snapshot.oar"
TEMPLATE_PRIM = "Ariadne Controller"
DEFAULT_REGION = "Ariadne Test Region"

# --- helpers the GUI thread shells out to (kept importable for testing) -----

def console_env(url=None):
    user = os.environ.get("OPENSIM_CONSOLE_USER", "")
    passw = os.environ.get("OPENSIM_CONSOLE_PASS", "")
    base = url or os.environ.get("OPENSIM_CONSOLE_URL", "http://127.0.0.1:9000")
    return base, user, passw


def _run_py(script, *args):
    cmd = [sys.executable, os.path.join(SCRIPTS, script)] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True)


def query_region(base_url=None):
    """Return the live region name from `show region`, or None on failure."""
    base, user, passw = console_env(base_url)
    env = dict(os.environ)
    if base:
        env["OPENSIM_CONSOLE_URL"] = base
    r = _run_py("opensim_console.py", "--url", base, "show region")
    if r.returncode != 0:
        return None
    for line in r.stdout.splitlines():
        marker = "Region information for "
        if marker in line:
            return line.split(marker, 1)[1].strip()
    return None


def region_ok(expected, base_url=None, log=None):
    """Confirm the live region name matches ``expected`` (substring, ci)."""
    name = query_region(base_url)
    if log:
        log(f"live region: {name!r}  (expect {expected!r})")
    if not name:
        return False, "cannot read live region (console down? env creds?)"
    if expected and expected.lower() not in name.lower():
        return (False,
                f"region mismatch: viewing '{name}', import targets "
                f"'{expected}'. Refusing to import into the wrong region.")
    return True, name


def convert_stl(stl_path, workdir, name, log):
    """STL -> OBJ -> llmesh.  Returns (.llmesh path, mesh uuid) or raises."""
    base = os.path.splitext(os.path.basename(stl_path))[0]
    obj = os.path.join(workdir, base + ".obj")
    llm = os.path.join(workdir, base + ".llmesh")

    log(f"stl_to_obj {stl_path} -> {obj}")
    r = _run_py("stl_to_obj.py", stl_path, "-o", obj)
    if r.returncode != 0:
        raise SystemExit("stl_to_obj failed:\n" + (r.stderr or r.stdout))

    log(f"obj_to_llmesh {obj} -> {llm}")
    r = _run_py("obj_to_llmesh.py", obj, "-o", llm, "--name", name)
    if r.returncode != 0:
        raise SystemExit("obj_to_llmesh failed:\n" + (r.stderr or r.stdout))
    out = (r.stdout or "") + (r.stderr or "")
    for line in out.splitlines():
        if "mesh asset UUID:" in line:
            mesh_uuid = line.split(":", 1)[1].strip()
            break
    else:
        mesh_uuid = None
    log(f"mesh asset UUID: {mesh_uuid}")
    return llm, mesh_uuid


def import_to_world(llmesh_path, name, workdir, log, base_url=None):
    """Build a one-object OAR and `load oar` it into the live region."""
    base, _u, _p = console_env(base_url)
    oar = os.path.join(workdir, name.replace(" ", "_") + ".oar")
    log(f"build_mesh_oar (template {TEMPLATE_PRIM})")
    r = _run_py("build_mesh_oar.py",
                "--template-oar", TEMPLATE_OAR,
                "--template", TEMPLATE_PRIM,
                "--llmesh", llmesh_path,
                "--name", name,
                "--out", oar)
    if r.returncode != 0:
        raise SystemExit("build_mesh_oar failed:\n" + (r.stderr or r.stdout))
    log(f"load oar {oar}")
    r = _run_py("load_oar.py", oar, "--verify", name, "--url", base)
    log((r.stdout or "").rstrip())
    if r.returncode != 0:
        raise SystemExit("load_oar failed:\n" + (r.stderr or r.stdout))
    return oar


def import_to_inventory(llmesh_path, name, workdir, log, base_url=None):
    """Build an IAR and `load iar` it into the avatar's inventory."""
    base, _u, _p = console_env(base_url)
    first = os.environ.get("OPENSIM_AVATAR_FIRST", "")
    last = os.environ.get("OPENSIM_AVATAR_LAST", "")
    passw = os.environ.get("OPENSIM_AVATAR_PASS", "")
    inv_path = os.environ.get("OPENSIM_AVATAR_INV_PATH", "Objects")
    if not (first and last and passw):
        raise SystemExit(
            "IAR import needs OPENSIM_AVATAR_FIRST / OPENSIM_AVATAR_LAST / "
            "OPENSIM_AVATAR_PASS set in the environment.")

    iar = os.path.join(workdir, name.replace(" ", "_") + ".iar")
    log(f"build_mesh_iar (template {TEMPLATE_PRIM})")
    r = _run_py("build_mesh_iar.py",
                "--template-oar", TEMPLATE_OAR,
                "--template", TEMPLATE_PRIM,
                "--llmesh", llmesh_path,
                "--name", name,
                "--out", iar)
    if r.returncode != 0:
        raise SystemExit("build_mesh_iar failed:\n" + (r.stderr or r.stdout))

    log(f"load iar into inventory/{inv_path} for {first} {last}")
    # Pass the console command as ONE joined token: opensim_console.py's
    # argparse uses nargs="+", so a bare "-m"/"--merge" token in argv would be
    # parsed as an unknown OPTION instead of part of the command (the same
    # reason load_oar.py builds the command as a single string).
    console_cmd = " ".join(["load", "iar", "-m", first, last, inv_path,
                            passw, iar])
    r = _run_py("opensim_console.py", "--url", base, console_cmd)
    log((r.stdout or "").rstrip())
    if r.returncode != 0:
        raise SystemExit("load iar failed:\n" + (r.stderr or r.stdout))
    return iar


def do_import(stl_path, choice, expected_region, base_url, log):
    """Full import flow, run on a worker thread.  Returns a result string."""
    name = os.path.splitext(os.path.basename(stl_path))[0]
    with tempfile.TemporaryDirectory(prefix="stl-import-") as wd:
        ok, msg = region_ok(expected_region, base_url, log)
        if not ok:
            return "BLOCKED: " + msg
        log(f"region confirmed: {msg}")
        llm, _uuid = convert_stl(stl_path, wd, name, log)
        if choice == "OAR":
            out = import_to_world(llm, name, wd, log, base_url)
            kind = "world (OAR)"
        else:
            out = import_to_inventory(llm, name, wd, log, base_url)
            kind = "inventory (IAR)"
    return f"IMPORTED {name!r} into {kind}\nartifact: {out}"


# --- GUI --------------------------------------------------------------------

def build_gui(expected_region, base_url, log):
    import tkinter as tk
    from tkinter import ttk
    import tkinterdnd2

    root = tkinterdnd2.TkinterDnD.Tk()
    root.title("STL -> OpenSim importer")
    root.geometry("420x260")

    status = tk.StringVar(value=(
        "Drop an .stl file here.\n"
        f"Target region: {expected_region or '(any)'}"))
    result = tk.StringVar(value="")

    frm = ttk.Frame(root, padding=12)
    frm.pack(fill="both", expand=True)
    ttk.Label(frm, textvariable=status, justify="left").pack(anchor="w")

    box = tk.Frame(frm, bg="#2b2b2b", height=110)
    box.pack(fill="both", expand=True, pady=8)
    ttk.Label(box, text="DROP .STL HERE",
              background="#2b2b2b", foreground="#cccccc",
              font=("sans", 14, "bold")).pack(expand=True)

    bar = ttk.Progressbar(frm, mode="indeterminate")
    bar.pack(fill="x", pady=4)

    ttk.Label(frm, textvariable=result, wraplength=380,
              justify="left").pack(anchor="w", pady=4)

    busy = {"on": False}

    def log_line(text):
        # marshal StringVar updates onto the Tk main loop (worker threads
        # must not touch Tk widgets directly)
        root.after(0, lambda: result.set(text))

    def finalize(text):
        busy["on"] = False
        root.after(0, lambda: (bar.stop(), result.set(text)))

    def on_drop(event):
        if busy["on"]:
            result.set("busy: an import is already running")
            return
        path = event.data.strip()
        if path.startswith("{") and path.endswith("}"):
            path = path[1:-1]  # some DnD sources wrap in braces
        if not path.lower().endswith(".stl"):
            result.set(f"not an .stl file: {path}")
            return
        if not os.path.isfile(path):
            result.set(f"file not found: {path}")
            return

        # The prompt MUST run on the Tk main thread.  It picks the destination
        # and then hands the (thread-safe) subprocess work to a worker thread.
        def picked(choice):
            if choice not in ("IAR", "OAR"):
                result.set("cancelled")
                return
            status.set(f"Importing {os.path.basename(path)} ...")
            busy["on"] = True
            bar.start(12)

            def worker():
                try:
                    out = do_import(path, choice, expected_region,
                                    base_url, log_line)
                    finalize(out)
                except Exception as e:  # noqa: BLE001
                    finalize(f"ERROR: {e}")

            threading.Thread(target=worker, daemon=True).start()

        ask_iar_oar(root, picked)

    box.drop_target_register("DND_Files")
    box.dnd_bind("<<Drop>>", on_drop)

    # drag-drop can also land on the root window
    root.drop_target_register("DND_Files")
    root.dnd_bind("<<Drop>>", on_drop)

    return root


def ask_iar_oar(root=None, on_pick=None):
    """Prompt IAR (inventory) vs OAR (world).

    With a ``root`` (GUI run) show a modal Toplevel and call ``on_pick`` with
    ``'IAR'``/``'OAR'``/``None`` on the Tk main thread.  Without a root
    (headless/test), prompt on stdin and run ``on_pick`` (or return the value).
    """
    import tkinter as tk
    from tkinter import ttk

    if root is None:
        ans = ""
        while ans not in ("i", "o"):
            ans = input("Import to [i]nventory (IAR) or [w]orld (OAR)? ").lower()
        val = "IAR" if ans == "i" else "OAR"
        if on_pick:
            on_pick(val)
        return val

    top = tk.Toplevel(root)
    top.title("Import destination")
    top.attributes("-topmost", True)
    top.geometry("+100+100")
    top.grab_set()
    frm = ttk.Frame(top, padding=16)
    frm.pack()
    ttk.Label(frm, text="Import this mesh as:").pack(anchor="w", pady=(0, 8))

    def pick(v):
        top.destroy()
        if on_pick:
            on_pick(v)

    ttk.Button(frm, text="INVENTORY (IAR)\nrez it yourself later",
               width=34, command=lambda: pick("IAR")).pack(fill="x", pady=3)
    ttk.Button(frm, text="WORLD (OAR)\nrez into the region now",
               width=34, command=lambda: pick("OAR")).pack(fill="x", pady=3)
    ttk.Button(frm, text="Cancel", command=lambda: pick(None)).pack(
        fill="x", pady=(6, 0))


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Drag-and-drop STL -> OpenSim (region-aware IAR/OAR)")
    ap.add_argument("stl", nargs="?", help="optional .stl to import directly")
    ap.add_argument("--region", default=os.environ.get("OPENSIM_REGION",
                                                       DEFAULT_REGION),
                    help="expected running region name "
                         "(default $OPENSIM_REGION or %(default)s)")
    ap.add_argument("--url", default=None, help="console base URL override")
    ap.add_argument("--dest", default=None, choices=["IAR", "OAR"],
                    help="skip the prompt for a fixed destination "
                         "(mainly for testing)")
    args = ap.parse_args(argv)

    # headless single-file path (no GUI) for scripting/tests
    if args.stl and (args.dest or not sys.stdin.isatty()):
        dest = args.dest or "OAR"
        print(do_import(args.stl, dest, args.region, args.url, print))
        return 0

    root = build_gui(args.region, args.url, print)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
