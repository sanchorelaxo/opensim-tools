// ========================================================================
// ARIADNE REZZER v3 - FIXED for OpenSim YEngine
// ========================================================================
// Rez objects from inventory with dialog menu and chat commands.
//
// COMMANDS (channel 999):
//   !list            - List templates in inventory
//   !rez <name>      - Rez object from inventory
//   !color <r,g,b>   - Set default color (e.g. 1,0.5,0)
//   !scale <n>       - Set scale multiplier
//   !offset <x,y,z> - Set rez offset
//   !status          - Show current settings
//   !menu            - Show dialog menu
//
// SETUP: Add objects to prim inventory, name them as templates.
// ========================================================================

integer gChatChannel = 999;
integer gMenuChannel = -8999;

vector gDefaultColor = <0.55, 0.27, 0.07>;
float  gDefaultScale = 1.0;
vector gOffset = <0.0, 0.0, 2.0>;

list gRezzedObjects = [];

// ========================================================================
default
{
    state_entry()
    {
        llOwnerSay("=== REZZER v3 READY ===");
        llOwnerSay("Chat channel: " + (string)gChatChannel);
        llOwnerSay("Touch for menu, or say '!" + (string)gChatChannel + " list'");
        llListen(gChatChannel, "", NULL_KEY, "");
        llListen(gMenuChannel, "", NULL_KEY, "");
    }
    
    touch_start(integer num_detected)
    {
        key user = llDetectedKey(0);
        list templates = getInventoryTemplates();
        
        if (llGetListLength(templates) == 0) {
            llDialog(user, "No templates found!\nAdd objects to rezzer inventory.", ["[OK]"], gMenuChannel);
            return;
        }
        
        // Limit to 12 buttons (llDialog max per page)
        integer count = llGetListLength(templates);
        if (count > 12) count = 12;
        
        list dialog_items = [];
        integer i;
        for (i = 0; i < count; i++) {
            dialog_items += [llList2String(templates, i)];
        }
        dialog_items += ["[Status]", "[Help]"];
        
        llDialog(user, "REZZER v3\nSelect object to rez:", dialog_items, gMenuChannel);
    }
    
    listen(integer channel, string name, key id, string msg)
    {
        if (channel == gMenuChannel) {
            handleDialog(id, msg);
        } else if (channel == gChatChannel) {
            handleChatCommand(msg, id);
        }
    }
    
    object_rez(key rezobj)
    {
        gRezzedObjects += [rezobj];
        llWhisper(0, "Rezzed: " + (string)rezobj);
    }
    
    on_rez(integer param) { llResetScript(); }
    
    changed(integer change)
    {
        if (change & CHANGED_INVENTORY) {
            llOwnerSay("Inventory changed. Use !list to see templates.");
        }
    }
}

// ============================================================================
// Dialog Handler
// ============================================================================
handleDialog(key user, string choice)
{
    if (choice == "[OK]" || choice == "" || choice == "──────────") {
        return;
    } else if (choice == "[Status]") {
        showStatus(user);
    } else if (choice == "[Help]") {
        showHelp(user);
    } else {
        rezTemplate(choice, user);
    }
}

// ============================================================================
// Chat Command Handler
// ============================================================================
handleChatCommand(string msg, key user)
{
    list args = llParseString2List(msg, [" "], []);
    string cmd = llList2String(args, 0);
    
    if (llGetSubString(cmd, 0, 0) == "!") {
        cmd = llGetSubString(cmd, 1, -1);
    }
    
    if (cmd == "help" || cmd == "h") { showHelp(user); }
    else if (cmd == "list" || cmd == "l") { listTemplates(user); }
    else if (cmd == "status" || cmd == "s") { showStatus(user); }
    else if (cmd == "rez" || cmd == "r") {
        string template = llList2String(args, 1);
        if (template != "") { rezTemplate(template, user); }
        else { llOwnerSay("Usage: !rez <name>"); }
    }
    else if (cmd == "color" || cmd == "c") {
        parseAndSetColor(llList2String(args, 1), user);
    }
    else if (cmd == "scale" || cmd == "sc") {
        string scaleArg = llList2String(args, 1);
        if (scaleArg != "") {
            gDefaultScale = (float)scaleArg;
            llOwnerSay("Scale: " + fvf(gDefaultScale));
        }
    }
    else if (cmd == "offset" || cmd == "o") {
        string offsetArg = llList2String(args, 1);
        if (offsetArg != "") {
            gOffset = (vector)offsetArg;
            llOwnerSay("Offset: " + fv(gOffset));
        }
    }
    else if (cmd == "clear") {
        llOwnerSay("Cleared " + (string)llGetListLength(gRezzedObjects) + " items.");
        gRezzedObjects = [];
    }
    else if (cmd == "pos") {
        llOwnerSay("Position: " + fv(llGetPos()));
    }
    else {
        rezTemplate(cmd, user);
    }
}

