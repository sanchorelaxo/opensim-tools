# Firestorm native STL drag-and-drop import (viewer modification)

Delivering a *true* "drop an `.stl` onto the viewer" (— no separate tkinter window) means
patching the Firestorm C++ source. This reference is the recipe that works, derived from a
full implementation against pinned revision `4c731f5599f97a18407d42c9727db236df64e38f`.
The patched viewer still shells out to the existing `stl_drop_import.py` headless path
(`--dest {IAR,OAR} --region ...`), reusing the pipeline unchanged — no C++ mesh conversion.

## Delivery mode: source-space artifacts + idempotent apply script

When the checkout is **off-limits** (a repo-local `AGENTS.md` vault gate, or a decision to
never write into it), do NOT edit inside it. Instead:

1. Pin the exact revision (`git rev-parse HEAD`) and fetch every file you will touch from
   that SHA into a scratch cache (`raw.githubusercontent.com/<owner>/<repo>/<sha>/<path>`).
   Read the API surface off those cached files, not the live tree.
2. Author new `.cpp`/`.h` files **outside** the checkout, and write an `apply_patch.py` that
   (a) copies the new files and (b) edits each existing file by **exact anchor string
   replacement** with an idempotency marker per edit.
3. **Verify against a throwaway checkout**, never by applying to the real tree: reconstruct a
   bare `indra/...` directory tree in scratch from the cached target files, run
   `apply_patch.py` on it, and confirm every edit reports `patched` (not `FAIL`, meaning the
   anchor matched) and that a second run reports `skip` (idempotent). Also re-parse any edited
   XML for well-formedness.

The exact-anchor approach fails loud when the checkout drifts from the pinned revision
(`anchor not found`), which is precisely what you want for a vendor tree you cannot test by
building locally.

## The three touch points

1. **Linux/Windows drop receiver** — Firestorm's current window layer is **SDL3**, not SDL 1.2:
   `handleEvent(const SDL_Event&, bool)` with `SDL_EVENT_*`. Add a `case SDL_EVENT_DROP_FILE:`
   before the `default:` case; the path is in `event.drop.data` (a `const char*`). Forward it
   with `mCallbacks->handleDragNDrop(this, LLCoordGL(0,0), MASK_NONE,
   LLWindowCallbacks::DNDA_DROPPED, std::string(event.drop.data))`. (SDL 1.2 — Singularity —
   has no drop receiver at all; Windows used `WM_DROPFILES` → `completeDragNDropRequest`.)
2. **Viewer decision point** — `LLViewerWindow::handleDragNDrop(LLWindow*, LLCoordGL, MASK,
   DragNDropAction, std::string)` is the single choke point that also handles SLURL and
   prim-media. Add an `.stl` branch at its top: only act on `DNDA_DROPPED` (not track/hover),
   gate on the live region, then open the floater and return `DND_MOVE`; otherwise `DND_NONE`.
3. **Floater** — build programmatically (LLFloater + LLButton set: Inventory=IAR, World=OAR,
   Cancel), spawn the pipeline with `LLProcess::create` (NOT `fork`/`exec`), and stream the
   child's stdout via `getReadPipe(LLProcess::STDOUT).getline()` into an LLTextEditor while it
   runs. `Cancel` mid-run kills the child.

## Gotchas that cost time

- **Header locations drifted**: `llfloater.h`, `llfloaterreg.h`, `llbutton.h`, `lltextbox.h`,
  `lltexteditor.h`, `llview.h`, `llpanel.h` live under `indra/llui/` in current Firestorm. A
  raw fetch against the old `indra/newview/` path 404s; fetch from `indra/llui/`.
- **`llwindow.h` needs no patch** for a drop feature: `LLWindowCallbacks` is forward-declared
  there; the concrete callback signature lives in a sibling header. Reuse existing symbols.
- **Case-insensitive extension match is a hard requirement**: drop targets are `*.stl`,
  `*.STL`, `*.Stl`, … Compare the lowercased last four chars to `.stl` (same for the region
  gate). Never `===` a suffix against a fixed `"stl"` string.
- **Region gate must be enforced at drop time**: refuse the import unless the live region name
  matches the configured setting (`STLImportRegion`, a case-insensitive *substring* match —
  a substring lets `Ariadne` match `Test Ariadne Region` and vice-versa).
