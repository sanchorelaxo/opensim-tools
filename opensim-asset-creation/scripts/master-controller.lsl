// ========================================================================
// ARIADNE UNIFIED MASTER CONTROLLER v2
// ========================================================================
// Integrated: Rez + Anim/Sound + Particles + Give + Media + HTTP
//
// CHANNELS (no conflicts):
//   990 - Main command channel
//   -9000 to -9006 - Dialog menu channels
//
// HTTP: osRequestURL() - remote trigger support
//
// COMMANDS (channel 990):
//   !rez <name>        - Rez object from inventory
//   !anim <name>       - Play animation from inventory
//   !stopanim          - Stop current animation
//   !sound <name>      - Play sound from inventory
//   !say <text>        - Say on channel 0
//   !give <item>       - Give item to self
//   !giveall <item>    - Give item to all nearby
//   !audio <name>      - Play audio
//   !stopaudio         - Stop audio
//   !volume <0-1>       - Set volume
//   !image <name>      - Set texture
//   !video <url>       - Set video/media URL
//   !preset <name>     - Apply particle preset
//   !partoff           - Disable particles
//   !menu              - Show main dialog
//   !status            - Show all settings
//   !help              - Show help
//
// PARTICLE PRESETS: beacon, firework, sparkler, sprinkler, trail
//   (from http://xahlee.org/sl/sl/ls-particles.html)
//
// HTTP COMMANDS: anim <name>, stop, status, rez <name>
//
// TOUCH: Opens main dialog menu
// ========================================================================

integer gMainChannel = 990;
integer gMenuChannel = -9000;
string gHttpUrl = "";

// State
string gCurrentAnim = "";
string gCurrentSound = "";
string gCurrentTexture = "";
float gVolume = 0.5;
list gCurrentPS = [];
integer gParticlesOn = FALSE;
list gRezzedObjects = [];
list gActiveRLV = [];
integer gPage = 0;

// Config
vector gRezOffset = <0.0, 0.0, 2.0>;
vector gDefaultColor = <0.55, 0.27, 0.07>;
float gDefaultScale = 1.0;

// Attachment point for osForceAttachToAvatarFromInventory
// Using HUD Back (7) as default — clothing typically uses raw integer 7
// Common values: 7=HUD_BACK, 25=HUD_TOP, 26=HUD_BOTTOM, 27=HUD_LEFT, 28=HUD_RIGHT
// For body/clothing attachment use: 1=CHEST, 2=HEAD, 3=L_SHoulder, 4=L_HAND, etc.
integer ATTACHMENT_KEY = 7;

// Permission queue: waits for run_time_permissions before acting
list gPendingQueue = [];      // [action, item_name, user_key, ...]
integer gPermsReady = FALSE;

