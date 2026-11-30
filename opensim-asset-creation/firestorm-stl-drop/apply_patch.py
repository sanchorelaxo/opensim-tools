#!/usr/bin/env python3
"""
Apply the OpenSim STL drag-and-drop import feature to a Firestorm checkout.

Usage:
    python3 apply_patch.py /abs/path/to/phoenix-firestorm

Idempotent: safe to re-run; edits already present are skipped, and any
missing anchor (meaning the checkout differs from the pinned revision) is
reported without touching the file.

Pinned source revision: 4c731f5599f97a18407d42c9727db236df64e38f

The four new source files live in ./newview/ and are copied verbatim into
indra/newview/. The four existing files are edited by exact-anchor
string replacement below.
"""

import shutil
import sys
from pathlib import Path

# --- New files (source rel-path -> destination rel-path under checkout) ----
NEW_FILES = {
    "newview/llstlimport.h": "indra/newview/llstlimport.h",
    "newview/llstlimport.cpp": "indra/newview/llstlimport.cpp",
    "newview/llfloaterstlimport.h": "indra/newview/llfloaterstlimport.h",
    "newview/llfloaterstlimport.cpp": "indra/newview/llfloaterstlimport.cpp",
}

# --- Existing-file edits: (rel-path, old, new, idempotency-marker) ----------
EDITS = [
    (
        "indra/newview/llviewerwindow.cpp",
        '#include "llviewerprecompiledheaders.h"\n#include "llviewerwindow.h"\n',
        '#include "llviewerprecompiledheaders.h"\n#include "llviewerwindow.h"\n'
        '#include "llfloaterstlimport.h"\n#include "llstlimport.h"\n',
        "llfloaterstlimport.h",
    ),
    (
        "indra/newview/llviewerwindow.cpp",
        "    LLWindowCallbacks::DragNDropResult result = LLWindowCallbacks::DND_NONE;\n"
        "\n"
        "    const bool prim_media_dnd_enabled = gSavedSettings.getBOOL(\"PrimMediaDragNDrop\");\n",
        "    LLWindowCallbacks::DragNDropResult result = LLWindowCallbacks::DND_NONE;\n"
        "\n"
        "    // <FS:STL> OpenSim STL drag-and-drop import\n"
        "    if (LLSTLImport::isSTLFile(data))\n"
        "    {\n"
        "        if (action != LLWindowCallbacks::DNDA_DROPPED)\n"
        "        {\n"
        "            // Only the final drop triggers an import; ignore track/hover events.\n"
        "            return LLWindowCallbacks::DND_NONE;\n"
        "        }\n"
        "        if (!LLSTLImport::isInConfiguredRegion())\n"
        "        {\n"
        "            LL_WARNS(\"STLImport\") << \"Ignoring .stl drop outside configured region\" << LL_ENDL;\n"
        "            return LLWindowCallbacks::DND_NONE;\n"
        "        }\n"
        "        LLFloaterSTLImport::show(data);\n"
        "        return LLWindowCallbacks::DND_MOVE;\n"
        "    }\n"
        "    // </FS:STL>\n"
        "\n"
        "    const bool prim_media_dnd_enabled = gSavedSettings.getBOOL(\"PrimMediaDragNDrop\");\n",
        "STLImport::isSTLFile(data)",
    ),
    (
        "indra/llwindow/llwindowsdl.cpp",
        "        case SDL_EVENT_WINDOW_CLOSE_REQUESTED:\n"
        "        {\n"
        "            if(mCallbacks->handleCloseRequest(this, true))\n"
        "            {\n"
        "                // Get the app to initiate cleanup.\n"
        "                mCallbacks->handleQuit(this);\n"
        "                // The app is responsible for calling destroyWindow when done with GL\n"
        "            }\n"
        "            break;\n"
        "        }\n"
        "        default:\n"
        "            LLGameControl::handleEvent(event, app_has_focus);\n",
        "        case SDL_EVENT_WINDOW_CLOSE_REQUESTED:\n"
        "        {\n"
        "            if(mCallbacks->handleCloseRequest(this, true))\n"
        "            {\n"
        "                // Get the app to initiate cleanup.\n"
        "                mCallbacks->handleQuit(this);\n"
        "                // The app is responsible for calling destroyWindow when done with GL\n"
        "            }\n"
        "            break;\n"
        "        }\n"
        "        case SDL_EVENT_DROP_FILE:\n"
        "        {\n"
        "            // <FS:STL> OpenSim STL drag-and-drop import: forward the dropped\n"
        "            // file path to the viewer, which decides whether to import it.\n"
        "            // (case-insensitive .stl check happens in LLViewerWindow.)\n"
        "            if (event.drop.data != nullptr)\n"
        "            {\n"
        "                mCallbacks->handleDragNDrop(this, LLCoordGL(0, 0), MASK_NONE,\n"
        "                                            LLWindowCallbacks::DNDA_DROPPED,\n"
        "                                            std::string(event.drop.data));\n"
        "            }\n"
        "            break;\n"
        "        }\n"
        "        default:\n"
        "            LLGameControl::handleEvent(event, app_has_focus);\n",
        "SDL_EVENT_DROP_FILE",
    ),
    (
        "indra/newview/CMakeLists.txt",
        "    llfloaterspellchecksettings.cpp\n    llfloatertelehub.cpp\n",
        "    llfloaterspellchecksettings.cpp\n    llfloaterstlimport.cpp\n    llfloatertelehub.cpp\n",
        "llfloaterstlimport.cpp",
    ),
    (
        "indra/newview/CMakeLists.txt",
        "    llstatusbar.cpp\n    llstylemap.cpp\n",
        "    llstatusbar.cpp\n    llstlimport.cpp\n    llstylemap.cpp\n",
        "llstlimport.cpp",
    ),
    (
        "indra/newview/app_settings/settings.xml",
        "    <key>PrimMediaMaxRetries</key>\n",
        "    <key>STLImportPython</key>\n"
        "    <map>\n"
        "      <key>Comment</key>\n"
        "      <string>Path to the Python interpreter used for the OpenSim STL drag-and-drop import pipeline.</string>\n"
        "      <key>Persist</key>\n"
        "      <integer>1</integer>\n"
        "      <key>Type</key>\n"
        "      <string>String</string>\n"
        "      <key>Value</key>\n"
        "      <string></string>\n"
        "    </map>\n"
        "    <key>STLImportPipelinePath</key>\n"
        "    <map>\n"
        "      <key>Comment</key>\n"
        "      <string>Path to stl_drop_import.py, the OpenSim STL import pipeline entry point.</string>\n"
        "      <key>Persist</key>\n"
        "      <integer>1</integer>\n"
        "      <key>Type</key>\n"
        "      <string>String</string>\n"
        "      <key>Value</key>\n"
        "      <string></string>\n"
        "    </map>\n"
        "    <key>STLImportRegion</key>\n"
        "    <map>\n"
        "      <key>Comment</key>\n"
        "      <string>Region name (or distinctive substring) that gates OpenSim STL imports. Case-insensitive.</string>\n"
        "      <key>Persist</key>\n"
        "      <integer>1</integer>\n"
        "      <key>Type</key>\n"
        "      <string>String</string>\n"
        "      <key>Value</key>\n"
        "      <string>Ariadne</string>\n"
        "    </map>\n"
        "    <key>PrimMediaMaxRetries</key>\n",
        "STLImportPython",
    ),
]


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python3 apply_patch.py /abs/path/to/phoenix-firestorm")
        return 2

    root = Path(sys.argv[1]).resolve()
    if not (root / "indra" / "newview").is_dir():
        print(f"error: {root} does not look like a phoenix-firestorm checkout")
        return 2

    here = Path(__file__).resolve().parent
    failures = 0

    for src_rel, dst_rel in NEW_FILES.items():
        src = here / src_rel
        dst = root / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        print(f"copied  {dst_rel}  ({src.stat().st_size} bytes)")

    for rel, old, new, marker in EDITS:
        path = root / rel
        content = path.read_text(encoding="utf-8")
        if marker in content:
            print(f"skip    {rel}  (already applied)")
            continue
        if old not in content:
            print(f"FAIL    {rel}  (anchor not found; checkout differs from pinned rev?)")
            failures += 1
            continue
        path.write_text(content.replace(old, new, 1), encoding="utf-8")
        print(f"patched {rel}")

    print()
    if failures:
        print(f"Finished with {failures} failure(s). Review the FAIL lines above.")
        return 1
    print("All changes applied. Next: follow BUILD.md to configure + compile.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
