// ========================================================================
// ARIADNE RLV CONTROLLER v1 - Restrained Love API restrictions
// ========================================================================
// OpenSim RLV (Restrained Love) restriction system.
//
// COMMANDS (channel 995):
//   !rlv <command>           - Send RLV command
//   !rlvblock <type>         - Block action (anim, obj, chat, etc.)
//   !rlvunblock <type>       - Remove restriction
//   !rlvstatus               - Show RLV restrictions active
//   !rlvclear                - Clear all restrictions
//
// RLV RESTRICTION TYPES:
//   anim     - Block animations
//   obj      - Block object interactions
//   chat     - Block chat channels
//   interact - Block interactions
//   touch    - Block touching
//   stand    - Force sit
//   eject    - Eject from objects
//   unsit    - Prevent standing
//
// NOTE: Requires RLV-enabled viewer and RLV module in OpenSim.
// ========================================================================

integer gChatChannel = 995;
integer gMenuChannel = -8995;

integer gRLVEnabled = FALSE;
list gActiveRestrictions = [];

string gRLV_CHANNEL = "~62";  // RLV uses channel 62 for commands

// ========================================================================
default
{
    state_entry()
    {
        llOwnerSay("=== RLV CONTROLLER v1 ===");
        llOwnerSay("RLV restrictions require viewer support");
        llOwnerSay("Say '!995 help' for commands");
        llListen(gChatChannel, "", NULL_KEY, "");
        llListen(gMenuChannel, "", NULL_KEY, "");
    }
    
    touch_start(integer total)
    {
        key user = llDetectedKey(0);
        showMenu(user);
    }
    
    listen(integer ch, string name, key id, string msg)
    {
        if (ch == gMenuChannel) {
            handleMenu(id, msg);
        } else if (ch == gChatChannel) {
            handleCommand(msg, id);
        }
    }
    
    on_rez(integer p) { llResetScript(); }
}

// ========================================================================
// RLV FUNCTIONS (OpenSim extended LSL)
// ========================================================================

// RLV commands typically sent to @channel=62
// Format: @command=value

sendRLVCommand(key avatar, string command)
{
    // Send RLV command on channel 62
    // Note: Requires RLV-enabled viewer
    llSay((integer)gRLV_CHANNEL, "@" + command);
    
    // Alternative: Use llRegionSayTo for specific avatar
    // llRegionSayTo(avatar, (integer)gRLV_CHANNEL, "@" + command);
}

// Block animation on avatar
rlvBlockAnim(key avatar)
{
    // @detach=n - prevent removing attachments (n=y to block, n=n to allow)
    // @stand=n - force sitting
    // @sittp=n - prevent teleport while sitting
    string cmd = "detach=n";
    llSay((integer)gRLV_CHANNEL, "@" + cmd + "=" + (key)avatar);
    gActiveRestrictions += ["detach"];
    llOwnerSay("RLV: Blocked detach for " + (string)avatar);
}

// Block all animations for avatar
rlvBlockAnimAll(key avatar)
{
    string cmd = "sanitize:n";
    llSay((integer)gRLV_CHANNEL, "@" + cmd + "=" + (key)avatar);
    gActiveRestrictions += ["sanitize"];
}

// Unblock animation
rlvUnblockAnim(key avatar)
{
    string cmd = "detach=y";
    llSay((integer)gRLV_CHANNEL, "@" + cmd + "=" + (key)avatar);
    gActiveRestrictions = llDeleteSubList(gActiveRestrictions, 
        llListFindList(gActiveRestrictions, ["detach"]), 0);
}

// Restrict chat to channel
rlvRestrictChat(key avatar, integer channel)
{
    // @sendchannel:<channel>=n - prevent sending to channel
    string cmd = "sendchannel:" + (string)channel + "=n";
    llSay((integer)gRLV_CHANNEL, "@" + cmd + "=" + (string)avatar);
    gActiveRestrictions += ["chat_restrict_" + channel];
}

// Allow chat
rlvAllowChat(key avatar, integer channel)
{
    string cmd = "sendchannel:" + (string)channel + "=y";
    llSay((integer)gRLV_CHANNEL, "@" + cmd + "=" + (string)avatar);
}

// Block touching
rlvBlockTouch(key avatar)
{
    string cmd = "touch=n";
    llSay((integer)gRLV_CHANNEL, "@" + cmd + "=" + (string)avatar);
    gActiveRestrictions += ["touch"];
}

// Block object rez
rlvBlockRez(key avatar)
{
    string cmd = "rez=n";
    llSay((integer)gRLV_CHANNEL, "@" + cmd + "=" + (string)avatar);
    gActiveRestrictions += ["rez"];
}

// Force sit
rlvForceSit(key avatar, key target)
{
    // @sit:n - force sitting on object
    string cmd = "sit:" + (string)target + "=n";
    llSay((integer)gRLV_CHANNEL, "@" + cmd + "=" + (string)avatar);
    gActiveRestrictions += ["forced_sit"];
}

// ========================================================================
// MENU
// ========================================================================
showMenu(key user)
{
    list buttons = [
        "Block Anim", "Block Touch", "Block Rez",
        "Restrict Chat", "Force Sit", "[None]",
        "[Status]", "[Clear]"
    ];
    llDialog(user, "RLV CONTROLLER v1\nSelect restriction:", buttons, gMenuChannel);
}

