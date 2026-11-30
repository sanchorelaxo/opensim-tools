# STL drag-and-drop import into Firestorm — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Drop an `.stl` onto the Firestorm window while in the Ariadne region, and import it into OpenSim via the existing Python pipeline, choosing Inventory (IAR) or World (OAR) through a native viewer prompt.

**Architecture:** Add an SDL3 file-drop receiver in the window layer, route `.stl` paths through a native floater prompt, and shell out to the already-verified `stl_drop_import.py` pipeline as a subprocess. No C++ reimplementation of the conversion pipeline.

**Tech Stack:** C++ (Firestorm viewer, SDL3), LLWindow/LLViewerWindow/LLFloater/LLProcess, TUT test harness, autobuild + Ubuntu 22.04 container.

**Spec:** `~/Documents/git/opensim-tools/opensim-asset-creation/docs/2026-11-30-stl-drop-firestorm-design.md`

## Global Constraints

- Build toolchain: Ubuntu 22.04 LTS, gcc 11, glibc >= 2.34, autobuild 3.9.3+, target `ReleaseOS` (OpenSim-enabled). This host is Pop!_OS 26.04 / gcc 15.2, so all builds happen in a Ubuntu 22.04 container.
- Pipeline entry: `stl_drop_import.py <file.stl> --dest IAR|OAR [--region X] [--url Y]`, stdlib-only headless, env-only credentials (`OPENSIM_CONSOLE_*`, `OPENSIM_AVATAR_*`).
- Credentials never baked into the viewer source; the subprocess inherits the viewer's environment.
- Default region name literal: `"Ariadne Test Region"`.
- Dest values are exactly `"IAR"` and `"OAR"`.
- Accept only `.stl` (case-insensitive); region match is case-insensitive substring.
- English, Latin script only in all code/comments/strings.

## Review Focus

1. **Wrong region** — dropping while viewing a different region must NOT import, and must not even open the prompt. Test: `acceptDrop(..., "Other Region", "Ariadne Test Region")` is false.
2. **Wrong extension** — a `.dae`/`.obj`/`.jpg` drop must be ignored. Test: `acceptDrop("cube.dae", region, region)` is false.
3. **Case/whitespace in filename** — `MODEL.STL` must still route. Test: `acceptDrop("MODEL.STL", ...)` is true.
4. **Empty target region (no gate)** — an empty configured region must accept any region (mirrors pipeline `if expected and ...`). Test: `acceptDrop(foo.stl, "Anywhere", "")` is true.
5. **Command shape** — the argv handed to the process must preserve the file path, dest, and region verbatim (a path with spaces must stay a single argument). Test: `buildCommand` with a path containing a space produces a single un-split element.

---

## Task 0 (M0 gate): Ubuntu 22.04 container + ReleaseOS build

**Files:** none in-repo (environment).

- [ ] Confirm podman or docker is usable; if neither, install one.
- [ ] Launch an Ubuntu 22.04 container with GL passthrough and mounts for the source tree.
- [ ] In the container: install the build packages and `gcc-11`; `pip install -r requirements` (autobuild), confirm `autobuild --version` >= 3.9.3.
- [ ] Clone `phoenix-firestorm` and `fs-build-variables` inside the container's source dir.
- [ ] `export AUTOBUILD_VARIABLES_FILE=.../fs-build-variables/variables && autobuild configure -A 64 -c ReleaseOS -- -DLL_TESTS:BOOL=OFF`.
- [ ] `autobuild build -A 64 -c ReleaseOS`.
- [ ] Verify: `build-linux-x86_64/newview/packaged/firestorm` exists and launches (GL context) inside the container.

This is the HARD GATE. If the release build does not stand up, stop and fall back to option B.

---

## Task 1: Pure import-decision helper + TUT test (RED-GREEN-REFACTOR)

**Files:**
- Create: `indra/newview/llstlimport.h`
- Create: `indra/newview/llstlimport.cpp`
- Test: `indra/newview/tests/llstlimport_test.cpp` (if this fork wires newview tests; otherwise add under the existing `indra/*/tests` TUT tree and register in its CMakeLists)

**Interfaces:**
- Produces:
  - `namespace LLSTLImport`
  - `bool acceptDrop(const std::string& filename, const std::string& current_region, const std::string& target_region);`
  - `std::vector<std::string> buildCommand(const std::string& python, const std::string& pipeline_path, const std::string& stl_path, const std::string& dest, const std::string& region);` — argv where `dest` is `"IAR"`/`"OAR"`.

