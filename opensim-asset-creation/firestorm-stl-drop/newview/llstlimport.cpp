/**
 * @file llstlimport.cpp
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

#include "llviewerprecompiledheaders.h"
#include "llstlimport.h"

#include "llagent.h"          // gAgent
#include "llviewercontrol.h"  // gSavedSettings
#include "llviewerregion.h"   // LLViewerRegion::getName

#include <algorithm>
#include <cctype>

namespace
{
    std::string toLower(std::string s)
    {
        std::transform(s.begin(), s.end(), s.begin(),
                       [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        return s;
    }
}

namespace LLSTLImport
{
    bool isSTLFile(const std::string& path)
    {
        // Case-insensitive suffix match: accepts *.stl, *.STL, *.Stl, ...
        if (path.size() < 4)
        {
            return false;
        }
        return toLower(path.substr(path.size() - 4)) == ".stl";
    }

    bool isInConfiguredRegion()
    {
        LLViewerRegion* region = gAgent.getRegion();
        if (!region)
        {
            return false;
        }

        const std::string want = toLower(gSavedSettings.getString("STLImportRegion"));
        const std::string have = toLower(region->getName());

        // Substring match mirrors stl_drop_import.py's region_ok(): the
        // configured token must appear inside the live region name. Defaults to
        // "ariadne" so it matches any "... Ariadne ..." region regardless of
        // word order (Test Ariadne Region, Ariadne Test Region, ...).
        return !want.empty() && have.find(want) != std::string::npos;
    }

    bool buildCommandLine(const std::string& stl_path,
                          const std::string& dest,
                          std::string& executable,
                          std::vector<std::string>& args)
    {
        executable = gSavedSettings.getString("STLImportPython");
        const std::string pipeline = gSavedSettings.getString("STLImportPipelinePath");
        if (executable.empty() || pipeline.empty())
        {
            return false;
        }

        // Headless invocation (mirrors "python3 stl_drop_import.py <stl>
        // --dest {IAR,OAR} --region <region>"): --dest forces the script's
        // non-GUI path, so it runs to completion without ever opening tkinter.
        args.clear();
        args.push_back(pipeline);
        args.push_back(stl_path);
        args.push_back("--dest");
        args.push_back(dest);
        args.push_back("--region");
        args.push_back(gSavedSettings.getString("STLImportRegion"));

        return true;
    }
}
