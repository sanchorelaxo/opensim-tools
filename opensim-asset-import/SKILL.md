---
name: opensim-asset-import
description: "Use when importing 3D content into OpenSimulator."
version: "1.0.0"
category: "gaming"
license: "MIT"
author: "Hermes Agent"
metadata:
  hermes:
    tags: [opensim, mesh, collada, viewer, import, screenshot]
---

# OpenSimulator asset import

Getting geometry into a local OpenSim standalone, and capturing what you imported.
The two repos under `~/Documents/git/opensim-tools/` and `~/Documents/git/opensim-server-mcp/`
cover server control and prim scripting. Neither of them parses a model file. Say so plainly
when a question assumes otherwise.

## When to Use

- The user asks which 3D file types can be imported, or whether a model format is supported.
- A model, DAE, OBJ, glTF or Blender file needs to end up rezzed in a local OpenSim region.
- A screenshot of imported content has to land in `~/Pictures`.
- `load xml2`, `llRezObject`, OAR or IAR comes up as the way to place an object.
- Removing or tearing down previously-merged OAR content — a "delete oar", a scene swap,
  or "restore the region to before `load oar --merge`" — is on the table.

## What each repo can and cannot do

- `opensim-server-mcp/opensim_mcp/server.py` exposes three tools (`get`, `set`, `run`) that
  post text commands to the REST console. No asset upload, no file handling.
- `opensim-tools/opensim-mcp/scripts/opensim-asset-tool.py` builds prims as XML2 and LSL.
  There is no mesh code path in it.
- Deeper docs live in the repos, not in this skill: `~/Documents/git/opensim-tools/opensim-mcp/references/prim-creation.md`,
  `~/Documents/git/opensim-tools/opensim-mcp/references/commands.md`,
  `~/Documents/git/opensim-tools/opensim-asset-creation/SKILL.md`.

So a model import is a viewer-client operation. The simulator stores the SL mesh asset;
the viewer is what reads a DAE and converts it.

## Rule: read the format list off the installed viewer, never from memory

The upload dialog's filter table is the real supported-format list for this machine.
Extract it before answering any "which file types" question:

```bash
strings -a /opt/firestorm-install/bin/do-not-directly-run-firestorm-bin \
  | grep -E '^\*\.' | sort -u
```

Do the same for whichever viewer is installed (`firestorm`, `singularity`, `alchemy`, `kokua`).
Model filters and texture filters are separate entries. A `.slm` filter is the viewer's own LOD
cache, not a source format someone can hand you. On Firestorm 6.6.17 the model list is
Collada `*.dae` alone; re-run the probe when the viewer changes instead of repeating a version
claim.

## Procedure

1. Start the server: `opensim-tools/opensim-mcp/scripts/start-opensim.sh`. Then confirm the
   REST console answers on 9000 (credentials via `OPENSIM_CONSOLE_USER` / `OPENSIM_CONSOLE_PASS` env vars) and read the region from
   `~/opensimulator/bin/Regions/Regions.ini` (`InternalPort`, `ExternalHostName`,
   `ResolveAddress`). All of these matter for a viewer login, so read them rather than assuming.
2. Prove the whole pipeline with the viewer's own sample model, `/opt/firestorm-install/cube.dae`,
   before touching the user's file. Build > Upload > Model. This separates "the import path
   works" from "the user's model is broken" and saves an hour of wrong guesses.
3. Verify the object exists in the scene after upload, with the MCP tools or the console:
   `show object name "<Name>"` or `show scene`. A filled upload floater is not proof.
4. Capture the result to `~/Pictures`. The viewer renders on `DISPLAY=:1` (XWayland under
   Wayland), so either the viewer's own PNG save or an X11 screen capture works. Name the
   file with an ASCII path.

## Headless mesh import (OAR merge)

When no viewer is available, geometry can still enter the simulator by building the SL mesh
asset binary and merging a snapshot OAR through the REST console. This path works end-to-end
but carries sharp edges the viewer path avoids: the binary format is fiddly, OAR merge skips
existing assets, and the result is viewer-visible but NOT validated against the viewer's mesh
decoder — a mesh that loads server-side can still crash the viewer on entry.

