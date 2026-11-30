/**
 * @file llstlimport.h
 * @brief Helpers for the OpenSim STL drag-and-drop import pipeline.
 *
 * $LicenseInfo:firstyear=2026&license=viewerlgpl$
 * Second Life Viewer Source Code
 * Copyright (C) 2026, <contributor name>
 *
 * This library is free software; you can redistribute it and/or
 * modify it under the terms of the GNU Lesser General Public
 * License as published by the Free Software Foundation;
 * version 2.1 of the License only.
 *
 * This library is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
 * Lesser General Public License for more details.
 *
 * You should have received a copy of the GNU Lesser General Public
 * License along with this library; if not, write to the Free Software
 * Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301  USA
 *
 * Linden Research, Inc., 945 Battery Street, San Francisco, CA  94111  USA
 * $/LicenseInfo$
 */

// <FS:STL> New Firestorm feature: OpenSim STL drag-and-drop import. See
// firestorm-stl-drop/README.md for design and build notes.

#ifndef LL_LLSTLIMPORT_H
#define LL_LLSTLIMPORT_H

#include <string>
#include <vector>

namespace LLSTLImport
{
    // True when path ends in ".stl", ".STL", or any other case variant.
    bool isSTLFile(const std::string& path);

    // True when the avatar's current region matches the configured
    // "STLImportRegion" setting (case-insensitive substring match). The import
    // is refused when this returns false, so a stray .stl drop outside the
    // target region is silently ignored.
    bool isInConfiguredRegion();

    // Fills executable + args to run the pipeline headlessly for the given
    // destination ("IAR" or "OAR"). Returns false when the pipeline path or
    // interpreter is not configured.
    bool buildCommandLine(const std::string& stl_path,
                          const std::string& dest,
                          std::string& executable,
                          std::vector<std::string>& args);
}

#endif // LL_LLSTLIMPORT_H
