// ========================================================================
// ARIADNE TRIGGER v2 - Animation, Chat, IM, Sound (FIXED)
// ========================================================================
// COMMANDS (channel 998):
//   !anim <name>    - Play animation from inventory
//   !stop           - Stop current animation  
//   !sound <name>   - Play sound from inventory
//   !say <text>     - Say on channel 0
//   !whisper <text> - Whisper
//   !shout <text>   - Shout
//   !im <msg>       - Send IM to yourself
//   !channel <n> <msg> - Send on channel N
//   !list           - List animations & sounds
//   !menu           - Show dialog menu
// ========================================================================

integer gChatChannel = 998;
integer gMenuChannel = -9100;  // Offset by -100 to avoid conflicts
integer gPermRequestHandle = 0;

string gCurrentAnim = "";
key gUserKey = NULL_KEY;
integer gPage = 0;

// ========================================================================
default
{
    state_entry()
    {
        llOwnerSay("=== TRIGGER v2 READY ===");
        llOwnerSay("Say '!998 help' for commands");
        openListeners();
    }
    
    touch_start(integer total)
    {
        gUserKey = llDetectedKey(0);
        gPage = 0;
        showMenu(gUserKey);
    }
    
    listen(integer ch, string name, key id, string msg)
    {
        if (ch == gMenuChannel) {
            handleMenu(id, msg);
        } else if (ch >= gMenuChannel + 1 && ch <= gMenuChannel + 5) {
            handleSubMenu(id, ch, msg);
        } else if (ch == gChatChannel) {
            handleCommand(msg, id);
        }
    }
    
    run_time_permissions(integer perm)
    {
        if (perm & PERMISSION_TRIGGER_ANIMATION) {
            llOwnerSay("Animation permission granted");
        }
    }
    
    on_rez(integer p) { llResetScript(); }
    
    changed(integer c)
    {
        if (c & CHANGED_INVENTORY) {
            llOwnerSay("Inventory changed - use !list");
        }
    }
}

// ========================================================================
// LISTENERS
// ========================================================================
openListeners()
{
    llListen(gChatChannel, "", NULL_KEY, "");
    llListen(gMenuChannel, "", NULL_KEY, "");
    integer i;
    for (i = 1; i <= 5; i++) {
        llListen(gMenuChannel + i, "", NULL_KEY, "");
    }
}

// ========================================================================
// MENU SYSTEM - v2 with proper button handling
// ========================================================================
showMenu(key user)
{
    list buttons = [
        "Play Anim", "Stop Anim", "Play Sound",
        "Say", "Shout", "IM",
        "Help", "List"
    ];
    llDialog(user, "TRIGGER v2\nSelect action:", buttons, gMenuChannel);
}

handleMenu(key user, string choice)
{
    gPage = 0;
    if (choice == "Play Anim") {
        showAnimMenu(user, 0);
    }
    else if (choice == "Stop Anim") {
        stopAnim(user);
    }
    else if (choice == "Play Sound") {
        showSoundMenu(user, 0);
    }
    else if (choice == "Say") {
        llTextBox(user, "Enter message to say:", gMenuChannel + 3);
    }
    else if (choice == "Shout") {
        llTextBox(user, "Enter message to shout:", gMenuChannel + 4);
    }
    else if (choice == "IM") {
        llTextBox(user, "Enter IM message:", gMenuChannel + 5);
    }
    else if (choice == "Help") {
        showHelp(user);
    }
    else if (choice == "List") {
        listAll(user);
    }
    // Handle pagination buttons
    else if (choice == "<< Prev") {
        gPage -= 1;
        showAnimMenu(user, gPage);
    }
    else if (choice == "Next >>") {
        gPage += 1;
        showAnimMenu(user, gPage);
    }
    else if (choice == "<< PrevS") {
        gPage -= 1;
        showSoundMenu(user, gPage);
    }
    else if (choice == "NextS >>") {
        gPage += 1;
        showSoundMenu(user, gPage);
    }
}

