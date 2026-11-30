/**
 * @file llfloaterstlimport.h
 * @brief Floater that drives the OpenSim STL drag-and-drop import pipeline.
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

#ifndef LL_LLFLOATERSTLIMPORT_H
#define LL_LLFLOATERSTLIMPORT_H

#include "llfloater.h"
#include "llprocess.h"

#include <string>

class LLButton;
class LLTextBox;

class LLFloaterSTLImport : public LLFloater
{
public:
    // Opens (or replaces) the import floater for the given dropped .stl path.
    static void show(const std::string& stl_path);

protected:
    LLFloaterSTLImport(const std::string& stl_path);

    void draw() override;
    void onOpen(const LLSD& key) override;
    void onClose(bool app_quitting) override;

private:
    void buildUI();
    void startImport(const std::string& dest);
    void appendLog(const std::string& line);
    void drain(LLProcess::FILESLOT slot);
    void setImportButtonsEnabled(bool enabled);
    std::string pathLeaf(const std::string& path) const;

    void onInventory();
    void onWorld();
    void onCancel();

    std::string     mSTLPath;
    LLProcessPtr    mProcess;
    std::string     mLog;
    bool            mImportDone;

    LLTextBox*      mStatusText;
    LLButton*       mInventoryBtn;
    LLButton*       mWorldBtn;
    LLButton*       mCancelBtn;
};

#endif // LL_LLFLOATERSTLIMPORT_H
