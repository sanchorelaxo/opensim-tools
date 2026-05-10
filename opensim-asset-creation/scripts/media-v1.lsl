// ========================================================================
// ARIADNE MEDIA v1 - Audio, Image, Video, Map feeds
// ========================================================================
// Media playback control for objects and parcels.
//
// COMMANDS (channel 994):
//   !audio <name>            - Play audio from inventory
//   !stopaudio               - Stop audio
//   !volume <0-1>           - Set volume (0.0 to 1.0)
//   !image <name>            - Set texture on this prim
//   !video <url>            - Set video URL on this prim
//   !map <region>            - Show region map
//   !screen <url>           - Set as media screen
//   !clear                  - Clear media
//   !status                 - Show current media
//   !menu                   - Show dialog menu
//
// MEDIA TYPES SUPPORTED:
//   - Audio: .wav, .ogg from inventory
//   - Images: Textures from inventory or URL
//   - Video: HTTP URLs (if allowed by grid)
//   - Maps: Second Life map tiles
// ========================================================================

integer gChatChannel = 994;
integer gMenuChannel = -8994;

string gCurrentAudio = "";
float gVolume = 0.5;
string gCurrentTexture = "";
string gCurrentMediaURL = "";

// Media visitor key for checking who can interact
key gMediaVisitor = NULL_KEY;