// ========================================================================
// PAGINATED ANIMATION MENU
// ========================================================================
showAnimMenu(key user, integer page)
{
    gPage = page;
    list anims = getInvByTypeSafe(INVENTORY_ANIMATION);
    integer total = llGetListLength(anims);
    
    if (total == 0) {
        llOwnerSay("No animations in inventory");
        return;
    }
    
    integer perPage = 9; // Leave room for Nav buttons
    integer start = page * perPage;
    integer end = start + perPage;
    if (end > total) end = total;
    
    list buttons = [];
    integer i;
    for (i = start; i < end; i++) {
        string name = llList2String(anims, i);
        if (name != "") buttons += [name];
    }
    
    // Add navigation buttons if needed
    if (page > 0) buttons += ["<< Prev"];
    if (end < total) buttons += ["Next >>"];
    
    if (llGetListLength(buttons) > 0) {
        string msg = "Animations (" + (string)(start + 1) + "-" + (string)end + " of " + (string)total + "):";
        llDialog(user, msg, buttons, gMenuChannel + 1);
    } else {
        llOwnerSay("No animations on this page");
    }
}

// ========================================================================
// PAGINATED SOUND MENU
// ========================================================================
showSoundMenu(key user, integer page)
{
    gPage = page;
    list sounds = getInvByTypeSafe(INVENTORY_SOUND);
    integer total = llGetListLength(sounds);
    
    if (total == 0) {
        llOwnerSay("No sounds in inventory");
        return;
    }
    
    integer perPage = 9;
    integer start = page * perPage;
    integer end = start + perPage;
    if (end > total) end = total;
    
    list buttons = [];
    integer i;
    for (i = start; i < end; i++) {
        string name = llList2String(sounds, i);
        if (name != "") buttons += [name];
    }
    
    if (page > 0) buttons += ["<< PrevS"];
    if (end < total) buttons += ["NextS >>"];
    
    if (llGetListLength(buttons) > 0) {
        string msg = "Sounds (" + (string)(start + 1) + "-" + (string)end + " of " + (string)total + "):";
        llDialog(user, msg, buttons, gMenuChannel + 2);
    } else {
        llOwnerSay("No sounds on this page");
    }
}