### Procedure

1. **Convert the source model to an STL or COLLADA triangulated mesh.** Blender is the
   shortest converter when no assimp is installed.

   **RESET the Blender scene before every STL-to-OBJ (or STL-to-DAE) conversion.** Delete
   all objects / start from a clean `.blend`, then `File > Import > STL`, then
   `File > Export > OBJ` (or Collada). Leftover objects from the previous model silently
   merge into the new export, corrupting the mesh with geometry that does not belong to it.

   **Decimate first — llmesh vertex indices are u16 (max 65,535) per submesh.** A dense
   STL (e.g. a 49,562-vertex model) overflows the 16-bit triangle-index packing and the
   encoder raises `struct.error: 'H' format requires 0 <= number <= 65535`. That panic is
   exactly what "the command hung" on. Decimate in Blender (Modifier > Decimate) to a few
   thousand vertices before converting — the SpiralCup source went 49,562 -> 5,993 verts
   (11,999 tris) and encoded cleanly.

2. **Build the binary LLSD mesh asset** with the generic tooling in
   `~/Documents/git/opensim-tools/opensim-asset-creation/scripts/`:
   ```bash
   python3 obj_to_llmesh.py model.obj -o model.llmesh --name "My Object"
   ```
   Normalizes to ~3.8 m largest dimension (2x avatar size) and derives a deterministic
   mesh asset UUID from the display name (`uuid5(DNS, "<slug>-asset")`). See
   `references/llmesh-format.md` for the binary structure and every pitfall that has
   bitten this path.

3. **Build a single-object OAR** by cloning an existing `save oar` snapshot object as the
   template:
   ```bash
   python3 build_mesh_oar.py \
       --template-oar /path/to/snapshot.oar \
       --template "Ariadne Controller" \
       --llmesh model.llmesh \
       --name "My Object" --position 97 121 27.5 --out model.oar
   ```
   The template object XML is a single-line `<SceneObjectGroup>` (NOT the pretty-printed
   `bin/` `<RootPart>` form, which does not load from OAR; no UTF-8 BOM). The builder
   swaps the old object/mesh UUIDs for fresh ones, empties `<TaskInventory>`, resets
   `<InventorySerial>` to `0`, and strips `<Media>` entirely.

4. **Load + verify** through the REST console. `opensim_console.py` is the shared client
   (`OPENSIM_CONSOLE_URL`/`OPENSIM_CONSOLE_USER`/`OPENSIM_CONSOLE_PASS` env vars, never
   plaintext credentials); `load_oar.py model.oar --verify "My Object"` wraps
   `load oar --merge --skip-assets` plus a `show object name` check. `setup_opensim.sh`
   applies the server config (`-console=rest`, `PublicPort` 9000, `WorldViewModule`)
   idempotently.

5. **CRITICAL — same `--name` to `obj_to_llmesh.py` and `build_mesh_oar.py`.** The mesh
   UUID is derived from the display name, so the two calls must get the SAME name or the
   OAR references an asset UUID that does not exist. If the object name and source
   filename must differ, pin the UUID explicitly (reuse the one `obj_to_llmesh.py` prints).

6. **CRITICAL — re-importing with the same UUID.** When an asset with the same UUID
   already exists in `Asset.db`, `load oar --merge` SKIPS it silently, so the old
   (possibly wrong) asset persists. Delete the asset row, or update the blob in place AND
   purge the Flotsam asset cache (`bin/assetcache/`) before restart — the cache keeps
   serving the old blob otherwise. The purge-and-restart procedure is documented in the
   project's `opensim-asset-creation/references/opensim-server-config.md`.
   ```bash
   sqlite3 ~/opensimulator/bin/Asset.db \
     "UPDATE assets SET Data = readfile('model.llmesh') WHERE UUID='<mesh-uuid>';"
   ```
   Confirm the row changed and re-query the blob size to verify. To fix an EXISTING object's
   orientation in place, UPDATE the OBJECT asset (`Type=6`) with identity-rotation XML — do NOT
   touch the mesh asset (`Type=49`); the mesh is orientation-preserving. Also delete any orphan
   "take-back" duplicate `inventoryitems` rows and their `Type=6` object assets (flags `2097152`
   mark an in-world rez→take-back copy), then purge + restart.