// ========================================================================
default
{
    state_entry()
    {
        llOwnerSay("==================================");
        llOwnerSay(" ARIADNE UNIFIED CONTROLLER v2");
        llOwnerSay("==================================");
        llOwnerSay("Touch for MENU");
        llOwnerSay("Say '!990 help' for commands");
        openListeners();
        
        // Wait for script engine to be ready, then request HTTP URL
        osRequestURL([]);
    }
    
    touch_start(integer total)
    {
        key user = llDetectedKey(0);
        gPage = 0;
        showMainMenu(user);
    }
    
    listen(integer ch, string name, key id, string msg)
    {
        if (ch >= gMenuChannel && ch <= gMenuChannel + 6) {
            handleDialog(id, ch, msg);
        } else {
            handleCommand(msg, id);
        }
    }
    
    object_rez(key obj)
    {
        gRezzedObjects += [obj];
    }
    
    http_request(key id, string method, string body)
    {
        if (method == URL_REQUEST_GRANTED) {
            gHttpUrl = body;
            llOwnerSay("HTTP URL: " + gHttpUrl);
            llHTTPResponse(id, 200, gHttpUrl);
        }
        else if (method == URL_REQUEST_DENIED) {
            llOwnerSay("HTTP request denied - will retry in 5s...");
            llSleep(5.0);
            osRequestURL([]);
            llHTTPResponse(id, 500, "Retry");
        }
        else if (method == "GET" || method == "POST") {
            llOwnerSay("HTTP: " + method + " " + body);
            
            // Parse form-encoded data (cmd=anim&arg=handshake) or query string
            string cmd = "";
            string arg = "";
            string cb = "";
            
            list pairs = llParseStringKeepNulls(body, ["&", " "], []);
            integer i;
            for (i = 0; i < llGetListLength(pairs); i++) {
                list kv = llParseStringKeepNulls(llList2String(pairs, i), ["="], []);
                string k = llList2String(kv, 0);
                string v = llList2String(kv, 1);
                if (k == "cmd") cmd = llUnescapeURL(v);
                else if (k == "arg") arg = llUnescapeURL(v);
                else if (k == "cb") cb = llUnescapeURL(v);
            }
            
            cmd = llToLower(cmd);
            string response = "OK";
            
            if (cmd == "anim" || cmd == "animation") {
                if (arg != "") response = playAnimHTTP(arg);
                else response = "ERR: no anim name";
            }
            else if (cmd == "gesture") {
                if (arg != "") response = playGestureHTTP(arg);
                else response = "ERR: no gesture name";
            }
            else if (cmd == "texture") {
                if (arg != "") response = setTextureHTTP(arg);
                else response = "ERR: no texture name";
            }
            else if (cmd == "particle") {
                if (arg != "") response = applyParticlePreset(arg);
                else response = "ERR: no preset name";
            }
            else if (cmd == "wear") {
                if (arg != "") response = wearClothingHTTP(arg);
                else response = "ERR: no clothing name";
            }
            else if (cmd == "bodypart") {
                if (arg != "") response = wearBodyPartHTTP(arg);
                else response = "ERR: no bodypart name";
            }
            else if (cmd == "stop") {
                stopAnimHTTP();
            }
            else if (cmd == "partoff") {
                llParticleSystem([]);
                gParticlesOn = FALSE;
            }
            else if (cmd == "status") {
                string s = "Anim=" + gCurrentAnim;
                s += " Sound=" + gCurrentSound;
                s += " Texture=" + gCurrentTexture;
                s += " Particles=" + (string)gParticlesOn;
                llHTTPResponse(id, 200, s);
                return;
            }
            else if (cmd == "ping") {
                llHTTPResponse(id, 200, "PONG");
                return;
            }
            else if (cmd == "list") {
                // List available items
                string s = "Animations:\n";
                list anims = getInvByType(INVENTORY_ANIMATION);
                integer j;
                for (j = 0; j < llGetListLength(anims); j++) {
                    s += llList2String(anims, j) + "\n";
                }
                s += "\nGestures:\n";
                list gestures = getInvByType(INVENTORY_GESTURE);
                for (j = 0; j < llGetListLength(gestures); j++) {
                    s += llList2String(gestures, j) + "\n";
                }
                llHTTPResponse(id, 200, s);
                return;
            }
            else if (cmd == "help") {
                llHTTPResponse(id, 200, "Commands: anim, gesture, texture, particle, wear, bodypart, stop, listoof, ping, status, help");
                return;
            }
            else {
                response = "ERR: Unknown cmd: " + cmd;
            }
            
            llHTTPResponse(id, 200, response);
            
            // Callback if provided
            if (cb != "" && response != "OK") {
                llHTTPRequest(cb, [HTTP_METHOD, "POST"], response);
            }
        }
        else {
            llHTTPResponse(id, 405, "Method not allowed");
        }
    }
    
    run_time_permissions(integer perm)
    {
        if (perm & PERMISSION_TRIGGER_ANIMATION) {
            gPermsReady = TRUE;
            processPendingQueue();
        }
    }
    
    on_rez(integer p) { llResetScript(); }
    
    changed(integer c)
    {
        if (c & CHANGED_INVENTORY) {
            llOwnerSay("Inventory updated");
        }
    }
}

// ========================================================================
// LISTENERS
// ========================================================================
openListeners()
{
    llListen(gMainChannel, "", NULL_KEY, "");
    llListen(gMenuChannel, "", NULL_KEY, "");
    integer i;
    for (i = 1; i <= 6; i++) {
        llListen(gMenuChannel + i, "", NULL_KEY, "");
    }
}

// ========================================================================
// MAIN MENU
// ========================================================================
showMainMenu(key user)
{
    list buttons = [
        "Rez Object", "Play Anim", "Stop Anim",
        "Play Sound", "Give Item", "Audio",
        "Particles", "Media"
    ];
    llDialog(user, "ARIADNE v2\nSelect action:", buttons, gMenuChannel);
}

