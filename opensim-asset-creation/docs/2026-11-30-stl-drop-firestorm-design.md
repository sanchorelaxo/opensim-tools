# STL drag-and-drop import into Firestorm (drop onto the viewer window)

Date: 2026-11-30
Status: draft, pending approval

## Intent and why

Today you drop an `.stl` onto a separate tkinter shim window (`stl_drop_import.py`),
which gates on the live region, prompts IAR vs OAR, and runs the tested headless
pipeline into OpenSim. You want that drop to land on the **Firestorm window itself**,
so the import starts because the viewer is looking at the Ariadne region, with the
destination chosen through a native viewer prompt instead of a Tk window.

## Goals

- Dropping an `.stl` onto the Firestorm window (Linux) triggers import when the viewer
  is in the configured region.
- A native viewer floater prompts Inventory (IAR) vs World (OAR) vs Cancel.
- The viewer spawns the existing Python pipeline as a subprocess and streams its
  progress/result into the floater.
- Region gating: the drop does nothing (or warns) outside the configured region.

## Non-goals / anti-goals

- No reimplementation of STL -> OBJ -> llmesh -> OAR/IAR in C++. The tested,
  byte-verified Python pipeline (`stl_to_obj.py` -> `obj_to_llmesh.py` ->
  `build_mesh_{oar,iar}.py` -> `load oar`/`load iar`) stays as-is.
- No use of the viewer's own mesh-upload path (`Build > Upload > Model`, Collada ->
  UploadModel). That produces a mesh asset in inventory, NOT an IAR and NOT an OAR.
- No change to credential handling: env-only, never baked into the viewer.
- Anti-goal: shipping this without the region gate, or with credentials in source.

## Constraints

- **Build toolchain.** Firestorm's documented Linux build is Ubuntu 22.04 LTS with
  gcc 11, glibc >= 2.34, 16 GB RAM, ~64 GB disk. This machine is Pop!_OS 26.04 with
  gcc 15.2, so a native build is high-risk and unsupported. The build must run in an
  Ubuntu 22.04 container/VM (podman or docker), or we fight gcc 15 + prebuilt lib ABI
  drift. The build target must be **`ReleaseOS`** (or `RelWithDebInfoOS`) — the
  OpenSim-enabled configuration.
- **Window layer.** `indra/llwindow/llwindowsdl.cpp` is SDL3 and has no drop events
  (mouse/keyboard/resize/close only). The drop receiver must be written there.
- **Viewer drop handler.** `LLViewerWindow::handleDragNDrop` only understands SLURL
  navigation and prim-media URLs, on every platform. A file-path path must be added.
- **Pipeline contract.** `stl_drop_import.py <file.stl> --dest IAR|OAR [--region X] [--url Y]`
  runs the whole flow synchronously, gating on the live region name (substring, ci)
  read from the REST console (`show region`), and prints a result string. stdlib-only
  in headless mode (no tkinter import). Credentials from env:
  `OPENSIM_CONSOLE_USER/PASS/URL`, `OPENSIM_AVATAR_FIRST/LAST/PASS`,
  `OPENSIM_AVATAR_INV_PATH`. Hardcoded template: `TEMPLATE_OAR =
  /home/rjodouin/opensim-input/ariadne-snapshot.oar`, `TEMPLATE_PRIM = "Ariadne
  Controller"`.

## Approaches (decided)

- **A — in-viewer drop + native prompt + shell to pipeline** (chosen). True drop onto
  Firestorm; reuses the proven pipeline.
- **B — keep the tkinter shim** (rejected). Zero viewer work, but it is a separate
  window, which is exactly what this task is trying to eliminate.
- **C — native C++ pipeline** (rejected). Re-invites every documented pitfall those
  scripts already solve (u16 index ceiling, OAR xml-vs-original format, tar member
  order, archive.xml/IAR layout, asset-cache purge) for no gain.

## Implementation

### 1. Drop receiver — llwindow layer

- `indra/llwindow/llwindowsdl.cpp`, `LLWindowSDL::handleEvent`: add
  `case SDL_EVENT_DROP_FILE:` (and any needed `SDL_SetEventEnabled`), read the dropped
  filesystem path from the `SDL_DropEvent`, and invoke a new callback. Exact SDL3 field
  name to confirm at implementation time (`event.drop.data`).
- `indra/llwindow/llwindow.cpp` / header: add `LLWindowCallbacks::handleFileDrop(...)`
  with a default no-op.
- Windows (`WM_DROPFILES` via `completeDragNDropRequest`) and macOS are out of scope
  for this personal build; note the extension point but do not implement.

### 2. Routing — newview layer

- Implement `handleFileDrop` in `LLViewerWindow`: if the path ends with `.stl` and
  `gAgent.getRegion()->getName()` matches the configured region name, open the import
  floater; otherwise show a toast (not an STL / wrong region).

### 3. Native prompt floater

- New `LLFloaterSTLImport`: shows the filename and target region, with
  Inventory (IAR) / World (OAR) / Cancel buttons. Selecting a destination launches the
  import; Cancel destroys the floater.

### 4. Subprocess spawn + progress

- Spawn the pipeline asynchronously, inheriting the viewer's environment:
  `python3 <pipeline>/stl_drop_import.py "<path>" --dest IAR|OAR --region "<region>"`.
- Stream stdout/stderr lines into the floater as progress; on exit show success or the
  error tail.

### 5. Settings

- New debug settings (via `app_settings/settings.xml` + `settings_cmds.xml`):
  `STLImportRegion` (default "Ariadne Test Region"), `STLImportPipelinePath`,
  `STLImportPython` (default "python3").

## Verification

- M0 gate: a working `ReleaseOS` viewer build in an Ubuntu 22.04 container on this host.
- Drop a known-good STL; confirm floater appears; choose OAR and confirm with
  `show object name`; choose IAR and confirm an `inventoryitems` row + `Type=6` asset.
- Confirm drop outside the region (or wrong extension) is ignored with a toast.
- Pipeline tests (`test_mesh_import.py`) remain green and unchanged.

## Milestones

- **M0** — working Firestorm `ReleaseOS` build on this machine (container). HARD GATE:
  if this does not stand up, option A is not viable and we fall back to B.
- **M1** — drop receiver + routing + floater + subprocess + settings.
- **M2** — end-to-end verification against the live Ariadne region.

## Left to the builder

- Exact SDL3 drop-event field/enable call, confirmed against the SDK in the build tree.
- Whether to fill Windows/macOS receivers (defer for this personal build).
- Floater layout details (a single compact floater following existing `LLFloater`
  conventions).