## STL drag-and-drop import (drop shim)

When the goal is "drop an `.stl` onto a window and have it imported into the
running region", a thin tkinter shim drives the existing headless pipeline.
Two scripts live in `~/Documents/git/opensim-tools/opensim-asset-creation/scripts/`:

- `stl_to_obj.py` — pure-python STL (binary or ASCII) -> OBJ. Welds vertex
  positions and averages face normals (area-weighted) so curved surfaces shade
  smoothly. No Blender/assimp needed. Warns when the welded vertex count reaches
  the llmesh u16 ceiling (65,535) and tells you to decimate.
- `stl_drop_import.py` — tkinter (+`tkinterdnd2`) drop window. On drop it (1)
  reads the live region via `show region` and REFUSES to import unless the name
  matches `--region` (default `OPENSIM_REGION` or "Ariadne Test Region"), (2)
  prompts IAR (inventory) vs OAR (world) as a modal Toplevel, (3) runs
  `stl_to_obj -> obj_to_llmesh -> build_mesh_{iar,oar}` and loads via
  `load oar --merge` or `load iar -m`. Credentials are env-only
  (`OPENSIM_CONSOLE_USER/PASS/URL`; IAR adds `OPENSIM_AVATAR_FIRST/LAST/PASS`
  and optional `OPENSIM_AVATAR_INV_PATH`).

Tk threading rule (this shipped as a bug once): the IAR/OAR prompt MUST run on
  the Tk main thread (a Toplevel + `grab_set` from a worker thread deadlocks or
  corrupts Tk). Marshal `StringVar.set`/`Progressbar.stop` from worker threads
  back onto the main loop with `root.after(0, ...)`. Only the subprocess pipeline
  runs on the worker thread. tkinterdnd2 monkey-patches `drop_target_register` /
  `dnd_bind` onto Tk widgets at import time, so a Pyright "cannot access
  attribute" for those is a false positive, not a real import error.

Headless equivalent (no GUI, no prompt):
`python3 stl_drop_import.py part.stl --dest OAR` (or `--dest IAR`).
This is the exact command shape the drop shim spawns, so proving it headlessly
de-risks the whole path before the viewer is involved. Use `/usr/bin/python3`
(system python), not the Hermes venv python on PATH.

### Runtime wiring for the SHIPPED viewer drop (the three things that make it actually run)

The drop patch only surfaces a floater; it does NOT import until three runtime
prerequisites hold, and ALL of them are read once at startup so a restart is mandatory.

1. **`STLImportPython` and `STLImportPipelinePath` must be set.** They default to
   EMPTY in the built viewer's `app_settings/settings.xml` (only `STLImportRegion`
   ships non-empty, `= Ariadne`). With either empty, `LLSTLImport::buildCommandLine`
   returns false and the floater shows `Error: set STLImportPython and
   STLImportPipelinePath in Debug Settings.` Set them to e.g.
   `STLImportPython = /usr/bin/python3` and `STLImportPipelinePath =` the absolute
   path to `stl_drop_import.py`.
2. **The viewer process must inherit the console credentials.** The desktop launch
   path (a transient systemd `app-firestorm_viewer@*.service`) does NOT carry
   `OPENSIM_CONSOLE_USER/PASS`, so the import subprocess the viewer spawns cannot
   authenticate to `:9000`. Export `OPENSIM_CONSOLE_USER/PASS` (and `OPENSIM_REGION`)
   from the launcher script (`/opt/firestorm_custom/firestorm`) before it execs the
   binary. IAR also needs `OPENSIM_AVATAR_FIRST/LAST/PASS`.
