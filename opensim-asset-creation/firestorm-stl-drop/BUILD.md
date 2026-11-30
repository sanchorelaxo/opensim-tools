# Build runbook: Firestorm STL drop (OpenSim target)

Pinned source revision: `4c731f5599f97a18407d42c9727db236df64e38f`.
Target configuration: `ReleaseOS` (no KDU, no FMOD, **with OpenSim**).

## 0. Prerequisites

- Ubuntu 22.04 x86_64, gcc 11, glibc >= 2.34, >= 16 GB RAM, 64 GB disk, 4+ cores.
  All of this is provided by the `firestorm-builder` container image.
- `autobuild` >= 3.9.3.
- `ninja` (Firestorm's configure pins the Ninja generator; the `firestorm-builder`
  image has `ninja-build` installed).
- Source checkouts at `~/src/phoenix-firestorm` and `~/src/fs-build-variables`
  (the doc's default names; this machine has them under `~/Documents/git/`).

## 1. Start the build container (mount the source tree)

```bash
podman run -it --name fscnt -v ~/Documents/git:/src \
    firestorm-builder /bin/bash
```

The `firestorm-builder` image already has gcc-11/g++-11 selected via
update-alternatives, plus the full build-dep list
(libgl1-mesa-dev, libglu1-mesa-dev, libpulse-dev, build-essential, python3-pip,
git, libssl-dev, libxinerama-dev, libxrandr-dev, libfontconfig-dev,
libfreetype6-dev, cmake, and friends).

It does **not** include the media dev packages, which the media plugins need.
Install them in the container before configuring (Ubuntu 22.04):

```bash
apt-get update && apt-get install -y libvlc-dev libvlccore-dev \
    libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev
```

(`libvlc` → `LibVLCPlugin.cmake:15`, `gstreamer-1.0` +
`gstreamer-plugins-base-1.0` → `GStreamer10Plugin.cmake:13-14`; these three are
the only `pkg_check_modules(... REQUIRED ...)` probes in the tree, so this
covers all hard media requirements.)

Wayland support is optional but noise-free to satisfy; without it configure
prints `compiling without full wayland support` (non-fatal, falls back to
X11/XWayland). For native Wayland add:

```bash
apt-get install -y libwayland-dev wayland-protocols
```

If you rebuild the image, bake both lines into the Dockerfile so the
dependencies survive container restarts.

## 2. Apply the patch (on the host is fine, or inside the container)

```bash
cd /path/to/firestorm-stl-drop
python3 apply_patch.py /src/phoenix-firestorm
```

Confirm it reports 4 files copied and 6 edits patched/skipped, with no `FAIL`.

## 3. Install Autobuild

```bash
cd /src/phoenix-firestorm
pip install -r requirements.txt
autobuild --version   # must say 3.9.3 or higher
```

## 4. Configure

```bash
export AUTOBUILD_VARIABLES_FILE=/src/fs-build-variables/variables
cd /src/phoenix-firestorm
autobuild configure -A 64 -c ReleaseOS -- -DLL_TESTS:BOOL=FALSE -DOPENSIM:BOOL=ON -DVIEWER_CHANNEL:STRING=Firestorm-OpenSim
```

Note the `--` then all `-D` flags on ONE line. Do not split this across
lines (a stray `\` continuation or wrapped paste drops the `--`/flag pairing
and autobuild reports `unrecognized arguments: -DVIEWER_CHANNEL...`).

`-DVIEWER_CHANNEL` is required for a manual build: Firestorm's `Variables.cmake`
comments out its default and the `variables` file does not set it, so a plain
`autobuild configure` leaves it empty and `Tracy.cmake`
(`string(TOLOWER ${VIEWER_CHANNEL} …)`) fails with
`string no output variable specified`. The official `build.sh` wrapper injects
it the same way (line 210).

`-DOPENSIM:BOOL=ON` is the part that matters for this project. Despite the
`ReleaseOS` name, the config only sets `INSTALL_PROPRIETARY=FALSE`; it does not
turn OpenSim on. CMake's `option(OPENSIM "OpenSim support" OFF)`
(`indra/CMakeLists.txt:86`) defaults it OFF, so without this flag you get the
fatal `Compiling without OpenSim support` line. `configure_firestorm.sh` maps
`--opensim` to `-DOPENSIM:BOOL=ON` (line 476).

First configure downloads the prebuilt third-party packages (large; needs
network and disk).

### Known gotcha: `webrtc` "Failed to download or unpack… Process returned 1"

Symptom: configure dies at `Prebuilt.cmake:75` on `webrtc`, and a manual
`autobuild install webrtc` reports `Package 'webrtc' attempts to install files
already installed` with a huge list of `conflicting files`. Cause: a prior
aborted configure extracted webrtc's files but never recorded them in
`packages/installed-packages.xml`, leaving a half-installed state; the
`cmake_tracking/webrtc_installed` flag stays `1`, so it re-attempts forever.

Fix (clear the orphans, then re-configure):

```bash
cd /src/phoenix-firestorm/build-linux-x86_64/packages
rm -rf include/webrtc lib/release/libwebrtc.a LICENSES/webrtc-license.txt
rm -f cmake_tracking/webrtc_installed
```

Note: this is *not* a missing dependency. Firestorm pulls the webrtc prebuilt
from `secondlife/3p-webrtc-build` (a `.tar.zst` GitHub release asset), not from
`introlab/webrtc-native-build`.

## 5. Build

```bash
autobuild build -A 64 -c ReleaseOS
```

This is the long step. Keep the AUTOBUILD_VARIABLES_FILE export active.

- Low-memory builds: reduce core count (e.g. constrain with
  `-- -DCMAKE_BUILD_PARALLEL_LEVEL=4` is not used by autobuild; instead give the
  container more RAM/swap). 10 GB+ swap recommended on first full build.
- SDL2 install hiccup (if hit): remove the stale SDL2 files per
  `doc/building_linux.md`, then rebuild.
- `'maybe_unused' attribute ignored [-Werror=attributes]` on
  `volume_catcher.h:56` (if hit): the pinned revision has a stale
  `[[maybe_unused]]` on a data member, which is only valid in C++20 and trips
  `-Werror` in this C++17 build. Remove it:
  `sed -i 's/\[\[maybe_unused\]\] //' /src/phoenix-firestorm/indra/media_plugins/cef/volume_catcher.h`
  — this is the only data-member `[[maybe_unused]]` in the tree, and `pimpl` is
  genuinely used by `linux/volume_catcher_linux.cpp`, so removal is correct.
- `'std::pair<…, LLCallbackMap>::second' has incomplete type` (if hit):
  `llcallbackmap.h:42` declares the self-referential
  `std::unordered_map<std::string, LLCallbackMap>`, then `:43-44` name
  `map_t::iterator`/`const_iterator` and force its instantiation while
  `LLCallbackMap` is still incomplete — a hard error in libstdc++ 11. Fix by
  deleting both iterator typedefs and using `auto` at the one use site:
  `sed -i '/typedef map_t::iterator map_iter_t;/d; /typedef map_t::const_iterator map_const_iter_t;/d' /src/phoenix-firestorm/indra/llui/llcallbackmap.h`
  `sed -i 's/LLCallbackMap::map_const_iter_t iter = factory_map->find( name );/auto iter = factory_map->find( name );/' /src/phoenix-firestorm/indra/llui/llpanel.cpp`
- `cannot convert 'const char [N]' to 'const LLStringExplicit&'` (in this
  feature's own `llfloaterstlimport.cpp`): `LLTextBox::setText` takes
  `const LLStringExplicit&`, whose `const char*` constructor is `explicit`,
  so literals must be wrapped: `setText(LLStringExplicit("..."))`.
  (`std::string` arguments convert implicitly — only literals bite.)
  `setTitle` and `LLButton::setLabel` accept `const std::string&`, so they are
  unaffected. Already fixed in `newview/llfloaterstlimport.cpp`; re-run
  `apply_patch.py` or apply the same wrap if you add more literal `setText`
  calls.

## 6. Package + copy out

```bash
rsync -rptgoDLK --update --progress \
    /src/phoenix-firestorm/build-linux-x86_64/newview/packaged/ /path/to/dest
```

## 7. Run

```bash
cd /path/to/dest
export OPENSIM_CONSOLE_URL=http://127.0.0.1:9000
export OPENSIM_CONSOLE_USER=... OPENSIM_CONSOLE_PASS=...
export OPENSIM_AVATAR_FIRST=... OPENSIM_AVATAR_LAST=... OPENSIM_AVATAR_PASS=...
./firestorm
```

Log in, teleport to the target region, drag an `.stl` (any case) onto the
window, and pick Inventory (IAR) or World (OAR).

## Verification checklist (run against real hardware)

1. Region gate: in a non-matching region the drop is ignored; in the matching
   region the floater opens.
2. `*.stl` and `*.STL` both open the floater.
3. IAR path completes and the item appears in inventory; OAR path completes and
   the terrain/content appears.
4. `stl_drop_import.py` console output streams into the floater; Cancel during
   a run kills the child cleanly.
