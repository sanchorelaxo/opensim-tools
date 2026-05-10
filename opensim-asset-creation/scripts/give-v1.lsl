// ========================================================================
// ARIADNE GIVE SYSTEM v1 - Give objects, landmarks, notecards, textures
// ========================================================================
// Give inventory items to nearby avatars.
//
// COMMANDS (channel 996):
//   !give <item> [target]   - Give item to user or named avatar
//   !giveall <item>         - Give item to all nearby avatars
//   !gift <msg>             - Give a 'gift' notecard with message
//   !landmark [name]        - Create & give landmark
//   !notecard <text>        - Create & give notecard with text
//   !texture <name>         - Give texture from inventory
//   !list                   - List giveable items
//   !menu                   - Show dialog menu
//
// GIVEABLE TYPES:
//   Objects, Landmarks, Notecards, Textures, Animations, Sounds
// ========================================================================

integer gChatChannel = 996;
integer gMenuChannel = -8996;

list gRecentGivers = [];  // Track who got items (prevent spam)

// ========================================================================
default
{
    state_entry()
    {
        llOwnerSay("=== GIVE v1 READY ===");
        llOwnerSay("Say '!996 list' to see items");
        llOwnerSay("Say '!996 give <item> [name]' to give");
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
    
    sensor(integer total)
    {
        // Handle !giveall with nearby avatars
        if (llGetListLength(gRecentGivers) > 0) {
            string itemName = llList2String(gRecentGivers, 0);
            key requester = llList2Key(gRecentGivers, 1);
            integer i;
            for (i = 0; i < total; i++) {
                key target = llDetectedKey(i);
                if (target != requester) {
                    giveItem(itemName, target);
                }
            }
            llOwnerSay("Gave '" + itemName + "' to " + (string)total + " avatars");
            gRecentGivers = [];
        }
    }
    
    no_sensor()
    {
        if (llGetListLength(gRecentGivers) > 0) {
            llOwnerSay("No other avatars nearby");
            gRecentGivers = [];
        }
    }
    
    on_rez(integer p) { llResetScript(); }
}

// ========================================================================
// MENU
// ========================================================================
showMenu(key user)
{
    list items = getGiveableList();
    if (llGetListLength(items) == 0) {
        llDialog(user, "GIVE v1\nNo items in inventory.\nAdd objects, notecards, textures.", ["[OK]"], gMenuChannel);
        return;
    }
    
    list buttons = llList2List(items, 0, 8);
    llDialog(user, "GIVE v1\nSelect item to give:", buttons, gMenuChannel);
}

handleMenu(key user, string choice)
{
    if (choice == "[OK]" || choice == "") return;
    
    if (choice == "[Give All]") {
        list items = getGiveableList();
        if (llGetListLength(items) > 0) {
            llDialog(user, "Select item to give all:", getGiveableList(), gMenuChannel + 1);
        }
        return;
    }
    
    // Handle item selection
    giveItem(choice, user);
}

// ========================================================================
// COMMANDS
// ========================================================================
handleCommand(string msg, key user)
{
    list args = llParseString2List(msg, [" "], []);
    string cmd = llList2String(args, 0);
    
    if (llGetSubString(cmd, 0, 0) == "!") {
        cmd = llGetSubString(cmd, 1, -1);
    }
    
    if (cmd == "help" || cmd == "h") {
        llOwnerSay("=== GIVE v1 HELP ===");
        llOwnerSay("!give <item> - Give item to yourself");
        llOwnerSay("!give <item> <name> - Give to avatar");
        llOwnerSay("!giveall <item> - Give to all nearby");
        llOwnerSay("!gift <msg> - Send gift notecard");
        llOwnerSay("!landmark [region] - Give landmark");
        llOwnerSay("!notecard <text> - Give notecard");
        llOwnerSay("!texture <name> - Give texture");
        llOwnerSay("!list - List giveable items");
        llOwnerSay("!menu - Show dialog menu");
    }
    else if (cmd == "list" || cmd == "l") {
        listAll(user);
    }
    else if (cmd == "menu" || cmd == "m") {
        showMenu(user);
    }
    else if (cmd == "give") {
        string itemName = llList2String(args, 1);
        if (itemName == "") {
            llOwnerSay("Usage: !give <itemname>");
            return;
        }
        
        string targetName = llList2String(args, 2);
        if (targetName == "") {
            // Give to self
            giveItem(itemName, user);
        } else {
            // Find target avatar
            key target = findAvatar(targetName);
            if (target != NULL_KEY) {
                giveItem(itemName, target);
            } else {
                llOwnerSay("Avatar not found: " + targetName);
            }
        }
    }
    else if (cmd == "giveall") {
        string itemName = llList2String(args, 1);
        if (itemName == "") {
            llOwnerSay("Usage: !giveall <itemname>");
            return;
        }
        llOwnerSay("Scanning for nearby avatars...");
        gRecentGivers = [itemName, user];
        llSensor("", "", AGENT, 96, PI);
    }
    else if (cmd == "gift") {
        string giftMsg = llGetSubString(msg, llSubStringIndex(msg, "gift") + 5, -1);
        if (giftMsg != "") {
            createAndGiveNotecard(user, "Gift from Ariadne", giftMsg);
        }
    }
    else if (cmd == "landmark") {
        string region = llList2String(args, 1);
        if (region == "") region = llGetRegionName();
        giveLandmark(user, region);
    }
    else if (cmd == "notecard") {
        string text = llGetSubString(msg, llSubStringIndex(msg, "notecard") + 9, -1);
        if (text != "") {
            createAndGiveNotecard(user, "Notecard", text);
        }
    }
    else if (cmd == "texture") {
        string texName = llList2String(args, 1);
        if (texName == "") {
            llOwnerSay("Usage: !texture <name>");
            return;
        }
        giveTexture(user, texName);
    }
}

// ========================================================================
// GIVE FUNCTIONS
// ========================================================================
giveItem(string itemName, key target)
{
    // Find item in inventory
    integer count = llGetInventoryNumber(INVENTORY_ALL);
    integer foundType = -1;
    string foundName = "";
    integer i;
    
    for (i = 0; i < count; i++) {
        string invName = llGetInventoryName(INVENTORY_ALL, i);
        if (invName == "") {
            // Skip empty names - do nothing
        } else if (llToLower(invName) == llToLower(itemName)) {
            foundName = invName;
            foundType = llGetInventoryType(invName);
            i = count;  // Break
        }
    }
    
    if (foundName == "") {
        llOwnerSay("Item not found: " + itemName);
        return;
    }
    
    // Give to target
    llGiveInventory(target, foundName);
    
    // Get type name for message
    string typeName = getTypeName(foundType);
    llOwnerSay("Gave " + typeName + " '" + foundName + "'");
}

giveLandmark(key target, string regionName)
{
    // Create a landmark (notecard with LSL # landmark URL)
    string lmURL = "http://maps.secondlife.com/secondlife/" + regionName + "/";
    string lmText = "Landmark to " + regionName + "\n\n" + lmURL + "\n\nCreated by Ariadne Give System";
    
    createAndGiveNotecard(target, "Landmark - " + regionName, lmText);
}

giveTexture(key target, string texName)
{
    integer count = llGetInventoryNumber(INVENTORY_TEXTURE);
    string foundName = "";
    integer i;
    
    for (i = 0; i < count; i++) {
        string name = llGetInventoryName(INVENTORY_TEXTURE, i);
        if (name == "") {
            // Skip empty names
        } else if (llToLower(name) == llToLower(texName)) {
            foundName = name;
            i = count;  // Break
        }
    }
    
    if (foundName == "") {
        llOwnerSay("Texture not found: " + texName);
        return;
    }
    
    llGiveInventory(target, foundName);
    llOwnerSay("Gave texture '" + foundName + "'");
}

createAndGiveNotecard(key target, string name, string text)
{
    osMakeNotecard(name, text);
    llSleep(0.5);  // Allow inventory to update
    if (llGetInventoryType(name) != INVENTORY_NONE) {
        llGiveInventory(target, name);
        llOwnerSay("Gave notecard '" + name + "'");
    } else {
        llOwnerSay("Failed to create notecard '" + name + "'");
    }
}

// ========================================================================
// HELPERS
// ========================================================================
key findAvatar(string name)
{
    // Simple search - in a real implementation you'd use llSensor or a database
    llOwnerSay("Searching for: " + name);
    return NULL_KEY;  // Return NULL for now
}

string getTypeName(integer type)
{
    if (type == INVENTORY_OBJECT) return "Object";
    if (type == INVENTORY_NOTECARD) return "Notecard";
    if (type == INVENTORY_TEXTURE) return "Texture";
    if (type == INVENTORY_SOUND) return "Sound";
    if (type == INVENTORY_ANIMATION) return "Animation";
    if (type == INVENTORY_LANDMARK) return "Landmark";
    if (type == INVENTORY_SCRIPT) return "Script";
    if (type == INVENTORY_ALL) return "Item";
    return "Unknown";
}

listAll(key user)
{
    list items = getGiveableList();
    llOwnerSay("=== GIVEABLE ITEMS ===");
    integer i;
    for (i = 0; i < llGetListLength(items); i++) {
        llOwnerSay("  " + llList2String(items, i));
    }
    if (llGetListLength(items) == 0) {
        llOwnerSay("  (none)");
    }
}

// ========================================================================
// INVENTORY LISTS
// ========================================================================
list getGiveableList()
{
    list items = [];
    integer count = llGetInventoryNumber(INVENTORY_ALL);
    integer i;
    for (i = 0; i < count; i++) {
        string name = llGetInventoryName(INVENTORY_ALL, i);
        if (name != "" && name != "give-v1") {
            items += [name];
        }
    }
    return items;
}

list getObjectList()
{
    list items = [];
    integer count = llGetInventoryNumber(INVENTORY_OBJECT);
    integer i;
    for (i = 0; i < count; i++) {
        string name = llGetInventoryName(INVENTORY_OBJECT, i);
        if (name != "") items += [name];
    }
    return items;
}

list getTextureList()
{
    list items = [];
    integer count = llGetInventoryNumber(INVENTORY_TEXTURE);
    integer i;
    for (i = 0; i < count; i++) {
        string name = llGetInventoryName(INVENTORY_TEXTURE, i);
        if (name != "") items += [name];
    }
    return items;
}