- **Credentials are env-only** (`OPENSIM_CONSOLE_URL/USER/PASS`, IAR adds
  `OPENSIM_AVATAR_FIRST/LAST/PASS`); the viewer settings must never store them — the child
  process inherits them from the environment that launched the viewer.
- **License**: Firestorm source is LGPL-2.1-only. Wrap every modified region in `// <FS:STL>`
  markers and preserve the original modification-notice headers; keep the `$LicenseInfo$`
  block in any new file.

## Build

Target is **`ReleaseOS`** (no KDU, no FMOD; do not use a plain `Release` or `ReleaseFS`
target). **`ReleaseOS` alone does NOT enable OpenSim support** — the configuration name only
sets `INSTALL_PROPRIETARY=FALSE`; OpenSim is a separate CMake option that defaults OFF. You
must also pass `-DOPENSIM:BOOL=ON` (see below) or the build logs `-- Compiling without
OpenSim support`, which this project treats as fatal. Ubuntu 22.04 x86_64, gcc 11, glibc ≥ 2.34, autobuild
≥ 3.9.3, and **`ninja`** (Firestorm pins `-G Ninja`; `apt install ninja-build` or cmake
reports it cannot find a build program).

```bash
export AUTOBUILD_VARIABLES_FILE=/src/fs-build-variables/variables
cd /src/phoenix-firestorm
pip install -r requirements.txt                     # gives autobuild
python3 apply_patch.py /src/phoenix-firestorm       # the idempotent installer
autobuild configure -A 64 -c ReleaseOS -- -DLL_TESTS:BOOL=FALSE -DOPENSIM:BOOL=ON -DVIEWER_CHANNEL:STRING=Firestorm-OpenSim
autobuild build -A 64 -c ReleaseOS -DOPENSIM:BOOL=ON -DVIEWER_CHANNEL:STRING=Firestorm-OpenSim
```

**`-DOPENSIM:BOOL=ON` is mandatory, even on `ReleaseOS`.** `indra/CMakeLists.txt` declares
`option(OPENSIM "OpenSim support" OFF)`, so OpenSim support defaults OFF regardless of the
configuration name; running without the flag prints `Compiling without OpenSim support` and
builds a Second Life-only viewer. `scripts/configure_firestorm.sh` maps its `--opensim` flag
to `-DOPENSIM:BOOL=ON` (line 476) — a manual `autobuild configure` must pass it directly.
Never add Havok (`-DHAVOK_TPV:BOOL=ON`): `indra/cmake/Variables.cmake` force-disables OpenSim
when Havok is enabled, silently undoing the flag.

**Keep the `--` and every `-D` flag on ONE line — never split the command with a `\`
continuation.** autobuild's `configure` subparser collects everything after `--` as
`additional_options` (`nargs='*'`); a wrapped or pasted line can drop the `--`/flag pairing
and autobuild then rejects the orphaned flag with `unrecognized arguments:
-DVIEWER_CHANNEL...` (identical shape to Firestorm's own `build.sh` invocation — `--` first,
then all `-D` flags on the same line).

**`-DVIEWER_CHANNEL` is mandatory for a manual build, not cosmetic.** Firestorm's
`indra/cmake/Variables.cmake` comments out its `VIEWER_CHANNEL` default and the
`fs-build-variables/variables` file does not set it; the official `build.sh` wrapper injects
it (line 210). A plain `autobuild configure` leaves `VIEWER_CHANNEL` empty, and
`indra/cmake/Tracy.cmake` line 8 — `string(TOLOWER ${VIEWER_CHANNEL} channel_lower)` —
collapses to a call with no output variable, so CMake aborts with
`string no output variable specified` from every module's `include(LLCommon.cmake)`. Any
non-empty value works; avoid one that starts with `Second Life Test` (that string flips
`USE_TRACY` default to ON). Pass the same flag to `build`, per Firestorm's "same switches
again" rule.

New runtime settings to register in `indra/newview/app_settings/settings.xml`:
`STLImportPython` (interpreter path), `STLImportPipelinePath` (full path to
`stl_drop_import.py`), `STLImportRegion` (region gate, default `Ariadne`).

**Half-installed prebuilt packages:** if a configure dies mid-download (the ~55 MB `webrtc`
prebuilt is the usual victim), autobuild can extract the package's files into
`build-linux-x86_64/packages/` but abort before recording it in
`packages/installed-packages.xml`. The files exist but are unowned, `webrtc_installed` stays
`1`, and every later configure re-runs `autobuild install webrtc` only to fail with
`ERROR: Package 'webrtc' attempts to install files already installed` (surfaced upstream as
`Prebuilt.cmake:75 Failed to download or unpack prebuilt 'webrtc'`). It is NOT a missing
dependency — Firestorm pulls webrtc from `secondlife/3p-webrtc-build`, not
`introlab/webrtc-native-build`. Fix: delete the orphaned files and the stale tracking flag,
then re-run configure (the fresh install records the manifest and the flag flips to `0`):

```bash
cd /src/phoenix-firestorm/build-linux-x86_64/packages
rm -rf include/webrtc lib/release/libwebrtc.a LICENSES/webrtc-license.txt
rm -f cmake_tracking/webrtc_installed
```

**Install the media dev packages before configuring — they are hard `REQUIRED`
pkg-config probes, not optional.** The `firestorm-builder` image does not carry
vlibc, and on Ubuntu 22.04 the needed packages are:

```bash
apt-get install -y libvlc-dev libvlccore-dev \
    libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev
```

These correspond to the ONLY three `pkg_check_modules(... REQUIRED ...)` calls in
the tree: `LibVLCPlugin.cmake:15` (`libvlc`, note the extra `IMPORTED_TARGET` arg) and
`GStreamer10Plugin.cmake:13-14` (`gstreamer-1.0` + `gstreamer-plugins-base-1.0`). A
missing `libvlc` fails as `A required package was not found` naming the module. A
missing `wayland-client` is a *non*-`REQUIRED` probe (`UI.cmake:15`) that only prints
`compiling without full wayland support` and falls back to X11/XWayland — that one is
safe to ignore unless native Wayland is wanted (`libwayland-dev wayland-protocols`).
Before chasing more "required package not found" errors, `grep -rn
'pkg_check_modules.*REQUIRED' indra/cmake/ indra/media_plugins/` to enumerate the full
hard set — it is closed and short.

**GCC 11 ignores `[[maybe_unused]]` on a non-static data member and warns
`'maybe_unused' attribute ignored`, which `-Werror` promotes to a fatal error — even in
a C++20 build (`ReleaseOS` compiles with `-std=gnu++20`, not C++17).** The attribute is
valid on a data member per the C++17/20 standard, but gcc-11 does not honor it there
(gcc-12 added support), so it is a no-op that only trips `-Wattributes`. The pinned
revision has exactly one such stale attribute — `indra/media_plugins/cef/volume_catcher.h:56`
(`[[maybe_unused]] VolumeCatcherImpl *pimpl;`, a `<FS:Beq/>` fork mark). It is wrong
regardless: `pimpl` IS dereferenced by the real Linux implementation
(`linux/volume_catcher_linux.cpp`), and only the macOS null impl omits the member (guarded
by `#if LL_LINUX || LL_WINDOWS`). Strip the attribute and rebuild — ninja resumes without
reconfiguring:

```bash
sed -i 's/\[\[maybe_unused\]\] //' /src/phoenix-firestorm/indra/media_plugins/cef/volume_catcher.h
```

`grep -rnE '^\s+\[\[maybe_unused\]\] [A-Za-z_]' indra/` before fixing — data-member
`[[maybe_unused]]` is rare (this is the only one), while the same attribute on locals,
parameters and functions is valid in C++17 and does not error, so do not blanket-strip it.

**`LLTextBox::setText` takes `const LLStringExplicit&`, whose `const char*` constructor
is `explicit` — a bare string literal will not convert** (`cannot convert 'const char
[N]' to 'const LLStringExplicit&'`). Wrap literals: `setText(LLStringExplicit("..."))`.
A `std::string` argument converts implicitly (that constructor is NOT `explicit`), so
only literals bite. `LLFloater::setTitle` and `LLButton::setLabel` take
`const std::string&` and are unaffected. When adding UI in the feature's own
`llfloaterstlimport.cpp`, grep new code for `setText("` before building and wrap every
literal.