3. **Restart the viewer.** Settings load into `gSavedSettings` at startup and there is
   no live channel to change them (the Debug Settings floater is gated behind
   `UseDebugMenus`, i.e. the hidden Advanced menu, `Ctrl+Alt+Shift+S` does nothing
   until it is enabled).

Verify the restart took: `tr '\0' '\n' < /proc/<pid>/environ | grep ^OPENSIM_` should
list the exported vars on the NEW viewer PID.

The shim is a *separate* window, not the viewer. Making the literal "drop onto the
Singularity viewer" happen is a viewer-modification task with a hard gate: on Linux the
viewer's SDL 1.2 window layer has **no file-drop receiver at all** (it must be written as an
XDND handler), and on Windows/macOS the existing receiver only surfaces a URL string, never a
file path. See `references/singularity-viewer.md` for the drop architecture and the
cmake/build procedure.

## Headless mesh import (IAR to inventory)

When the object should land in the user's **inventory** (rez by hand later) rather
than directly in the region, build an IAR instead of an OAR. Same llmesh asset
(`obj_to_llmesh.py`), different container and item wrapper:

```bash
python3 build_mesh_iar.py \
    --template-oar /path/to/snapshot.oar \
    --template "Ariadne Controller" \
    --llmesh model.llmesh \
    --name "SpiralCup" \
    --description "..." \
    --out model.iar
```

then

```
load iar <first> <last> <inventory path> <avatar password> [<iar path>]
```

The `<password>` is the **avatar's actual login password**, NOT the console
`ConsolePass`. Do NOT assume it equals `MasterAvatarSandboxPassword` from
`Regions.ini`: that value is the bootstrap password for region setup and can
belong to a *different* account than the avatar you log in as (the standalone
keeps two accounts — the master avatar plus e.g. `Default rogadmin` — and the
sandbox password may hash to the wrong one). Verify the mapping in `auth.db`
before wiring the launcher: `SELECT UUID FROM auth;` then match
`md5(md5(candidate)+":"+salt)` against `passwordHash` for the avatar's UUID
(the avatar UUID is the `PrincipalID` in `userprofiles.db` where
`FirstName/LastName` = the login name). Target path is usually `/Objects`. Load
into the REST console via `opensim_console.py` and read the result lines for
`Successfully loaded N assets with M failures`.

**When shelling `load iar` through `opensim_console.py` as a subprocess, pass
the command as ONE joined string, not separate argv tokens.** `opensim_console.py`'s
argparse defines `command` with `nargs="+"`, so a bare `-m`/`--merge` token in
argv is parsed as an unknown *option* and argparse exits with `unrecognized
arguments`. Build `console_cmd = " ".join(["load","iar","-m",first,last,inv_path,passw,iar])`
and call `_run_py("opensim_console.py", "--url", base, console_cmd)`. `load_oar.py`
already does this; `stl_drop_import.py`'s IAR branch shipped the bug and it only
surfaced when the path was first exercised.

IAR format facts (verified against `InventoryArchiveReadRequest.cs` / the
archiver, not memory):

- **Control file is `archive.xml`** (`<archive major_version="0" minor_version="3"><assets_included>True</assets_included></archive>`), NOT a manifest.
- **A rezzable mesh is an Object item, not an `InventoryType.Mesh`.** The item XML is
  `<InventoryItem>` with `InvType=6`, `AssetType=6` (Object), and `AssetID` = the
  **object** asset UUID. The `<SceneObjectGroup>` object asset carries the mesh via
  `<SculptType>5</SculptType>` + `<SculptTexture><UUID>...mesh uuid...</UUID></SculptTexture>`.
  Linking invariant: item `AssetID` == object asset UUID; object `SculptTexture` == mesh asset UUID.
- **Object asset is in *original* xml format, NOT the OAR xml2 format.** The OAR
  `objects/*` member has `<SceneObjectPart>` directly under `<SceneObjectGroup>` with a
  self-closing `<OtherParts />`. `FromOriginalXmlFormat` does
  `ReadToFollowing("RootPart")` first — without the `<RootPart>` wrapper it runs to
  EOF and the load logs `'None' is an invalid XmlNodeType` and aborts that asset (items
  still load, so you get `Loaded 1 assets with 1 failures`). Wrap the root part in
  `<RootPart>...</RootPart>` and turn `<OtherParts />` into `<OtherParts></OtherParts>`.
