/**
 * @file llfloaterstlimport.cpp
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

#include "llviewerprecompiledheaders.h"
#include "llfloaterstlimport.h"

#include "llbutton.h"        // LLButton
#include "llstlimport.h"     // LLSTLImport
#include "lltextbox.h"       // LLTextBox
#include "lluictrlfactory.h" // LLUICtrlFactory

namespace
{
    // Keep the accumulated status log bounded so a runaway pipeline cannot
    // balloon the text box.
    const size_t MAX_LOG_CHARS = 2000;
}

static LLFloaterSTLImport* sInstance = nullptr;

LLFloaterSTLImport::LLFloaterSTLImport(const std::string& stl_path)
:   LLFloater(LLSD()),
    mSTLPath(stl_path),
    mProcess(),
    mImportDone(false),
    mStatusText(nullptr),
    mInventoryBtn(nullptr),
    mWorldBtn(nullptr),
    mCancelBtn(nullptr)
{
    setTitle("STL Import");
    reshape(460, 210);
    buildUI();
}

void LLFloaterSTLImport::onOpen(const LLSD& key)
{
    LLFloater::onOpen(key);
    center();
    appendLog("Drop target ready: " + pathLeaf(mSTLPath));
}

void LLFloaterSTLImport::onClose(bool app_quitting)
{
    if (mProcess)
    {
        // Destroying the LLProcess kills the child (autokill defaults to true).
        mProcess.reset();
    }
    if (sInstance == this)
    {
        sInstance = nullptr;
    }
}

void LLFloaterSTLImport::buildUI()
{
    const S32 margin = 12;

    LLTextBox::Params status_p;
    status_p.name = "status";
    status_p.rect = LLRect(margin, 176, 448, 50);
    mStatusText = LLUICtrlFactory::create<LLTextBox>(status_p);
    mStatusText->setText(LLStringExplicit("Loading..."));
    addChild(mStatusText);

    LLButton::Params inv_p;
    inv_p.name = "inventory";
    inv_p.label = std::string("Inventory (IAR)");
    inv_p.rect = LLRect(margin, 40, 152, 10);
    mInventoryBtn = LLUICtrlFactory::create<LLButton>(inv_p);
    mInventoryBtn->setCommitCallback([this](LLUICtrl*, const LLSD&) { onInventory(); });
    addChild(mInventoryBtn);

    LLButton::Params world_p;
    world_p.name = "world";
    world_p.label = std::string("World (OAR)");
    world_p.rect = LLRect(164, 40, 304, 10);
    mWorldBtn = LLUICtrlFactory::create<LLButton>(world_p);
    mWorldBtn->setCommitCallback([this](LLUICtrl*, const LLSD&) { onWorld(); });
    addChild(mWorldBtn);

    LLButton::Params cancel_p;
    cancel_p.name = "cancel";
    cancel_p.label = std::string("Cancel");
    cancel_p.rect = LLRect(316, 40, 448, 10);
    mCancelBtn = LLUICtrlFactory::create<LLButton>(cancel_p);
    mCancelBtn->setCommitCallback([this](LLUICtrl*, const LLSD&) { onCancel(); });
    addChild(mCancelBtn);
}

void LLFloaterSTLImport::draw()
{
    LLFloater::draw();

    if (!mProcess || mImportDone)
    {
        return;
    }

    drain(LLProcess::STDOUT);
    drain(LLProcess::STDERR);

    if (!mProcess->isRunning())
    {
        // Drain any partial final line before we report completion.
        drain(LLProcess::STDOUT);
        drain(LLProcess::STDERR);

        appendLog("Done. " + mProcess->getStatusString());
        mImportDone = true;
        setImportButtonsEnabled(false);
        if (mCancelBtn)
        {
            mCancelBtn->setLabel("Close");
        }
    }
}

void LLFloaterSTLImport::drain(LLProcess::FILESLOT slot)
{
    LLProcess::ReadPipe* pipe = mProcess->getOptReadPipe(slot);
    if (!pipe)
    {
        return;
    }

    for (int i = 0; i < 64; ++i)
    {
        const std::string line = pipe->getline();
        if (line.empty())
        {
            break; // no more complete lines buffered
        }
        appendLog(line);
    }
}

void LLFloaterSTLImport::startImport(const std::string& dest)
{
    if (mProcess)
    {
        return; // already running
    }

    std::string executable;
    std::vector<std::string> args;
    if (!LLSTLImport::buildCommandLine(mSTLPath, dest, executable, args))
    {
        appendLog("Error: set STLImportPython and STLImportPipelinePath in Debug Settings.");
        return;
    }

    LLProcess::Params params;
    params.executable = executable;
    for (const std::string& arg : args)
    {
        params.args.add(arg);
    }
    // stdin inherits; stdout and stderr are captured so we can display progress.
    params.files.add(LLProcess::FileParam());
    params.files.add(LLProcess::FileParam().type("pipe"));
    params.files.add(LLProcess::FileParam().type("pipe"));

    mProcess = LLProcess::create(params);
    if (!mProcess)
    {
        appendLog("Error: could not start " + executable);
        return;
    }

    appendLog("Started " + dest + " import: " + pathLeaf(mSTLPath));
    setImportButtonsEnabled(false);
}

void LLFloaterSTLImport::appendLog(const std::string& line)
{
    if (!line.empty())
    {
        mLog += line;
        mLog += "\n";
        if (mLog.size() > MAX_LOG_CHARS)
        {
            mLog = mLog.substr(mLog.size() - MAX_LOG_CHARS);
        }
    }
    if (mStatusText)
    {
        mStatusText->setText(mLog);
    }
}

void LLFloaterSTLImport::setImportButtonsEnabled(bool enabled)
{
    if (mInventoryBtn) { mInventoryBtn->setEnabled(enabled); }
    if (mWorldBtn) { mWorldBtn->setEnabled(enabled); }
}

std::string LLFloaterSTLImport::pathLeaf(const std::string& path) const
{
    const std::string::size_type slash = path.find_last_of("/\\");
    return (slash == std::string::npos) ? path : path.substr(slash + 1);
}

void LLFloaterSTLImport::onInventory()
{
    startImport("IAR");
}

void LLFloaterSTLImport::onWorld()
{
    startImport("OAR");
}

void LLFloaterSTLImport::onCancel()
{
    // Closing tears down any running child via onClose() -> mProcess.reset().
    closeFloater();
}

void LLFloaterSTLImport::show(const std::string& stl_path)
{
    if (sInstance)
    {
        sInstance->closeFloater();
        sInstance = nullptr;
    }
    sInstance = new LLFloaterSTLImport(stl_path);
    sInstance->openFloater(LLSD());
}