**A class that names `std::unordered_map<std::string, SelfType>::iterator` inside its
own body force-instantiates the map while `SelfType` is still incomplete — a hard error
in libstdc++-11** (`'std::pair<...>::second' has incomplete type`).
`indra/llui/llcallbackmap.h` triggers it: line 42 aliases
`map_t = std::unordered_map<std::string, LLCallbackMap>` and lines 43-44 name
`map_t::iterator`/`map_t::const_iterator` before `LLCallbackMap` is complete. Fix: delete
the two iterator typedefs — the map's by-value/pointer uses elsewhere (`mFactoryMap`,
`sFactoryStack`) are fine, they instantiate only after the class is complete — and write
`auto` at the single real use site (`llpanel.cpp`'s
`map_const_iter_t iter = factory_map->find(...)`).

## Verify the drop on the running viewer (no rebuild)

To test a drop against an **already-built, already-running client**, do not touch the
checkout or `build`/`src` dirs. The path is read-only recon plus one injected XDND event:

1. **Find the live log stream first — the file is a decoy.** Firestorm's launcher runs under
   a systemd **user** unit (`app-firestorm_viewer@<hash>.service`), so the client's
   stdout/stderr go to journald, NOT `~/.firestorm_x64/logs/Firestorm.log`. That file is
   stale (the prior instance's clean shutdown: `fuser` finds no holder and the process has no
   fd on it). Watch the real stream with
   `journalctl --user -u 'app-firestorm_viewer*' -f` — it carries FPS/heartbeat, asset,
   memory, and any `LL_WARNS` lines; grep it for `stl|drop|dnd|floater|modal` to watch the
   drop path react. `cef.log` is a separate, always-live file.
2. **Confirm the window accepts drops.** `xprop -id <winid> XdndAware` returns `BITMAP` for
   the SDL client window. Query the **client** window (from `xwininfo -root -tree`), NOT its
   WM parent frame — the frame is not XdndAware. The client runs SDL x11 on XWayland, so the
   standard XDND protocol applies unchanged.
3. **Inject the drop.** Use system `/usr/bin/python3` (has `python-xlib`; the venv interpreter
   does not). `scripts/xdnd_drop.py <winid-hex> <stl-path>` acts as an XDND *source*: it
   sends XdndEnter/Position/Drop, then serves the `text/uri-list` selection back to SDL. A
   `served=True` in its output means SDL actually requested the data, so the drop event fired.
4. **Screenshot and inspect.** `import -window <winid> out.png` (ImageMagick), then
   vision-analyze the PNG for the `LLFloaterSTLImport` floater showing
   `Drop target ready: <leaf>`. Dismiss any lingering quit/confirm modal before dropping so it
   does not swallow focus.
5. **If you must drive the viewer UI with synthetic input (focus the 3D terrain, open a
   menu, walk), use XTest through python-xlib and pass `root` to every `MotionNotify`.**
   `xtest.fake_input(d, X.MotionNotify, x=x, y=y, root=d.screen().root.id)` — without the
   explicit `root=` the pointer motion is silently ignored (the pointer never moves) while
   key events still land on whatever widget has focus; the tell-tale symptom is a
   "click the viewport then press W" walk-test that dumps letters into the Nearby Chat field
   instead of moving the avatar. XTest key injection works without `root=`; only motion
   needs it. Re-query the window geometry each time (`xwininfo -root -tree | grep -i
   firestorm`): the user moves the window between runs, and cached negative-offset clicks
   land nowhere.

## Why a real file-manager drop does nothing (Wayland ↔ XWayland mismatch)

`xprop XdndAware = BITMAP` only proves the target *advertises* XDND. It does NOT
prove the target *accepts* the offered file type — and `scripts/xdnd_drop.py` masks that
distinction, because it fires XdndDrop without waiting for the accept status, so it
"works" even when a real source would refuse. To check acceptance, send XdndEnter +
XdndPosition and read the XdndStatus reply (word[1] bit 0 = accept, word[4] = the action atom): `scripts/xdnd_probe.py <winid>`. Use this the moment a real drag "does
nothing" but the synthetic drop still imports.

On a Wayland desktop (cosmic-comp; XWayland on `:1`) the viewer is an X11 client while
the file managers (COSMIC Files, Nautilus) are native-Wayland clients. The compositor
does NOT bridge a Wayland drag onto an XWayland window, so the drop never reaches the
viewer — "nothing happens" — even though the viewer accepts drops fine (the synthetic
XDND source proves the target path works). This is a *source-side delivery* failure, not
a target refusal; switching file managers does not fix it.