// ========================================================================
default
{
    state_entry()
    {
        llOwnerSay("=== MEDIA v1 READY ===");
        llOwnerSay("Say '!994 help' for commands");
        llListen(gChatChannel, "", NULL_KEY, "");
        llListen(gMenuChannel, "", NULL_KEY, "");
        
        // Initialize media face
        llSetPrimMediaParams(0, [
            PRIM_MEDIA_AUTO_SCALE, TRUE,
            PRIM_MEDIA_AUTO_PLAY, FALSE,
            PRIM_MEDIA_CURRENT_URL, ""
        ]);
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
    
    changed(integer change)
    {
        if (change & CHANGED_INVENTORY) {
            llOwnerSay("Inventory changed - use !status");
        }
    }
}

// ========================================================================
// MENU
// ========================================================================
showMenu(key user)
{
    list buttons = [
        "Play Audio", "Stop Audio", "Volume +",
        "Set Image", "Set Video", "Set Map",
        "", "Status"
    ];
    
    string status = "Current: ";
    if (gCurrentAudio != "") status += "Audio: " + gCurrentAudio + "\n";
    if (gCurrentTexture != "") status += "Image: " + gCurrentTexture + "\n";
    if (gCurrentMediaURL != "") status += "Media: " + gCurrentMediaURL + "\n";
    if (status == "Current: ") status += "None";
    
    llDialog(user, "MEDIA v1\n" + status, buttons, gMenuChannel);
}

handleMenu(key user, string choice)
{
    if (choice == "Play Audio") {
        list audio = getInventoryByType(INVENTORY_SOUND);
        if (llGetListLength(audio) == 0) {
            llOwnerSay("No audio in inventory");
            return;
        }
        llDialog(user, "Select audio:", audio, gMenuChannel + 1);
    }
    else if (choice == "Stop Audio") {
        stopAudio();
        llOwnerSay("Audio stopped");
    }
    else if (choice == "Volume +") {
        // Cycle through volume levels
        if (gVolume < 0.3) gVolume = 0.5;
        else if (gVolume < 0.6) gVolume = 0.8;
        else if (gVolume < 1.0) gVolume = 1.0;
        else gVolume = 0.3;
        llOwnerSay("Volume: " + fvf(gVolume));
    }
    else if (choice == "Set Image") {
        list textures = getInventoryByType(INVENTORY_TEXTURE);
        if (llGetListLength(textures) == 0) {
            llOwnerSay("No textures in inventory");
            return;
        }
        llDialog(user, "Select image:", textures, gMenuChannel + 2);
    }
    else if (choice == "Set Video") {
        llTextBox(user, "Enter video URL (http://...):", gMenuChannel + 3);
    }
    else if (choice == "Set Map") {
        llTextBox(user, "Enter region name:", gMenuChannel + 4);
    }
    else if (choice == "Status") {
        showStatus(user);
    }
    else if (choice == "Clear") {
        clearMedia();
        llOwnerSay("Media cleared");
    }
    else if (choice == "") {
        return;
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
    
    if (cmd == "audio" || cmd == "snd") {
        string audioName = llList2String(args, 1);
        if (audioName == "") {
            list audio = getInventoryByType(INVENTORY_SOUND);
            if (llGetListLength(audio) > 0) {
                llDialog(user, "Select audio:", audio, gMenuChannel + 1);
            } else {
                llOwnerSay("No audio in inventory");
            }
        } else {
            playAudio(user, audioName);
        }
    }
    else if (cmd == "stopaudio") {
        stopAudio();
        llOwnerSay("Audio stopped");
    }
    else if (cmd == "volume" || cmd == "vol") {
        string volStr = llList2String(args, 1);
        if (volStr == "") {
            llOwnerSay("Volume: " + fvf(gVolume));
        } else {
            gVolume = fClamp((float)volStr, 0.0, 1.0);
            llOwnerSay("Volume: " + fvf(gVolume));
            // If audio playing, restart with new volume
            if (gCurrentAudio != "") {
                llPlaySound(gCurrentAudio, gVolume);
            }
        }
    }
    else if (cmd == "image" || cmd == "img" || cmd == "tex") {
        string texName = llList2String(args, 1);
        if (texName == "") {
            list textures = getInventoryByType(INVENTORY_TEXTURE);
            if (llGetListLength(textures) > 0) {
                llDialog(user, "Select image:", textures, gMenuChannel + 2);
            } else {
                llOwnerSay("No textures in inventory");
            }
        } else {
            setImage(user, texName);
        }
    }
    else if (cmd == "video" || cmd == "vid") {
        string url = llList2String(args, 1);
        if (url == "") {
            llTextBox(user, "Enter video URL:", gMenuChannel + 3);
        } else {
            setVideoURL(user, url);
        }
    }
    else if (cmd == "map") {
        string regionName = llList2String(args, 1);
        if (regionName == "") {
            llTextBox(user, "Enter region name:", gMenuChannel + 4);
        } else {
            showMap(user, regionName);
        }
    }
    else if (cmd == "screen") {
        string url = llGetSubString(msg, llSubStringIndex(msg, "screen") + 7, -1);
        if (url == "") {
            llOwnerSay("Usage: !screen <url>");
        } else {
            setMediaScreen(user, url);
        }
    }
    else if (cmd == "clear") {
        clearMedia();
        llOwnerSay("Media cleared");
    }
    else if (cmd == "status") {
        showStatus(user);
    }
    else if (cmd == "menu") {
        showMenu(user);
    }
    else if (cmd == "help" || cmd == "h") {
        showHelp(user);
    }
    else if (cmd == "imageurl") {
        // Set texture from URL
        string url = llGetSubString(msg, llSubStringIndex(msg, "imageurl") + 9, -1);
        if (url == "") {
            llOwnerSay("Usage: !imageurl <url>");
        } else {
            setTextureFromURL(user, url);
        }
    }
    else {
        llOwnerSay("Unknown: " + cmd + " - !help for commands");
    }
}

// ========================================================================
// AUDIO FUNCTIONS
// ========================================================================
playAudio(key user, string audioName)
{
    string found = findInInventory(audioName, INVENTORY_SOUND);
    if (found == "") {
        llOwnerSay("Audio not found: " + audioName);
        return;
    }
    
    llStopSound();  // Stop current
    llPlaySound(found, gVolume);
    gCurrentAudio = found;
    llOwnerSay("Playing: " + found);
}

stopAudio()
{
    llStopSound();
    gCurrentAudio = "";
}

// ========================================================================
// IMAGE FUNCTIONS
// ========================================================================
setImage(key user, string texName)
{
    string found = findInInventory(texName, INVENTORY_TEXTURE);
    if (found == "") {
        llOwnerSay("Texture not found: " + texName);
        return;
    }
    
    // Set texture on all faces
    llSetTexture(found, ALL_SIDES);
    gCurrentTexture = found;
    llOwnerSay("Image set: " + found);
}

setTextureFromURL(key user, string url)
{
    // Load texture from URL via llHTTPRequest
    // Note: Requires grid allowing outbound HTTP
    if (llSubStringIndex(url, "http") != 0) {
        llOwnerSay("URL must start with http:// or https://");
        return;
    }
    
    // Request texture from URL
    llHTTPRequest(url, [HTTP_METHOD, "GET"], "");
    llOwnerSay("Loading texture from: " + url);
}

// Handle HTTP response for texture loading
http_response(key request, integer status, list meta, string body)
{
    if (status == 200) {
        // Texture data received
        // Note: Can't directly apply raw texture data in LSL
        // Would need texture to be uploaded to grid first
        llOwnerSay("Texture received (" + (string)llStringLength(body) + " bytes)");
        llOwnerSay("Note: Textures must be uploaded to grid");
    } else {
        llOwnerSay("Failed to load texture: " + (string)status);
    }
}

// ========================================================================
// VIDEO / MEDIA SCREEN
// ========================================================================
setVideoURL(key user, string url)
{
    if (llSubStringIndex(url, "http") != 0) {
        llOwnerSay("URL must start with http:// or https://");
        return;
    }
    
    // Set as media on face 0
    // PRIM_MEDIA_* constants
    list mediaParams = [
        PRIM_MEDIA_AUTO_SCALE, TRUE,
        PRIM_MEDIA_AUTO_PLAY, TRUE,
        PRIM_MEDIA_CURRENT_URL, url,
        PRIM_MEDIA_HOME_URL, url,
        PRIM_MEDIA_HEIGHT_PIXELS, 512,
        PRIM_MEDIA_WIDTH_PIXELS, 512
    ];
    
    llSetPrimMediaParams(0, mediaParams);
    gCurrentMediaURL = url;
    llOwnerSay("Video set: " + url);
}

setMediaScreen(key user, string url)
{
    // Set as interactive media screen
    list mediaParams = [
        PRIM_MEDIA_AUTO_SCALE, TRUE,
        PRIM_MEDIA_AUTO_PLAY, FALSE,
        PRIM_MEDIA_CURRENT_URL, url,
        PRIM_MEDIA_HOME_URL, url,
        PRIM_MEDIA_CONTROLS, PRIM_MEDIA_CONTROLS_MINI,
        PRIM_MEDIA_WIDTH_PIXELS, 1024,
        PRIM_MEDIA_HEIGHT_PIXELS, 1024
    ];
    
    llSetPrimMediaParams(0, mediaParams);
    gCurrentMediaURL = url;
    llOwnerSay("Media screen: " + url);
}

// ========================================================================
// MAP FUNCTIONS
// ========================================================================
showMap(key user, string regionName)
{
    // Generate SL map URL for region
    string mapURL = "http://maps.secondlife.com/secondlife/" + regionName + "/";
    
    // Set map image as texture
    // Note: Direct map rendering requires HTTP texture loading
    setVideoURL(user, mapURL);
    
    llOwnerSay("Map: " + regionName);
    llOwnerSay("URL: " + mapURL);
}

// ========================================================================
// STATUS & HELP
// ========================================================================
showStatus(key user)
{
    llOwnerSay("=== MEDIA STATUS ===");
    if (gCurrentAudio != "") {
        llOwnerSay("Audio: " + gCurrentAudio + " (vol " + fvf(gVolume) + ")");
    } else {
        llOwnerSay("Audio: None");
    }
    if (gCurrentTexture != "") {
        llOwnerSay("Image: " + gCurrentTexture);
    } else {
        llOwnerSay("Image: None");
    }
    if (gCurrentMediaURL != "") {
        llOwnerSay("Media: " + gCurrentMediaURL);
    } else {
        llOwnerSay("Media: None");
    }
    
    // List available inventory
    list audio = getInventoryByType(INVENTORY_SOUND);
    list textures = getInventoryByType(INVENTORY_TEXTURE);
    llOwnerSay("Inventory: " + (string)llGetListLength(audio) + " sounds, " + (string)llGetListLength(textures) + " textures");
}

showHelp(key user)
{
    llOwnerSay("=== MEDIA v1 HELP ===");
    llOwnerSay("!audio <name> - Play sound");
    llOwnerSay("!stopaudio - Stop sound");
    llOwnerSay("!volume <0-1> - Set volume");
    llOwnerSay("!image <name> - Set texture");
    llOwnerSay("!imageurl <url> - Set from URL");
    llOwnerSay("!video <url> - Play video");
    llOwnerSay("!map <region> - Show map");
    llOwnerSay("!screen <url> - Media screen");
    llOwnerSay("!clear - Clear all media");
    llOwnerSay("!status - Current settings");
    llOwnerSay("Touch for menu");
}

// ========================================================================
// CLEAR
// ========================================================================
clearMedia()
{
    // Clear audio
    llStopSound();
    gCurrentAudio = "";
    
    // Clear texture
    llSetTexture(TEXTURE_BLANK, ALL_SIDES);
    gCurrentTexture = "";
    
    // Clear media
    llSetPrimMediaParams(0, [
        PRIM_MEDIA_CURRENT_URL, ""
    ]);
    gCurrentMediaURL = "";
}

// ========================================================================
// UTILITIES
// ========================================================================
list getInventoryByType(integer type)
{
    list result = [];
    integer count = llGetInventoryNumber(type);
    integer i;
    for (i = 0; i < count; i++) {
        string name = llGetInventoryName(type, i);
        if (name != "") result += [name];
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

string fvf(float f)
{
    integer tmp = (integer)(f * 100.0);
    return (string)((float)tmp / 100.0);
}

float fClamp(float v, float mn, float mx)
{
    if (v < mn) v = mn;
    if (v > mx) v = mx;
    return v;
}