- **Tar member order is enforced:** `archive.xml` first, then all `inventory/*`, then all
  `assets/*`. `assets/<uuid>_mesh.llmesh` (AssetType.Mesh=49) and
  `assets/<uuid>_object.xml` (AssetType.Object=6) are typed by filename extension, not by
  chasing item AssetIDs. Object item filename: `<Name>__<uuid>.xml` (double underscore).
- **Normalize `<Scale>` to `<X>1</X><Y>1</Y><Z>1</Z>`** when cloning — the donor prim's
  scale would multiply the already-normalized mesh — and zero both `<GroupPosition>` (inventory
  items are rezzed fresh) and `<RotationOffset>` (a tilted donor prim would otherwise bake a
  ~180° flip into the clone). Both `build_mesh_iar.py` and `build_mesh_oar.py` now do this
  automatically.
- **Verify in `Asset.db` and `inventory.db`, not just the console line.**
  `SELECT UUID,Name,Type,length(Data) FROM assets WHERE UUID='<mesh-uuid>'` should show
  `Type=49` with the llmesh byte length; the object asset `Type=6`. The `inventoryitems`
  table should have an `inventoryName` row with `assetType=6`, `invType=6` pointing at the
  object asset UUID. (Asset.db columns are `UUID`/`Type`, not `id`.)

### Object XML format (snapshot OAR)

| Element | Rule |
|---|---|
| `<Media>` | OMIT entirely. An empty `<Media></Media>` element triggers `PrimitiveBaseShape] error decoding MOAP xml`. |
| `<RootPart>` / `<Part>` | Single-line snapshot format has NO `<RootPart>` wrapper. Parts are direct children. |
| `<TaskInventory>` | When cloning a template, empty it — copied contents collide with the donor object. |
| `<InventorySerial>` | When cloning, reset to `0` — the importer reassigns it; a copied serial collides. |
| `<Name>` | Single-word names work with `show object name`. Multi-word needs `--regex`. |
| UTF-8 BOM | Do NOT include. The OAR serializer writes raw UTF-8 without a BOM. |
| `<SceneObjectGroup>` | Top-level element, single line, ends with `</OtherParts></SceneObjectGroup>`. |

### Headless screenshot (Warp3D + WorldView)

With the right config, the simulator renders a perspective JPEG from any camera position
over HTTP — no viewer required. The pipeline: Warp3DImageModule renders the 3D scene,
WorldViewModule serves it over HTTP.

#### Config checklist (all three must be set, then restart)

1. `OpenSim.ini` → `[Map]`:
   ```ini
   MapImageModule = "Warp3DImageModule"
   DrawPrimOnMapTile = true
   RenderMeshes = true
   ```
2. `config-include/Standalone.ini` → `[Modules]`:
   ```ini
   WorldViewModule = "WorldViewModule"
   ```
3. System.Drawing dependency:
   ```bash
   ln -sf /lib/libgdiplus.so ~/opensimulator/bin/libgdiplus.so
   ```
   Without this symlink, Warp3D fails at startup with `DllNotFoundException: libgdiplus`.

#### Capturing a screenshot

```bash
curl -o ~/Pictures/shot.jpg \
  "http://127.0.0.1:9000/worldview/<region-uuid>?\
  posX=128&posY=128&posZ=100&rotX=0&rotY=0&rotZ=-1&\
  fov=0.8&width=1024&height=768&usetex=false"
```

ALL 9 params are required — missing even one returns an empty body. Camera at Z=100
with posX/posY at region center (128,128) and rotZ=-1 (looking straight down) gives a
wide top-down view showing the island in water. Drop to Z=30 and point at the target
for an object close-up.

The region UUID comes from the REST console: `show region`, first field. Param details:
- `posX`, `posY`, `posZ` — camera world coordinates
- `rotX`, `rotY`, `rotZ` — camera look-at direction (not Euler angles; these are
  components of a direction vector from the camera toward the target)