- [ ] **Step 1:** Write the TUT test asserting: `.stl` accepted, `.STL` accepted, `.dae` rejected, empty filename rejected, region substring match (ci), non-matching region rejected, empty target region accepts any.

- [ ] **Step 2:** Build the test target; confirm it fails to compile (types absent).

- [ ] **Step 3:** Implement `acceptDrop` (extension check via last path component, case-insensitive; region gate only when `target_region` non-empty).

- [ ] **Step 4:** Run the test; confirm it passes.

- [ ] **Step 5:** Add `buildCommand` test (exact argv, path-with-space stays one element) and implement; run; pass.

- [ ] **Step 6:** Commit: `feat(stl-import): pure drop-acceptance and command helpers`.

---

## Task 2: SDL3 drop receiver in the window layer

**Files:**
- Modify: `indra/llwindow/llwindowsdl.cpp` (`LLWindowSDL::handleEvent`, add `case SDL_EVENT_DROP_FILE:`)
- Modify: `indra/llwindow/llwindow.h` (add `LLWindowCallbacks::handleFileDrop`)
- Modify: `indra/llwindow/llwindow.cpp` (default no-op returning `DND_NONE`)

**Interfaces:**
- Produces: `LLWindowCallbacks::DragNDropResult handleFileDrop(LLWindow* window, const std::string& path)`.
- Consumes: Task 1 helper (called later from newview, not here).

- [ ] **Step 1:** Add `handleFileDrop` to `LLWindowCallbacks` (declare + default no-op).
- [ ] **Step 2:** In `llwindowsdl.cpp`, enable the drop event and add the `SDL_EVENT_DROP_FILE` case reading the path from the `SDL_DropEvent` (`event.drop.data`) and invoking `mCallbacks->handleFileDrop(this, path)`.
- [ ] **Step 3:** Rebuild `llwindow`; verify no warnings and the binary links.
- [ ] **Step 4:** Commit.

---

## Task 3: Routing + native prompt floater + subprocess + settings

**Files:**
- Create: `indra/newview/llfloaterstlimport.h` / `.cpp`
- Modify: `indra/newview/llviewerwindow.cpp` (implement `handleFileDrop`)
- Modify: `indra/newview/app_settings/settings.xml` and `settings_cmds.xml` (new debug settings)

**Interfaces:**
- Consumes: `LLSTLImport::acceptDrop`, `LLSTLImport::buildCommand` (Task 1); `LLWindowCallbacks::handleFileDrop` (Task 2).
- Produces: `LLFloaterSTLImport` (open/close, IAR/OAR/Cancel buttons); settings `STLImportRegion`, `STLImportPipelinePath`, `STLImportPython`.

- [ ] **Step 1:** Add the three debug settings (defaults: `STLImportRegion="Ariadne Test Region"`, `STLImportPython="python3"`, `STLImportPipelinePath` absolute).
- [ ] **Step 2:** Implement `LLViewerWindow::handleFileDrop`: guard on `LLSTLImport::acceptDrop(path, gAgent.getRegion()->getName(), gSavedSettings.getString("STLImportRegion"))`; on false, toast and return `DND_NONE`; on true open `LLFloaterSTLImport` and return `DND_MOVE`.
- [ ] **Step 3:** Build `LLFloaterSTLImport`: filename + region label, Inventory (IAR) / World (OAR) / Cancel buttons.
- [ ] **Step 4:** On a destination pick, spawn `LLSTLImport::buildCommand(...)` via `LLProcess` (indra/llcommon/llprocess), capture stdout/stderr and stream into the floater; on exit show success or error tail.
- [ ] **Step 5:** Full `ReleaseOS` rebuild; verify clean compile and link.
- [ ] **Step 6:** Commit: `feat(stl-import): native IAR-OAR drop on the viewer window`.

---

## Task 4: End-to-end verification

- [ ] Drop a known-good STL in the Ariadne region; floater appears.
- [ ] Choose World (OAR): verify with `show object name` via `opensim_console.py`.
- [ ] Choose Inventory (IAR): verify `inventoryitems` row + `Type=6` object asset in `inventory.db`/`Asset.db`.
- [ ] Drop outside the region (or a non-STL): confirm it is ignored with a toast.
- [ ] Confirm pipeline `test_mesh_import.py` still passes unchanged.
- [ ] Commit any fixes; final branch review.