// ============================================================================
// Rez a Template
// ============================================================================
rezTemplate(string templateName, key user)
{
    integer count = llGetInventoryNumber(INVENTORY_OBJECT);
    integer foundIndex = -1;
    string actualName = "";
    integer i;
    
    for (i = 0; i < count; i++) {
        string invName = llGetInventoryName(INVENTORY_OBJECT, i);
        if (invName == templateName) {
            foundIndex = i;
            actualName = invName;
            i = count;  // Exit loop (no break in OpenSim LSL)
        }
    }
    
    if (foundIndex < 0) {
        string lowerTarget = llToLower(templateName);
        for (i = 0; i < count; i++) {
            string invName = llGetInventoryName(INVENTORY_OBJECT, i);
        if (llToLower(invName) == lowerTarget) {
                foundIndex = i;
                actualName = invName;
                i = count;  // Exit loop
            }
        }
    }
    
    if (foundIndex < 0) {
        llOwnerSay("Template not found: " + templateName);
        return;
    }
    
    vector rezPos = llGetPos() + gOffset;
    llRezObject(actualName, rezPos, ZERO_VECTOR, ZERO_ROTATION, 0);
    llOwnerSay("Rezzing '" + actualName + "'");
}

// ============================================================================
// Status / Help / List
// ============================================================================
showStatus(key user)
{
    integer count = llGetInventoryNumber(INVENTORY_OBJECT);
    llOwnerSay("=== STATUS ===");
    llOwnerSay("Templates: " + (string)count);
    llOwnerSay("Rezzed: " + (string)llGetListLength(gRezzedObjects));
    llOwnerSay("Color: " + fv(gDefaultColor));
    llOwnerSay("Scale: " + fvf(gDefaultScale));
    llOwnerSay("Offset: " + fv(gOffset));
}

showHelp(key user)
{
    llOwnerSay("=== HELP ===");
    llOwnerSay("Touch: Dialog menu");
    llOwnerSay("Channel " + (string)gChatChannel + ":");
    llOwnerSay("!help, !list, !rez <name>");
    llOwnerSay("!color <r,g,b>, !scale <n>");
    llOwnerSay("!offset <x,y,z>, !status");
}

listTemplates(key user)
{
    integer count = llGetInventoryNumber(INVENTORY_OBJECT);
    if (count == 0) { llOwnerSay("No templates!"); return; }
    llOwnerSay("=== TEMPLATES ===");
    integer i;
    for (i = 0; i < count; i++) {
        llOwnerSay((string)(i+1) + ". " + llGetInventoryName(INVENTORY_OBJECT, i));
    }
}

// ============================================================================
// Utilities
// ============================================================================
list getInventoryTemplates()
{
    list result = [];
    integer count = llGetInventoryNumber(INVENTORY_OBJECT);
    integer i;
    for (i = 0; i < count; i++) {
        string name = llGetInventoryName(INVENTORY_OBJECT, i);
        if (name != "" && name != "rezzer-v3-fixed" && name != "rezzer-v3" && name != "rezzer-v2" && name != "rezzer-master") {
            result += [name];
        }
    }
    return result;
}

parseAndSetColor(string colorStr, key user)
{
    if (colorStr == "") {
        llOwnerSay("Usage: !color <r,g,b> (e.g. 1,0.5,0)");
        return;
    }
    list parts = llParseString2List(colorStr, [",", "<", ">", " "], []);
    if (llGetListLength(parts) >= 3) {
        float r = (float)llList2String(parts, 0);
        float g = (float)llList2String(parts, 1);
        float b = (float)llList2String(parts, 2);
        // Manual clamp (no llClamp in OpenSim)
        if (r < 0.0) r = 0.0; if (r > 1.0) r = 1.0;
        if (g < 0.0) g = 0.0; if (g > 1.0) g = 1.0;
        if (b < 0.0) b = 0.0; if (b > 1.0) b = 1.0;
        gDefaultColor = <r, g, b>;
        llOwnerSay("Color: " + fv(gDefaultColor));
    }
}

string fv(vector v) {
    return "<" + fvf(v.x) + "," + fvf(v.y) + "," + fvf(v.z) + ">";
}

string fvf(float f) {
    integer tmp = (integer)(f * 100.0);
    return (string)((float)tmp / 100.0);
}