handleMenu(key user, string choice)
{
    if (choice == "[Status]") {
        showRLVStatus(user);
    }
    else if (choice == "[Clear]") {
        clearAllRestrictions(user);
    }
    else if (choice == "Block Anim") {
        rlvBlockAnim(user);
        llOwnerSay("Applied: Block Anim");
    }
    else if (choice == "Block Touch") {
        rlvBlockTouch(user);
        llOwnerSay("Applied: Block Touch");
    }
    else if (choice == "Block Rez") {
        rlvBlockRez(user);
        llOwnerSay("Applied: Block Rez");
    }
    else if (choice == "Restrict Chat") {
        llTextBox(user, "Enter channel to restrict (e.g. 5):", gMenuChannel + 1);
    }
    else if (choice == "Force Sit") {
        // Check if there's a nearby surface to sit on
        // Use llSitOnTarget after finding an object, skip sensor for now
        llOwnerSay("Force Sit: Walk to an object and sit on it");
    }
}

handleSubMenu(key user, integer channel, string msg)
{
    integer subChannel = channel - gMenuChannel;
    if (subChannel == 1) {
        integer ch = (integer)msg;
        if (ch != 0) {
            rlvRestrictChat(user, ch);
            llOwnerSay("Restricted channel " + (string)ch);
        }
    }
}

// ========================================================================
// CHAT COMMANDS
// ========================================================================
handleCommand(string msg, key user)
{
    list args = llParseString2List(msg, [" "], []);
    string cmd = llList2String(args, 0);
    
    if (llGetSubString(cmd, 0, 0) == "!") {
        cmd = llGetSubString(cmd, 1, -1);
    }
    
    if (cmd == "rlv" || cmd == "r") {
        string rlvCmd = llGetSubString(msg, llSubStringIndex(msg, "rlv") + 4, -1);
        if (rlvCmd != "") {
            sendRLVCommand(user, rlvCmd);
            llOwnerSay("Sent RLV: @" + rlvCmd);
        }
    }
    else if (cmd == "rlvblock" || cmd == "block") {
        string blockType = llList2String(args, 1);
        if (blockType == "anim") rlvBlockAnim(user);
        else if (blockType == "touch") rlvBlockTouch(user);
        else if (blockType == "rez") rlvBlockRez(user);
        else if (blockType == "all") rlvBlockAnimAll(user);
        else llOwnerSay("Block types: anim, touch, rez, all");
    }
    else if (cmd == "rlvunblock" || cmd == "unblock") {
        string blockType = llList2String(args, 1);
        if (blockType == "anim") rlvUnblockAnim(user);
        else llOwnerSay("Unblock types: anim");
    }
    else if (cmd == "rlvstatus" || cmd == "status") {
        showRLVStatus(user);
    }
    else if (cmd == "rlvclear" || cmd == "clear") {
        clearAllRestrictions(user);
    }
    else if (cmd == "help" || cmd == "h") {
        showHelp(user);
    }
    else if (cmd == "menu") {
        showMenu(user);
    }
    else {
        llOwnerSay("Unknown: " + cmd + " - !help for commands");
    }
}

// ========================================================================
// STATUS & HELP
// ========================================================================
showRLVStatus(key user)
{
    llOwnerSay("=== RLV STATUS ===");
    llOwnerSay("RLV Channel: " + gRLV_CHANNEL);
    llOwnerSay("Active restrictions: " + (string)llGetListLength(gActiveRestrictions));
    if (llGetListLength(gActiveRestrictions) > 0) {
        llOwnerSay("Types: " + llList2CSV(gActiveRestrictions));
    }
    llOwnerSay("Note: RLV requires viewer support");
}

clearAllRestrictions(key user)
{
    // Send clear commands for each restriction type
    sendRLVCommand(user, "clear");
    gActiveRestrictions = [];
    llOwnerSay("Cleared all RLV restrictions");
}

showHelp(key user)
{
    llOwnerSay("=== RLV HELP ===");
    llOwnerSay("!rlv <cmd> - Send RLV command");
    llOwnerSay("!rlvblock <type> - Block action");
    llOwnerSay("!rlvunblock <type> - Remove block");
    llOwnerSay("!rlvstatus - Show status");
    llOwnerSay("!rlvclear - Clear all");
    llOwnerSay("Types: anim, touch, rez, all");
    llOwnerSay("Touch for menu");
}

// ========================================================================
// SENSOR (for force sit)
// ========================================================================
sensor(integer total)
{
    if (total > 0) {
        key target = llDetectedKey(0);
        string targetName = llDetectedName(0);
        // Check if we have a target from menu
        rlvForceSit(llGetOwner(), target);
        llOwnerSay("Force sit on: " + targetName);
    }
}

no_sensor()
{
    llOwnerSay("No objects nearby to sit on");
}

// ========================================================================
// UTILITIES
// ========================================================================
string getRestrictionList()
{
    if (llGetListLength(gActiveRestrictions) == 0) {
        return "None";
    }
    return llList2CSV(gActiveRestrictions);
}