handleDialog(key user, integer ch, string msg)
{
    integer subChannel = ch - gMenuChannel;
    
    // Main menu
    if (ch == gMenuChannel) {
        gPage = 0;
        if (msg == "Rez Object") { showRezMenu(user, 0); }
        else if (msg == "Play Anim") { showAnimMenu(user, 0); }
        else if (msg == "Stop Anim") { stopAnim(user); }
        else if (msg == "Play Sound") { showSoundMenu(user, 0); }
        else if (msg == "Give Item") { showGiveMenu(user); }
        else if (msg == "Audio") { showAudioMenu(user); }
        else if (msg == "Particles") { showParticleMenu(user); }
        else if (msg == "Media") { showMediaMenu(user); }
        else if (msg == "Status") { showStatus(user); }
        else if (msg == "Help") { showHelp(user); }
    }
    // Sub-menu: Rez templates
    else if (subChannel == 1) {
        if (msg == "<< Prev") { showRezMenu(user, gPage - 1); }
        else if (msg == "Next >>") { showRezMenu(user, gPage + 1); }
        else if (msg != "" && msg != "──────────") { rezTemplate(msg, user); }
    }
    // Sub-menu: Animations
    else if (subChannel == 2) {
        if (msg == "<< Prev") { showAnimMenu(user, gPage - 1); }
        else if (msg == "Next >>") { showAnimMenu(user, gPage + 1); }
        else if (msg != "" && msg != "──────────") { playAnim(user, msg); }
    }
    // Sub-menu: Sounds
    else if (subChannel == 3) {
        if (msg == "<< PrevS") { showSoundMenu(user, gPage - 1); }
        else if (msg == "NextS >>") { showSoundMenu(user, gPage + 1); }
        else if (msg != "" && msg != "──────────") { playSound(user, msg); }
    }
    // Sub-menu: Give items
    else if (subChannel == 4) {
        if (msg != "" && msg != "──────────") { giveItem(msg, user); }
    }
    // Sub-menu: Audio volume/input
    else if (subChannel == 5) {
        handleAudioSubMenu(user, msg);
    }
    // Sub-menu: Media URL input
    else if (subChannel == 6) {
        if (msg != "") {
            setVideoURL(user, msg);
        }
    }
}

// ========================================================================
// PAGINATED MENUS
// ========================================================================
showRezMenu(key user, integer page)
{
    gPage = page;
    list templates = getTemplateList();
    integer total = llGetListLength(templates);
    
    if (total == 0) {
        llOwnerSay("No templates in inventory");
        return;
    }
    
    integer perPage = 9;
    integer start = page * perPage;
    integer end = start + perPage;
    if (end > total) end = total;
    
    list buttons = [];
    integer i;
    for (i = start; i < end; i++) {
        string name = llList2String(templates, i);
        if (name != "") buttons += [name];
    }
    
    if (page > 0) buttons += ["<< Prev"];
    if (end < total) buttons += ["Next >>"];
    
    if (llGetListLength(buttons) > 0) {
        llDialog(user, "Rez Templates (" + (string)(start+1) + "-" + (string)end + "):", buttons, gMenuChannel + 1);
    }
}

showAnimMenu(key user, integer page)
{
    gPage = page;
    list anims = getInvByType(INVENTORY_ANIMATION);
    integer total = llGetListLength(anims);
    
    if (total == 0) {
        llOwnerSay("No animations in inventory");
        return;
    }
    
    integer perPage = 9;
    integer start = page * perPage;
    integer end = start + perPage;
    if (end > total) end = total;
    
    list buttons = [];
    integer i;
    for (i = start; i < end; i++) {
        string name = llList2String(anims, i);
        if (name != "") buttons += [name];
    }
    
    if (page > 0) buttons += ["<< Prev"];
    if (end < total) buttons += ["Next >>"];
    
    if (llGetListLength(buttons) > 0) {
        llDialog(user, "Animations:", buttons, gMenuChannel + 2);
    }
}

showSoundMenu(key user, integer page)
{
    gPage = page;
    list sounds = getInvByType(INVENTORY_SOUND);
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
        llDialog(user, "Sounds:", buttons, gMenuChannel + 3);
    }
}

showGiveMenu(key user)
{
    list items = getGiveableList();
    if (llGetListLength(items) == 0) {
        llOwnerSay("No items to give in inventory");
        return;
    }
    
    // Limit to 12 buttons
    list buttons = llList2List(items, 0, 11);
    llDialog(user, "Give Item:", buttons, gMenuChannel + 4);
}

showAudioMenu(key user)
{
    list buttons = ["Volume +", "Volume -", "[Stop]", "[List]", "[Back]"];
    string msg = "Audio: ";
    if (gCurrentSound != "") msg += gCurrentSound + "\nVol: " + fvf(gVolume);
    else msg += "None";
    llDialog(user, msg, buttons, gMenuChannel + 5);
}

showParticleMenu(key user)
{
    // All 5 presets fit on one dialog page
    list buttons = ["beacon", "firework", "sparkler", "sprinkler", "trail", "[Off]", "[Back]"];
    llDialog(user, "Particle Presets:", buttons, gMenuChannel + 5);
}

