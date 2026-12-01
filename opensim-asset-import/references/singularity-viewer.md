# Singularity viewer: drag-and-drop architecture and build

Singularity (`github.com/siana/SingularityViewer`) is a Snowglobe-1.5 -> Ascent -> Singularity
lineage viewer. Everything here is read from the source, not from memory of other viewers.

## Drag-and-drop: where a dropped file actually enters

- The in-app drop callback is `LLViewerWindow::handleDragNDrop`
  (`indra/newview/llviewerwindow.cpp`, ~line 1064). It handles exactly two things:
  an **SLURL** drop and a **prim-media URL** drop. No file, no `.stl`, no path.
- The OS window layer emits a drop on **two platforms only**:
  - Windows: `indra/llwindow/lldragdropwin32.cpp`, `WM_DROPFILES` -> reads a URL string, never a file path.
  - macOS: `indra/llwindow/llwindowmacosx.cpp` (~line 3614) -> reads `kUTTypeURL` / `kUTTypeUTF8PlainText`.
    URL or plain text, never a file path.
  - **Linux/SDL: nothing.** `llwindowsdl.cpp::gatherInput()` (~line 1759) handles mouse, keyboard,
    resize, expose, activate, quit. There is no drop event and no `text/uri-list` / XDND handling.
- This fork targets **SDL 1.2** (`#if SDL_VERSION_ATLEAST(1,3,0)` guard appears in `llwindowsdl.cpp`).
  `SDL_DROPFILE` is an SDL 2.0 feature, so it cannot be used here.

### The rule this yields

"Add drag-and-drop support for file type X onto the viewer" on Linux is **not** a drop-type
registration. It is writing an XDND file-drop receiver into the SDL 1.2 window layer:
advertise the window, answer `XdndEnter` / `XdndPosition` / `XdndDrop`, read `text/uri-list`,
decode the `file://` URI into a path — then route that path into the import. The `newview`
drop handler is the *easy* half. On Windows/macOS even the existing receiver only ever
surfaces a URL string, so a file would need a new flavor/format read there too.

## Building (not for the faint of heart)

Clone shallow: `git clone --depth 1 https://github.com/siana/SingularityViewer.git` (~243 MB).

- **`develop.py` is a Python 2 wrapper** (`print >>`, `except X, err`, `import commands`).
  Do not run it. Invoke cmake directly against `indra/`.
- **`install.xml` + `autobuild` are dead.** They fetched prebuilt lib archives; `autobuild` is
  gone. Pass `-DSTANDALONE=ON` to build against system libraries and skip the archive prep.
- **cmake 4.x rejects the tree's `cmake_minimum_required(VERSION 2.8.10)`** with
  "Compatibility with CMake < 3.5 has been removed". Pass
  `-DCMAKE_POLICY_VERSION_MINIMUM=3.5` (the error message itself suggests this) to proceed.
- **`FindSDL.cmake` is not in the tree**; the `include(FindSDL)` relies on cmake's built-in
  `FindSDL` module, which is still shipped in cmake 4.2. No vendor needed.
- **`llwindow` depends only on OpenGL + SDL** (`cmake/LLWindow.cmake` includes `OpenGL` and
  `FindSDL`, nothing else). This is the target to build first to prove the drop layer without
  winning the whole media/audio dependency war.

Configure that stands up so far (Ubuntu 26.04 / gcc 15.2 / cmake 4.2):

```bash
cd indra && mkdir build-linux && cd build-linux
cmake -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
      -DCMAKE_BUILD_TYPE:STRING=RelWithDebInfo \
      -DSTANDALONE:BOOL=ON -DWORD_SIZE:STRING=64 ..
```

### Dependency mapping (what is dead vs. what blocks you)

- **Available on Ubuntu 26.04:** `libsdl1.2-dev` (1.2.72-1) — the one that matters for the
  drop layer. Also apr/aprutil/openal/gtk2/boost/curl (available but may not be installed).
- **Dead for good:** gstreamer 0.10 (`libgstreamer-plugins-base0.10-dev`), fmodex
  (`libfmodex-dev`), `libpng12-dev` (use `libpng-dev` = 1.6). These gate only the **media/audio**
  plugins — NOT `llwindow` and NOT the drop path. Do not let a dead media dep stall work on
  the window layer; FMOD is opt-in (`FMODEX` off by default).
- `scripts/install-deps.sh` is an honest but stale picture: it wants SDL 1.2 (real), gstreamer
  0.10 (dead), libpng12 (dead), and a 32-bit multilib build. Use it as a hint list, not a
  runnable installer.