- `fov` — field of view in radians (0.8 ≈ 46°)
- `width`, `height` — output JPEG dimensions
- `usetex=false` — skip terrain texturing (faster, avoids artifact tiles)

See `references/warp3d-setup.md` for the full config, debug log patterns, and
camera-position recipes.

## OAR packager (selective scene repackaging under the size cap)

`scripts/oar-packager.sh` is the admin tool for turning region content into a
holodeck "scene" asset that fits the OAR cap. It unloads one or more
`.oar`/`.tgz` into a temp workspace, shows the scene objects in a whiptail
checkbox list (uncheck = remove), repackages to a temp `.oar`, and REFUSES to
load when the result is over the cap (default 5 MB, `-c` / `OAR_CAP_MB`).
`load oar --merge` is always used (bare `load oar` wipes the region).
Credentials come only from `OPENSIM_CONSOLE_USER/PASS/URL`; only `-s` (fresh
`save oar`) and `-l` (load) touch the live console.

```bash
oar-packager.sh [-p] [-d 'GLOB'] [-r 'GLOB'] [-c 5] [-o out.oar] [-l] [-n] SRC.oar [MORE.oar ...]
```

- `-p` prune `assets/` no longer referenced by the kept objects (textures, meshes,
  scripts, notecards). Reference set = `objects/` + `settings/` + `landdata/` +
  `assets/*.xml|*.lsl|*.txt` (so coalesced object assets and script-inline uuids
  count as references). Region-default `00000000-*` assets are never pruned.
- `-d GLOB` drop every object whose name matches (scripted, non-interactive).
- `-r GLOB` protect objects matching this glob (repeatable); protects them from
  `-d` and checkbox unchecking, and transitively protects their referenced
  assets from `-p`.
- `-n` dry-run: repackage + validate + report, never load.

DELETE BLACKLIST (hard rule): objects whose name matches a protect glob are
NEVER removed. The default protect glob is `Ariadne*` (override with `-r` or
`OAR_PROTECTED_GLOBS`, newline-separated). This is what guarantees the Ariadne
controller and its support prims survive any repackaging.

OAR layout facts (verified against real OARs, not memory):

- Scene objects live at `objects/<Name>_<x>-<y>-<z>__<uuid>.xml` in BOTH the
  user's own snapshots and third-party OARs, and `<Name>` carries SPACES. Any
  glob over object names must not word-split; the packager enumerates with
  `find ... | while IFS= read -r` because `for f in $(find ...)` silently splits
  "Ariadne Controller" and miscounts every object (this was the first bug).
- OBJECT assets also exist as `assets/<uuid>_object.xml` (coalesced SOG copies);
  the named `objects/*.xml` member also embeds the prim's referenced asset uuids
  directly, so grepping `objects/` is a valid prune reference set.
- Third-party region OARs carry user-inventory assets
  (`*_clothing|_bodypart|_animation|_sound|_notecard`) that reference NOTHING
  in-world, so `-p` prunes them. Correct for a scene asset, wrong if the goal is
  to preserve resident inventory.

Verified (Universal Campus 2x2, 4,827 objects): `-d 'Primitive*'` removed
2,447 objects from the output archive; `-r 'Primitive*' -d 'Primitive*'` refused
all 2,447 (removed 0); a 72 MB source under the default 5 MB cap FAILED and
refused to load with a biggest-members list.

## Removing merged scene content (the inverse of `load oar --merge`)

OpenSim has no native "unload OAR". The only safe inverse of `load oar --merge` is a UUID
ledger tracked as you load. Verified against `ArchiveReadRequest.cs` and
`ObjectCommandsModule.cs`, not memory:

- **Merged objects get FRESH in-world UUIDs — the OAR's own object UUIDs are not valid
  delete targets.** `load oar --merge` calls `sceneObject.ResetIDs()` on every incoming
  `<SceneObjectGroup>` ("give all incoming scene objects new uuids"), so the filename UUID in
  `objects/<Name>_<x>-<y>-<z>__<uuid>.xml` is NOT the in-world UUID after the merge. Deleting
  by the OAR's object UUIDs deletes nothing, silently. Do not build a "delete oar" around it.