showMediaMenu(key user)
{
    list buttons = ["Set Image", "Set Video", "Clear Media", "[Status]", "[Back]"];
    string msg = "Media:\n";
    if (gCurrentTexture != "") msg += "Image: " + gCurrentTexture + "\n";
    if (gHttpUrl != "") msg += "HTTP: ready";
    llDialog(user, msg, buttons, gMenuChannel + 5);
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
    
    // Animation/Sound commands
    if (cmd == "anim" || cmd == "a") {
        string animName = llList2String(args, 1);
        if (animName == "") {
            gPage = 0;
            showAnimMenu(user, 0);
        } else {
            playAnim(user, animName);
        }
    }
    else if (cmd == "stopanim" || cmd == "stop" || cmd == "stopa") {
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
    // Rez commands
    else if (cmd == "rez" || cmd == "r") {
        string template = llList2String(args, 1);
        if (template == "") {
            gPage = 0;
            showRezMenu(user, 0);
        } else {
            rezTemplate(template, user);
        }
    }
    // Give commands
    else if (cmd == "give") {
        string itemName = llList2String(args, 1);
        if (itemName == "") {
            llOwnerSay("Usage: !give <itemname>");
        } else {
            giveItem(itemName, user);
        }
    }
    else if (cmd == "giveall") {
        string itemName = llList2String(args, 1);
        if (itemName == "") {
            llOwnerSay("Usage: !giveall <itemname>");
        } else {
            llSensor("", "", AGENT, 96, PI);
        }
    }
    // Audio/Media commands
    else if (cmd == "audio" || cmd == "aud") {
        string audioName = llList2String(args, 1);
        if (audioName == "") {
            showAudioMenu(user);
        } else {
            playAudio(user, audioName);
        }
    }
    else if (cmd == "stopaudio" || cmd == "stopsound") {
        stopAudio();
    }
    else if (cmd == "volume" || cmd == "vol") {
        string volStr = llList2String(args, 1);
        if (volStr == "") {
            llOwnerSay("Volume: " + fvf(gVolume));
        } else {
            gVolume = fClamp((float)volStr, 0.0, 1.0);
            llOwnerSay("Volume: " + fvf(gVolume));
        }
    }
    else if (cmd == "image" || cmd == "img" || cmd == "tex") {
        string texName = llList2String(args, 1);
        if (texName == "") {
            showMediaMenu(user);
        } else {
            setImage(user, texName);
        }
    }
    else if (cmd == "video" || cmd == "vid") {
        string url = llList2String(args, 1);
        if (url == "") {
            llTextBox(user, "Enter video URL:", gMenuChannel + 6);
        } else {
            setVideoURL(user, url);
        }
    }
    // Particle commands
    else if (cmd == "preset" || cmd == "particles") {
        string presetName = llList2String(args, 1);
        if (presetName == "") {
            llOwnerSay("Usage: !preset <name>");
        } else {
            applyParticlePreset(presetName);
        }
    }
    else if (cmd == "partoff" || cmd == "particlestop") {
        llParticleSystem([]);
        gParticlesOn = FALSE;
        llOwnerSay("Particles off");
    }
    // Status/Help
    else if (cmd == "status" || cmd == "s") {
        showStatus(user);
    }
    else if (cmd == "menu" || cmd == "m") {
        gPage = 0;
        showMainMenu(user);
    }
    else if (cmd == "help" || cmd == "h") {
        showHelp(user);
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
// REZ
// ========================================================================
rezTemplate(string templateName, key user)
{
    string found = findInInventory(templateName, INVENTORY_OBJECT);
    if (found == "") {
        llOwnerSay("Template not found: " + templateName);
        return;
    }
    
    vector rezPos = llGetPos() + gRezOffset;
    llRezObject(found, rezPos, ZERO_VECTOR, ZERO_ROTATION, 0);
    llOwnerSay("Rezzing '" + found + "'");
}

list getTemplateList()
{
    list result = [];
    integer count = llGetInventoryNumber(INVENTORY_OBJECT);
    integer i;
    for (i = 0; i < count; i++) {
        string name = llGetInventoryName(INVENTORY_OBJECT, i);
        if (name != "" && name != llGetScriptName()) {
            result += [name];
        }
    }
    return result;
}

// ========================================================================
// ANIMATION
// ========================================================================
playAnim(key user, string animName)
{
    // Library animations (handshake, wave, dance1, etc.) work by name
    // without being in the prim's inventory. Just queue the name.
    gPendingQueue += ["anim", animName, user];
    llRequestPermissions(user, PERMISSION_TRIGGER_ANIMATION);
}

string playAnimHTTP(string animName)
{
    // Library animations (handshake, wave, dance1, etc.) work by name
    // without being in inventory. Queue the name, perms auto-grant on attach.
    gPendingQueue += ["anim", animName, llGetOwner()];
    llRequestPermissions(llGetOwner(), PERMISSION_TRIGGER_ANIMATION);
    return "OK: queued " + animName;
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

stopAnimHTTP()
{
    if (gCurrentAnim != "") {
        llStopAnimation(gCurrentAnim);
        llOwnerSay("HTTP Stopped: " + gCurrentAnim);
        gCurrentAnim = "";
    } else {
        llOwnerSay("HTTP: No anim playing");
    }
}

// Process queued animation/gesture starts after permission grant
processPendingQueue()
{
    if (!gPermsReady) return;
    
    integer i;
    integer count = llGetListLength(gPendingQueue);
    for (i = 0; i < count; i += 3) {
        string action = llList2String(gPendingQueue, i);
        string item = llList2String(gPendingQueue, i + 1);
        // key user is index i+2 (not needed for auto-start since perms are granted)
        
        if (action == "anim") {
            if (gCurrentAnim != "") {
                llStopAnimation(gCurrentAnim);
            }
            llStartAnimation(item);
            gCurrentAnim = item;
            llOwnerSay("Playing: " + item);
        }
        else if (action == "gesture") {
            llStartAnimation(item);
            llOwnerSay("Gesture: " + item);
        }
    }
    gPendingQueue = [];
}

// ========================================================================
// GESTURE (using llStartAnimation / osEasterEgg or llAttachAvatarAssets)
// ========================================================================
string playGestureHTTP(string gestureName)
{
    // Library gestures (clap, wave, dance1, etc.) work by name via llStartAnimation.
    // Queue the name — processPendingQueue will call llStartAnimation on it.
    gPendingQueue += ["gesture", gestureName, llGetOwner()];
    llRequestPermissions(llGetOwner(), PERMISSION_TRIGGER_ANIMATION);
    return "OK: " + gestureName;
}

// ========================================================================
// TEXTURE (apply to prim)
// ========================================================================
string setTextureHTTP(string textureName)
{
    string found = findInInventory(textureName, INVENTORY_TEXTURE);
    if (found == "") {
        llOwnerSay("HTTP Texture: Not found: " + textureName);
        return "ERR: not found: " + textureName;
    }
    
    llSetTexture(found, ALL_SIDES);
    gCurrentTexture = found;
    llOwnerSay("HTTP Texture: " + found);
    return "OK: texture " + found;
}

// ========================================================================
// WEAR CLOTHING (attach to avatar)
// ========================================================================
string wearClothingHTTP(string clothingName)
{
    string found = findInInventory(clothingName, INVENTORY_CLOTHING);
    if (found == "") {
        llOwnerSay("HTTP Wear: Not found: " + clothingName);
        return "ERR: not found: " + clothingName;
    }
    
    osForceAttachToAvatarFromInventory(found, ATTACHMENT_KEY);
    llOwnerSay("HTTP Wear: " + found);
    return "OK: attached " + found;
}

// ========================================================================
// WEAR BODY PART
// ========================================================================
string wearBodyPartHTTP(string bodyPartName)
{
    string found = findInInventory(bodyPartName, INVENTORY_BODYPART);
    if (found == "") {
        llOwnerSay("HTTP BodyPart: Not found: " + bodyPartName);
        return "ERR: not found: " + bodyPartName;
    }
    
    osForceAttachToAvatarFromInventory(found, ATTACHMENT_KEY);
    llOwnerSay("HTTP BodyPart: " + found);
    return "OK: attached " + found;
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
    
    llPlaySound(found, gVolume);
    gCurrentSound = found;
    llOwnerSay("Playing: " + found);
}

playAudio(key user, string audioName)
{
    string found = findInInventory(audioName, INVENTORY_SOUND);
    if (found == "") {
        llOwnerSay("Audio not found: " + audioName);
        return;
    }
    
    llStopSound();
    llPlaySound(found, gVolume);
    gCurrentSound = found;
    llOwnerSay("Playing: " + found);
}

stopAudio()
{
    llStopSound();
    gCurrentSound = "";
    llOwnerSay("Audio stopped");
}

handleAudioSubMenu(key user, string msg)
{
    if (msg == "Volume +") {
        gVolume = fClamp(gVolume + 0.2, 0.0, 1.0);
        llOwnerSay("Volume: " + fvf(gVolume));
        showAudioMenu(user);
    }
    else if (msg == "Volume -") {
        gVolume = fClamp(gVolume - 0.2, 0.0, 1.0);
        llOwnerSay("Volume: " + fvf(gVolume));
        showAudioMenu(user);
    }
    else if (msg == "[Stop]") {
        stopAudio();
    }
    else if (msg == "[List]") {
        list sounds = getInvByType(INVENTORY_SOUND);
        llOwnerSay("=== SOUNDS ===");
        integer i;
        for (i = 0; i < llGetListLength(sounds); i++) {
            llOwnerSay("  " + llList2String(sounds, i));
        }
    }
    // Particle dialog responses share channel 5
    else if (msg == "[Off]") {
        // Particles off — also reachable from particle menu
        llParticleSystem([]);
        gParticlesOn = FALSE;
        llOwnerSay("Particles off");
    }
    else if (msg != "" && msg != "──────────") {
        // Particle preset names: beacon, firework, sparkler, sprinkler, trail
        applyParticlePreset(msg);
    }
}

// ========================================================================
// GIVE
// ========================================================================
giveItem(string itemName, key target)
{
    string found = findInInventory(itemName, INVENTORY_ALL);
    if (found == "") {
        llOwnerSay("Item not found: " + itemName);
        return;
    }
    
    llGiveInventory(target, found);
    llOwnerSay("Gave '" + found + "'");
}

list getGiveableList()
{
    list items = [];
    integer count = llGetInventoryNumber(INVENTORY_ALL);
    integer i;
    for (i = 0; i < count; i++) {
        string name = llGetInventoryName(INVENTORY_ALL, i);
        if (name != "" && name != llGetScriptName()) {
            items += [name];
        }
    }
    return items;
}

// ========================================================================
// IMAGE / TEXTURE
// ========================================================================
setImage(key user, string texName)
{
    string found = findInInventory(texName, INVENTORY_TEXTURE);
    if (found == "") {
        llOwnerSay("Texture not found: " + texName);
        return;
    }
    
    llSetTexture(found, ALL_SIDES);
    gCurrentTexture = found;
    llOwnerSay("Image set: " + found);
}

// ========================================================================
// VIDEO / MEDIA
// ========================================================================
setVideoURL(key user, string url)
{
    if (llSubStringIndex(url, "http") != 0) {
        llOwnerSay("URL must start with http:// or https://");
        return;
    }
    
    list mediaParams = [
        PRIM_MEDIA_AUTO_SCALE, TRUE,
        PRIM_MEDIA_AUTO_PLAY, TRUE,
        PRIM_MEDIA_CURRENT_URL, url,
        PRIM_MEDIA_HOME_URL, url,
        PRIM_MEDIA_WIDTH_PIXELS, 512,
        PRIM_MEDIA_HEIGHT_PIXELS, 512
    ];
    
    llSetPrimMediaParams(0, mediaParams);
    llOwnerSay("Video set: " + url);
}

// ========================================================================
// PARTICLES — presets from http://xahlee.org/sl/sl/ls-particles.html
// (excluding Generic Particle Template)
// ========================================================================
string applyParticlePreset(string presetName)
{
    string p = llToLower(presetName);
    
    if (p == "beacon") {
        // Blinking Beacon — red beacon fading to white on DROP pattern
        llParticleSystem([
            PSYS_PART_FLAGS,
                PSYS_PART_EMISSIVE_MASK
                | PSYS_PART_INTERP_COLOR_MASK
                | PSYS_PART_INTERP_SCALE_MASK
                | PSYS_PART_FOLLOW_SRC_MASK,
            PSYS_SRC_PATTERN, PSYS_SRC_PATTERN_DROP,
            PSYS_SRC_MAX_AGE, 0.0,
            PSYS_SRC_BURST_RATE, 2.0,
            PSYS_SRC_BURST_PART_COUNT, 3,
            PSYS_SRC_ACCEL, <0.0, 0.0, -0.01>,
            PSYS_PART_MAX_AGE, 3.0,
            PSYS_PART_START_COLOR, <1.0, 0.0, 0.0>,
            PSYS_PART_END_COLOR, <1.0, 1.0, 1.0>,
            PSYS_PART_START_ALPHA, 0.8,
            PSYS_PART_END_ALPHA, 0.0,
            PSYS_PART_START_SCALE, <1.0, 1.0, 0.0>,
            PSYS_PART_END_SCALE, <0.01, 0.01, 0.0>,
            PSYS_SRC_TEXTURE, ""
        ]);
    }
    else if (p == "firework") {
        // Firework Explosion — single burst of 500 particles
        llParticleSystem([
            PSYS_SRC_PATTERN, PSYS_SRC_PATTERN_EXPLODE,
            PSYS_SRC_MAX_AGE, 0.0,
            PSYS_PART_MAX_AGE, 9.0,
            PSYS_SRC_BURST_RATE, 20.0,
            PSYS_SRC_BURST_PART_COUNT, 500,
            PSYS_SRC_BURST_RADIUS, 0.1,
            PSYS_SRC_BURST_SPEED_MIN, 3.0,
            PSYS_SRC_BURST_SPEED_MAX, 3.0,
            PSYS_SRC_ACCEL, <0.0, 0.0, -0.8>,
            PSYS_PART_START_COLOR, <246.0, 38.0, 9.0> / 255.0,
            PSYS_PART_END_COLOR, <246.0, 38.0, 9.0> / 255.0,
            PSYS_PART_START_ALPHA, 0.9,
            PSYS_PART_END_ALPHA, 0.0,
            PSYS_PART_START_SCALE, <0.3, 0.3, 0.0>,
            PSYS_PART_END_SCALE, <0.1, 0.1, 0.0>,
            PSYS_PART_FLAGS,
                PSYS_PART_EMISSIVE_MASK
                | PSYS_PART_INTERP_COLOR_MASK
                | PSYS_PART_INTERP_SCALE_MASK
                | PSYS_PART_FOLLOW_VELOCITY_MASK,
            PSYS_SRC_TEXTURE, ""
        ]);
    }
    else if (p == "sparkler") {
        // Sparkler — white-to-red sparks with FOLLOW_SRC for wand effect
        llParticleSystem([
            PSYS_SRC_PATTERN, PSYS_SRC_PATTERN_EXPLODE,
            PSYS_SRC_MAX_AGE, 0.0,
            PSYS_PART_MAX_AGE, 0.6,
            PSYS_SRC_BURST_RATE, 0.05,
            PSYS_SRC_BURST_PART_COUNT, 50,
            PSYS_SRC_BURST_RADIUS, 1.0,
            PSYS_SRC_BURST_SPEED_MIN, 0.1,
            PSYS_SRC_BURST_SPEED_MAX, 2.0,
            PSYS_SRC_ACCEL, <0.0, 0.0, -0.8>,
            PSYS_PART_START_COLOR, <1.0, 1.0, 1.0>,
            PSYS_PART_END_COLOR, <1.0, 0.0, 0.0>,
            PSYS_PART_START_ALPHA, 0.9,
            PSYS_PART_END_ALPHA, 0.0,
            PSYS_PART_START_SCALE, <0.15, 0.15, 0.0>,
            PSYS_PART_END_SCALE, <0.01, 0.1, 0.0>,
            PSYS_PART_FLAGS,
                PSYS_PART_EMISSIVE_MASK
                | PSYS_PART_INTERP_COLOR_MASK
                | PSYS_PART_INTERP_SCALE_MASK
                | PSYS_PART_FOLLOW_SRC_MASK
                | PSYS_PART_FOLLOW_VELOCITY_MASK,
            PSYS_SRC_TEXTURE, ""
        ]);
    }
    else if (p == "sprinkler") {
        // Rotating Water Sprinkler — ANGLE pattern with omega spin
        llParticleSystem([
            PSYS_SRC_PATTERN, PSYS_SRC_PATTERN_ANGLE,
            PSYS_SRC_MAX_AGE, 0.0,
            PSYS_SRC_BURST_RATE, 0.3,
            PSYS_SRC_BURST_PART_COUNT, 50,
            PSYS_SRC_BURST_RADIUS, 0.2,
            PSYS_SRC_BURST_SPEED_MIN, 1.0,
            PSYS_SRC_BURST_SPEED_MAX, 5.0,
            PSYS_SRC_ACCEL, <0.0, 0.0, -1.0>,
            PSYS_SRC_ANGLE_BEGIN, 0.9,
            PSYS_SRC_ANGLE_END, 1.0,
            PSYS_SRC_OMEGA, <0.0, 0.0, 1.0>,
            PSYS_PART_MAX_AGE, 4.0,
            PSYS_PART_START_COLOR, <1.0, 1.0, 1.0>,
            PSYS_PART_END_COLOR, <1.0, 1.0, 1.0>,
            PSYS_PART_START_ALPHA, 0.7,
            PSYS_PART_END_ALPHA, 0.1,
            PSYS_PART_START_SCALE, <0.08, 0.8, 0.0>,
            PSYS_PART_END_SCALE, <0.05, 0.1, 0.0>,
            PSYS_PART_FLAGS,
                PSYS_PART_INTERP_COLOR_MASK
                | PSYS_PART_INTERP_SCALE_MASK
                | PSYS_PART_FOLLOW_VELOCITY_MASK
                | PSYS_PART_WIND_MASK,
            PSYS_SRC_TEXTURE, ""
        ]);
    }
    else if (p == "trail") {
        // Particle Trail — bread crumb trail behind moving avatar
        llParticleSystem([
            PSYS_SRC_PATTERN, PSYS_SRC_PATTERN_DROP,
            PSYS_SRC_MAX_AGE, 0.0,
            PSYS_SRC_BURST_RATE, 0.2,
            PSYS_SRC_BURST_PART_COUNT, 1,
            PSYS_SRC_ACCEL, <0.0, 0.0, 0.0>,
            PSYS_SRC_ANGLE_BEGIN, 0.0,
            PSYS_SRC_ANGLE_END, 0.0,
            PSYS_SRC_OMEGA, <0.0, 0.0, 0.0>,
            PSYS_PART_MAX_AGE, 60.0,
            PSYS_PART_START_COLOR, <1.0, 0.0, 0.0>,
            PSYS_PART_END_COLOR, <0.0, 0.0, 1.0>,
            PSYS_PART_START_ALPHA, 0.7,
            PSYS_PART_END_ALPHA, 0.7,
            PSYS_PART_START_SCALE, <0.3, 0.3, 0.0>,
            PSYS_PART_END_SCALE, <0.1, 0.1, 0.0>,
            PSYS_PART_FLAGS,
                PSYS_PART_EMISSIVE_MASK
                | PSYS_PART_INTERP_COLOR_MASK
                | PSYS_PART_INTERP_SCALE_MASK,
            PSYS_SRC_TEXTURE, ""
        ]);
    }
    else {
        llOwnerSay("Unknown preset: " + presetName);
        llOwnerSay("Try: beacon, firework, sparkler, sprinkler, trail");
        return "ERR: unknown preset: " + presetName;
    }
    
    gParticlesOn = TRUE;
    llOwnerSay("Particles: " + presetName);
    return "OK: particles " + presetName;
}

// ========================================================================
// STATUS & HELP & LIST
// ========================================================================
showStatus(key user)
{
    llOwnerSay("=== STATUS ===");
    llOwnerSay("Anim: " + (gCurrentAnim != "" ? gCurrentAnim : "none"));
    llOwnerSay("Sound: " + (gCurrentSound != "" ? gCurrentSound : "none"));
    llOwnerSay("Volume: " + fvf(gVolume));
    llOwnerSay("Image: " + (gCurrentTexture != "" ? gCurrentTexture : "none"));
    llOwnerSay("Particles: " + (gParticlesOn ? "ON" : "OFF"));
    llOwnerSay("Rezzed: " + (string)llGetListLength(gRezzedObjects));
    if (gHttpUrl != "") llOwnerSay("HTTP: " + gHttpUrl);
}

showHelp(key user)
{
    llOwnerSay("=== UNIFIED CONTROLLER v2 HELP ===");
    llOwnerSay("Channel: 990");
    llOwnerSay("!anim <name> - Play animation");
    llOwnerSay("!stopanim - Stop animation");
    llOwnerSay("!sound <name> - Play sound");
    llOwnerSay("!rez <name> - Rez object");
    llOwnerSay("!give <item> - Give item");
    llOwnerSay("!audio <name> - Play audio");
    llOwnerSay("!stopaudio - Stop audio");
    llOwnerSay("!volume <0-1> - Set volume");
    llOwnerSay("!image <name> - Set texture");
    llOwnerSay("!video <url> - Set video");
    llOwnerSay("!preset <name> - Particles");
    llOwnerSay("!partoff - Stop particles");
    llOwnerSay("!menu - Dialog menu");
    llOwnerSay("!status - Current settings");
    llOwnerSay("!help - This help");
    llOwnerSay("Touch for dialog menu");
}

listAll(key user)
{
    list anims = getInvByType(INVENTORY_ANIMATION);
    list sounds = getInvByType(INVENTORY_SOUND);
    list objs = getTemplateList();
    list giveItems = getGiveableList();
    
    llOwnerSay("=== INVENTORY ===");
    llOwnerSay("Anims (" + (string)llGetListLength(anims) + "):");
    integer i;
    for (i = 0; i < llGetListLength(anims); i++) {
        llOwnerSay("  " + llList2String(anims, i));
    }
    llOwnerSay("Sounds (" + (string)llGetListLength(sounds) + "):");
    for (i = 0; i < llGetListLength(sounds); i++) {
        llOwnerSay("  " + llList2String(sounds, i));
    }
    llOwnerSay("Templates (" + (string)llGetListLength(objs) + "):");
    for (i = 0; i < llGetListLength(objs); i++) {
        llOwnerSay("  " + llList2String(objs, i));
    }
    llOwnerSay("Giveable (" + (string)llGetListLength(giveItems) + "):");
    for (i = 0; i < llGetListLength(giveItems); i++) {
        llOwnerSay("  " + llList2String(giveItems, i));
    }
}

// ========================================================================
// UTILITIES
// ========================================================================
list getInvByType(integer type)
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

integer gSensorPending = 0;
string gSensorItem = "";

sensor(integer total)
{
    if (gSensorPending == 1) {
        string itemName = gSensorItem;
        gSensorPending = 0;
        gSensorItem = "";
        integer given = 0;
        integer i;
        for (i = 0; i < total; i++) {
            key target = llDetectedKey(i);
            giveItem(itemName, target);
            given++;
        }
        llOwnerSay("Gave '" + itemName + "' to " + (string)given + " avatars");
    }
}

no_sensor()
{
    if (gSensorPending == 1) {
        gSensorPending = 0;
        gSensorItem = "";
        llOwnerSay("No avatars nearby");
    }
}