# Firestorm STL drag-and-drop import (OpenSim)

Drop an `.stl` file onto the Firestorm viewer while it is looking at the
configured OpenSim region, and Firestorm opens a floater asking whether to
import it as **Inventory (IAR)** or **World (OAR)**. It then runs the existing
`stl_drop_import.py` pipeline headlessly and streams its output into the
floater.

Extension matching is **case-insensitive**: `*.stl`, `*.STL`, `*.Stl`, etc.
all work.

## What this directory contains

| Path | Purpose |
| --- | --- |
| `newview/llstlimport.h` / `.cpp` | `.stl` detection (case-insensitive), region gate, arg builder. New files. |
| `newview/llfloaterstlimport.h` / `.cpp` | The IAR/OAR/Cancel floater; spawns the pipeline via `LLProcess` and streams output. New files. |
| `apply_patch.py` | Idempotent installer: copies the new files and edits the 4 existing checkout files by exact anchor. |
| `BUILD.md` | Exact configure + compile steps for the `ReleaseOS` (OpenSim) target. |

## How to apply

```bash
python3 apply_patch.py /absolute/path/to/phoenix-firestorm
```

It edits four existing files in place:

1. `indra/llwindow/llwindowsdl.cpp` — adds an `SDL_EVENT_DROP_FILE` case that
   forwards the dropped path to `LLWindowCallbacks::handleDragNDrop`.
2. `indra/newview/llviewerwindow.cpp` — adds the two includes, plus the `.stl`
   branch at the top of `LLViewerWindow::handleDragNDrop` (region gate, then
   show the floater).
3. `indra/newview/CMakeLists.txt` — registers the two new `.cpp` files
   (alphabetical placement).
4. `indra/newview/app_settings/settings.xml` — adds three runtime settings:
   `STLImportPython`, `STLImportPipelinePath`, `STLImportRegion`.

Re-running the script is safe; already-applied edits are skipped.

## Configure (Debug Settings floater, once)

Set these in the viewer (Advanced > Show Debug Settings, then Add new setting):

| Setting | Meaning | Example |
| --- | --- | --- |
| `STLImportPython` | Python interpreter that can run the pipeline | `/usr/bin/python3` |
| `STLImportPipelinePath` | Full path to `stl_drop_import.py` | `/home/rjodouin/Documents/git/opensim-tools/opensim-asset-creation/scripts/stl_drop_import.py` |
| `STLImportRegion` | Gate: distinctive substring of the live region name (case-insensitive) | `Ariadne` |

`STLImportRegion` defaults to `Ariadne`. It is a **substring** match against the
current region name, so it matches `Test Ariadne Region`, `Ariadne Test Region`,
or any region whose name contains `Ariadne`. Set it to the exact full region name
if you want a stricter gate.

## Credentials

The viewer never stores or sees OpenSim credentials. Set them in the
environment of the process that launches Firestorm; `stl_drop_import.py`
inherits them:

- `OPENSIM_CONSOLE_URL` (default `http://127.0.0.1:9000`)
- `OPENSIM_CONSOLE_USER` / `OPENSIM_CONSOLE_PASS`
- `OPENSIM_AVATAR_FIRST` / `OPENSIM_AVATAR_LAST` / `OPENSIM_AVATAR_PASS` (IAR only)
- `OPENSIM_REGION`

## Build

See `BUILD.md`. Target is `ReleaseOS` (no KDU, no FMOD, **with OpenSim**).

## License

All new files are LGPL-2.1-only (same as the Firestorm source) with
`<FS:STL>` change markers. Replace `<contributor name>` in each file header
with the actual author before committing. Modified Linden Lab files keep their
original headers; the added regions are wrapped in `// <FS:STL>` markers.

## Region-gate behavior

If you drop a `.stl` while the current region does **not** match
`STLImportRegion`, the drop is silently ignored (a `LL_WARNS` line is logged).
This is deliberate: the import is refused unless you are actually standing in
the target region.