- **Enumerate live object UUIDs with `show object pos <x1,y1,z1> <x2,y2,z2>`** (two
  comma-separated vector args), WITHOUT `--full` — `--full` also prints part UUIDs, but
  `delete object id` needs GROUP UUIDs. The angle brackets ARE required — the live console
  rejects the unbracketed `0,0,0` start vector with `Error: Start vector '0,0,0' does not
  have a valid format`. Full-region box for a standard 1x1 is
  `show object pos <0,0,0> <256,256,4096>`. `ConsoleDisplayList` renders each summary row as
  `{key,left-padded} : {value}` (divider is the literal `" : "`), so the UUID line is
  `UUID<pad> : <hex>` — NOT `UUID: <hex>`. Extract with the whitespace-tolerant
  `UUID:\s*:\s*([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})`;
  a regex with the colon immediately after `UUID` silently matches nothing.
- **`delete object id <uuid>` is the ONLY delete variant with no confirmation prompt.**
  `delete object owner` / `creator` / `name` all call `Prompt("y/N")` and block a scripted
  REST console; `delete object id` deletes immediately. This is why an automated unload must
  target by UUID, one `delete object id` per entry.
- **Ledger recipe for a swap:** snapshot `show object pos` BEFORE the merge, run
  `load oar --merge <new>`, snapshot AFTER, diff the UUID sets = the new scene's ledger.
  To unload, replay `delete object id` once per ledger UUID, then discard the ledger. This
  touches only what that merge created and never the controller prims. Unloading moves at
  roughly 4 objects/second (one console command per delete, each awaited for the prompt), so
  a few-hundred-object scene takes several minutes to empty — that is expected lag, not a hang.
- **Plain `--merge` carries objects + assets but NOT terrain** (terrain needs
  `--merge-terrain`), so a scene swap that uses plain `--merge` swaps objects and leaves the
  region terrain alone by default.

## Pitfalls

- **`load xml2` silently drops objects on OpenSim 0.9.3.0**: no error line, `show object
  name` finds nothing. Never report an XML2 load as a successful import; the failure is
  documented in `~/Documents/git/opensim-tools/opensim-mcp/references/prim-creation.md`.
- **The console has no object creation or geometry editing commands.** In-world work goes
  through LSL `llRezObject()` from a rezzer prim, or through the viewer's build tools.
- **`opensim-asset-creation/scripts/iar_builder.py` lists `.obj` under the `object` asset
  type.** OpenSim Object assets are XML scene data, so that entry is an inventory extension,
  not a mesh import. Do not offer it as a format that can be rezzed from a file.
- **glTF, OBJ, STL, FBX and Blender files all need conversion to Collada before upload.**
  Check for a converter (`command -v blender assimp meshlab`) before promising the step
  works; if none is installed, say so and name Blender as the shortest install, since it
  exports Collada 1.4.
- **Mesh upload is client side by default.** The headless OAR-merge path (above) exists but
  requires hand-building the binary LLSD mesh asset — and the result is NOT validated against
  the viewer's mesh decoder. A mesh that imports cleanly server-side can crash the viewer on
  world entry (`unpackVolumeFaces: Empty face present!`). Prefer the viewer upload path for
  any mesh a human will look at.
- **LOD and physics variants ride along as filename suffixes** (`_LOD2`, `_LOD1`, `_LOD0`,
  `_PHYS`, `_LOW`, `_MED`), read from the viewer's `app_settings/settings.xml`. Union all
  names before advising a user whose model shows one LOD only.