// ========================================================================
// SUB-MENU HANDLER
// ========================================================================
handleSubMenu(key user, integer ch, string msg)
{
    integer subChannel = ch - gMenuChannel;
    
    if (subChannel == 1) {
        playAnim(user, msg);
    }
    else if (subChannel == 2) {
        playSound(user, msg);
    }
    else if (subChannel == 3) {
        if (msg != "") llSay(0, msg);
    }
    else if (subChannel == 4) {
        if (msg != "") llShout(0, msg);
    }
    else if (subChannel == 5) {
        if (msg != "") {
            llInstantMessage(user, msg);
            llOwnerSay("IM sent: " + msg);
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
    
    if (cmd == "help" || cmd == "h") {
        showHelp(user);
    }
    else if (cmd == "menu" || cmd == "m") {
        gPage = 0;
        showMenu(user);
    }
    else if (cmd == "anim" || cmd == "a") {
        string animName = llList2String(args, 1);
        if (animName == "") {
            gPage = 0;
            showAnimMenu(user, 0);
        } else {
            playAnim(user, animName);
        }
    }
    else if (cmd == "stop" || cmd == "s") {
        stopAnim(user);
    }
    else if (cmd == "sound" || cmd == "snd") {
        string soundName = llList2String(args, 1);
        if (soundName == "") {
            gPage = 0;
            showSoundMenu(user, 0);
        } else {
            playSound(user, soundName);
        }
    }
    else if (cmd == "say") {
        string text = llGetSubString(msg, llSubStringIndex(msg, "say") + 4, -1);
        if (text != "") llSay(0, text);
    }
    else if (cmd == "whisper") {
        string text = llGetSubString(msg, llSubStringIndex(msg, "whisper") + 8, -1);
        if (text != "") llWhisper(0, text);
    }
    else if (cmd == "shout") {
        string text = llGetSubString(msg, llSubStringIndex(msg, "shout") + 6, -1);
        if (text != "") llShout(0, text);
    }
    else if (cmd == "im") {
        string text = llGetSubString(msg, llSubStringIndex(msg, "im") + 3, -1);
        if (text != "") {
            llInstantMessage(user, text);
            llOwnerSay("IM sent");
        }
    }
    else if (cmd == "channel" || cmd == "ch") {
        string chStr = llList2String(args, 1);
        integer channel = (integer)chStr;
        string text = llGetSubString(msg, llSubStringIndex(msg, chStr) + llStringLength(chStr), -1);
        if (channel != 0 && text != "") {
            llSay(channel, text);
            llOwnerSay("Sent on channel " + chStr);
        }
    }
    else if (cmd == "list" || cmd == "l") {
        listAll(user);
    }
    else if (cmd == "pos") {
        vector pos = llGetPos();
        llOwnerSay("Pos: " + (string)pos + " Region: " + llGetRegionName());
    }
    else {
        llOwnerSay("Unknown: " + cmd + " - !help for commands");
    }
}

// ========================================================================
// ANIMATION
// ========================================================================
playAnim(key user, string animName)
{
    gUserKey = user;
    llRequestPermissions(user, PERMISSION_TRIGGER_ANIMATION);
    
    string found = findInInventory(animName, INVENTORY_ANIMATION);
    if (found == "") {
        llOwnerSay("Animation not found: " + animName);
        return;
    }
    
    if (gCurrentAnim != "") {
        llStopAnimation(gCurrentAnim);
    }
    
    llStartAnimation(found);
    gCurrentAnim = found;
    llOwnerSay("Playing: " + found);
}

stopAnim(key user)
{
    if (gCurrentAnim != "") {
        llStopAnimation(gCurrentAnim);
        llOwnerSay("Stopped: " + gCurrentAnim);
        gCurrentAnim = "";
    } else {
        llOwnerSay("No animation playing");
    }
}

// ========================================================================
// SOUND
// ========================================================================
playSound(key user, string soundName)
{
    string found = findInInventory(soundName, INVENTORY_SOUND);
    if (found == "") {
        llOwnerSay("Sound not found: " + soundName);
        return;
    }
    
    llPlaySound(found, 1.0);
    llOwnerSay("Playing: " + found);
}

// ========================================================================
// HELP & LIST
// ========================================================================
showHelp(key user)
{
    llOwnerSay("=== TRIGGER v2 HELP ===");
    llOwnerSay("!anim <name> - Play animation");
    llOwnerSay("!stop - Stop animation");
    llOwnerSay("!sound <name> - Play sound");
    llOwnerSay("!say <text> - Say on ch 0");
    llOwnerSay("!whisper <text> - Whisper");
    llOwnerSay("!shout <text> - Shout");
    llOwnerSay("!im <msg> - Send IM");
    llOwnerSay("!channel <n> <msg> - Channel N");
    llOwnerSay("!list - List inventory");
    llOwnerSay("!menu - Dialog menu");
    llOwnerSay("Touch for quick menu");
}

listAll(key user)
{
    list anims = getInvByTypeSafe(INVENTORY_ANIMATION);
    list sounds = getInvByTypeSafe(INVENTORY_SOUND);
    
    llOwnerSay("=== INVENTORY ===");
    llOwnerSay("Animations (" + (string)llGetListLength(anims) + "):");
    integer i;
    for (i = 0; i < llGetListLength(anims); i++) {
        llOwnerSay("  " + llList2String(anims, i));
    }
    llOwnerSay("Sounds (" + (string)llGetListLength(sounds) + "):");
    for (i = 0; i < llGetListLength(sounds); i++) {
        llOwnerSay("  " + llList2String(sounds, i));
    }
}

// ========================================================================
// UTILITIES - Safe versions that filter empty names
// ========================================================================
// Returns inventory items of given type, filtering out blank names
list getInvByTypeSafe(integer type)
{
    list result = [];
    integer count = llGetInventoryNumber(type);
    integer i;
    for (i = 0; i < count; i++) {
        string name = llGetInventoryName(type, i);
        if (name != "") {
            result += [name];
        }
    }
    return result;
}

string findInInventory(string name, integer type)
{
    string lowerTarget = llToLower(name);
    integer count = llGetInventoryNumber(type);
    integer i;
    for (i = 0; i < count; i++) {
        string invName = llGetInventoryName(type, i);
        if (llToLower(invName) == lowerTarget) {
            return invName;
        }
    }
    return "";
}