Fix: run the viewer **natively on Wayland** so it is co-native with the file managers and
they do native Wayland→Wayland DnD. The launcher (`/opt/firestorm_custom/firestorm`) only
forces `SDL_VIDEO_DRIVER=x11` when that backend is UNSET on a Wayland+NVIDIA session and
it honors an explicit value, so this is a reversible per-launch test:

```bash
SDL_VIDEO_DRIVER=wayland /opt/firestorm_custom/firestorm
```

Confirm the build ships the Wayland driver first (it is compiled in when present):
`strings bin/do-not-directly-run-firestorm-bin | grep -E 'SDL\.window\.wayland|sWaylandData'`.
**This is CONFIRMED working (2026-11-30):** a native-Wayland viewer receives drag-and-drop
from both Nautilus and COSMIC Files. The launcher now **defaults to `SDL_VIDEO_DRIVER=wayland`**
on a Wayland+NVIDIA session (was `x11`), so a plain `/opt/firestorm_custom/firestorm` is all
it takes; an explicitly-set backend still wins. Without a viewer restart, force a file
manager onto X11 so its drag is plain XDND.
`GDK_BACKEND=x11 nautilus` is a NO-OP while a Nautilus instance already runs: Nautilus is
single-instance (D-Bus), so the second launch refocuses the existing Wayland process
instead of starting an X11 one. Kill it first, then verify the new process actually
carries `GDK_BACKEND=x11` (not the global `wayland,x11`) in `/proc/<pid>/environ`:

```bash
pkill -f nautilus; GDK_BACKEND=x11 nautilus &
xwininfo -root -tree | grep -i nautilus   # an X11 window must appear
```

## Runtime pipeline preconditions (drop opens the floater; the import still needs these)

`LLSTLImport::buildCommandLine` reads `STLImportPython` (interpreter path) and
`STLImportPipelinePath` (full path to `stl_drop_import.py`) from Debug Settings; **both
default empty**, so a fresh install opens the floater with the file but prints
`Error: set STLImportPython and STLImportPipelinePath in Debug Settings.` and cannot spawn
the child. Only `STLImportRegion` (default `Ariadne`) is pre-populated in
`app_settings/settings.xml`. The spawn argv is
`<STLImportPython> <STLImportPipelinePath> <stl> --dest {IAR,OAR} --region <STLImportRegion>`,
so the `--dest`/`--region` flags must line up with `stl_drop_import.py`'s headless path —
run that exact command by hand (creds exported) to prove the pipeline works before blaming
the viewer; any viewer-side failure after a clean headless run is a settings/env problem.

**Fix the two empty settings by editing the file, not the Debug Settings floater.** The
floater (`Ctrl+Alt+Shift+S`) lives inside the hidden Advanced menu gated by `UseDebugMenus`,
so it is not reliably reachable, and in any case the values are loaded once at startup:
`buildCommandLine` reads the in-memory copy at drop time, so **any change to
`STLImportPython`/`STLImportPipelinePath`/`STLImportRegion` requires a viewer restart** —
there is no live channel. Write the values straight into the installed tree
`/opt/firestorm_custom/app_settings/settings.xml`: find the `<key>STLImportPython</key>` map
and set the `<string>` under its `<key>Value</key>` to the interpreter (e.g.
`/usr/bin/python3`), and the same for `STLImportPipelinePath` (full path to
`stl_drop_import.py`). Re-parse the file for well-formedness after editing.

**The child inherits the *viewer's* environment, not the test shell's.** The desktop-
launched viewer runs under a systemd transient unit whose `Environment` carries only
XDG/DESKTOP tokens, so `OPENSIM_CONSOLE_USER`/`OPENSIM_CONSOLE_PASS` (and IAR's
`OPENSIM_AVATAR_FIRST/LAST/PASS`) must be `export`ed in the viewer **launcher script**
(`/opt/firestorm_custom/firestorm`) — that is the one source present on every launch,
including the desktop one. Otherwise the pipeline's own `region_ok()` fails even after the
two paths are set. A single restart picks up the edited settings and the launcher env
together.