- **Imported meshes can render upside-down — root cause is the object's `<RotationOffset>`, NOT the mesh.**
  The llmesh encoder is orientation-preserving: `parse_obj` reads x/y/z verbatim and
  `normalize_scale` only centers + uniformly scales (no axis swap, no Z-flip). The flip comes
  from the donor prim's `<RotationOffset>` quaternion being copied verbatim when cloning — a
  tilted template (e.g. "Ariadne Controller" at ~180°) bakes the tilt into every clone. Zero it
  to identity in the object asset: `<RotationOffset><X>0</X><Y>0</Y><Z>0</Z><W>1</W></RotationOffset>`.
  Verify with a LOW side-angle WorldView shot, not top-down: a 180° flip still shows a perfect
  circle from directly above. The SpiralCup imported upside-down the first time for this reason.
- **Bare `load oar` (no `--merge`) CLEARS all existing scene objects first.**
  A `load oar <path>` without `--merge` is a wipe-and-replace, not a merge: it
  deletes every prim in the region before loading the archive. `load_oar.py` must
  always run `load oar --merge`. Restoring after a wipe: `load oar --merge` the
  last `save oar` snapshot, then re-merge any other object OARs. Confirm with
  `show object name "<each>"` for every prim you care about.
- **OAR `--merge` skips existing asset UUIDs.** When re-importing with the same UUID, the old
  asset survives unless manually deleted or updated in `Asset.db` before the merge.
- **Refactoring a binary serializer is verified by byte-identity, not by tests passing.**
  When genericizing `llmesh.py` or any wire-format writer, `cmp` the new output against a
  known-good artifact — a unit test can stay green while the format silently changed
  (endianness, signedness, block order), which is exactly the class of bug that leaves a
  mesh invisible but physically solid.
- **Console-credential scripts must fail clearly, not fall back to `Test`/`secret`.**
  Require `OPENSIM_CONSOLE_USER`/`OPENSIM_CONSOLE_PASS` and return an explicit "not set"
  error when unset. The OpenSim stock default `Test`/`secret` is fine in documentation
  examples but must never be a code fallback — a fallback bakes a plaintext credential into
  source and silently authorizes against the wrong account. When scratching a stale script
  you did not author (e.g. an ad-hoc console-tester), scrub its hardcoded creds to env vars
  before committing it too.
- **The REST console `ReadResponses` body is NOT one `<Line>` per printed row.** A whole
  command's output arrives as a single `<Line Number="N" Level="" Prompt="..." Command="..."
  Input="...">` element whose body is multi-line text with `<`/`>` entity-escaped as
  `&lt;`/`&gt;`, followed by a final prompt element flagged `Prompt="true"`. Commands are
  async, so that prompt is the completion signal — poll `ReadResponses` until a
  `Prompt="true"` element arrives rather than trusting one settle-delay. The correct regex is
  `<Line Number="(\d+)"([^>]*)>(.*?)</Line>` with DOTALL; a naive
  `<Line Number="(\d+)">([^<]*)</Line>` needs `>` adjacent to the digits (the real
  attributes break it) AND cannot span the newlines, so it silently parses NOTHING and a
  before/after `show object pos` diff records zero UUIDs. The reference client
  `opensim-tools/opensim-asset-creation/scripts/opensim_console.py` does it right
  (`Line Number="(\d+)"[^>]*>(.*?)</Line>` with `re.S`).

## Reporting

Answer a factual format question with the format first, then the evidence path that proves it.
The user wants exact file paths and root cause plus fix, not an option table with a recommendation
buried at the bottom. English only.

See `references/import-paths.md` for the source-type to path table.
See `references/llmesh-format.md` for the binary LLSD mesh structure.
See `references/warp3d-setup.md` for the Warp3D config and camera-position recipes.
See `references/firestorm-viewer-drop.md` for the Firestorm C++ drop patch and the
full `ReleaseOS` build recipe (OpenSim flag, media deps, gcc-11 `[[maybe_unused]]`
data-member trap, webrtc half-install, self-referential map incomplete-type,
`LLStringExplicit` setText, and the XDND/Wayland drop-verification path —
`xprop XdndAware` vs the `xdnd_probe.py` accept check, the Wayland↔XWayland
mismatch, and the native-Wayland fix). See `references/singularity-viewer.md` for the SDL-1.2 viewer."}]
