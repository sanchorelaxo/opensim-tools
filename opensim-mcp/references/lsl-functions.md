# LSL Function Reference
auto-generated from language_guide.pdf (Linden Lab, 2003) + sl-basics.pdf

## Types
LSL has 6 primitive types:
- integer: 32-bit signed (-2147483648 to 2147483647)
- float: 32-bit IEEE-754 single precision
- string: UTF-8 text, max 64KB
- key: UUID/UUID-like identifier for entities (e.g. key who = "abcd-...")
- vector: <x, y, z> — three floats
- rotation: <x, y, z, s> — quaternion
- list: Dynamic typed array (mixed types allowed)

## Constants (common)
- TRUE / FALSE (integer 1/0)
- NULL_KEY = ""
- ALL_SIDES = -1
- NULL_LOCAL = <0,0,0>
- ZERO_ROTATION = <0,0,0,1>
- STATUS_PHYSICS = 1
- STATUS_ROTATE_X = 2
- AGENT = 1 (llDetectedType)
- ACTIVE = 2
- PASSIVE = 4
- SCRIPTED = 8

## Categories

### Prim/Object Manipulation
llSetScale(vector scale); Sets object scale (X,Y,Z in meters)
llGetScale(void); Returns object scale vector
llSetColor(vector color, integer face); Sets face color (RGB 0-1). ALL_SIDES=-1
llGetColor(integer face); Returns RGB color of face
llSetPos(vector pos); Move object to region coordinates
llGetPos(void); Returns object position vector
llSetRot(rotation rot); Set object rotation
llGetRot(void); Returns object rotation
llSetText(string text, vector color, float alpha); Floating text above object
llSetTexture(string texture, integer face); Set texture from inventory
llSetAlpha(float alpha, integer face); Set transparency (0.0=invis, 1.0=solid)

### Rez/Create
llRezObject(string inventory, vector pos, vector vel, rotation rot, integer param);
  Creates object from inventory at pos with velocity vel and rotation rot.
  param available via llGetStartParameter() in on_rez event.
llDie(void); Delete the object containing this script
llCreateLink(key target, integer parent); Link this object to target

### Avatar/Agent
llSay(integer channel, string text); Chat on channel (0=public, heard 20m)
llShout(integer channel, string text); Shout on channel (0=public, heard 100m)
llWhisper(integer channel, string text); Whisper (heard 10m)
llInstantMessage(key user, string message); Send instant message
llAttachToAvatar(key avatar, integer attachment); Attach to avatar point
llDetachFromAvatar(void); Detach from avatar
llSitTarget(vector offset, rotation rot); Set sit location
llTeleportAgentHome(key id); TP avatar to home
llUnSit(key avatar); Unsit avatar
llGetAgentSize(key id); Returns <width, depth, height> of avatar

### Inventory
llGiveInventory(key destination, string inventory); Give inventory item
llRemoveInventory(string inventory); Remove from inventory
llGetInventoryNumber(integer type); Count items of type
llGetInventoryName(integer type, integer number); Get name by index
llAllowInventoryDrop(integer add); Allow non-owner to drop items

### Movement/Physics
llApplyImpulse(vector force, integer local); Apply force (local or global)
llSetBuoyancy(float buoyancy); 0=none, <1=sink, 1=float, >1=rises
llSetHoverHeight(float height, integer water, float tau); Damped hover
llMoveToTarget(vector target, float tau); Damped movement to target
llStopMoveToTarget(void); Stop damped movement
llSetForce(vector force, integer local); Continuous force
llSetTorque(vector torque, integer local); Continuous torque
llGroundRepel(float height, integer water, float tau); Keep above ground/water

### Animation
llStartAnimation(string anim); Start animation on avatar
llStopAnimation(string anim); Stop animation
llGetAnimation(key id); Get current playing animation name
llRequestPermissions(key avatar, integer perm); Request avatar permission
llTakeControls(integer controls, integer accept, integer level, integer range); Take keyboard controls

### Sensing
llSensor(string name, key id, integer type, float range, float arc); Single scan
llSensorRepeat(string name, key id, integer type, float range, float arc, float rate); Repeating scan
llSensorRemove(void); Stop sensor

### Listen/Comms
llListen(integer channel, string name, key id, string msg); Register listen callback, returns handle
llListenControl(integer number, integer active); Enable/disable listen
llListenRemove(integer number); Remove listen callback
llDialog(key avatar, string message, list buttons, integer channel); Dialog with up to 12 buttons
llEmail(string address, string subject, string message); Send email

### Vehicles
llSetVehicleType(integer type); VEHICLE_TYPE_NONE/CAR/BOAT/AIRPLANE/etc
llSetVehicleFloatParam(integer param, float value); Vehicle float parameter
llSetVehicleVectorParam(integer param, vector value); Vehicle vector parameter
llSetVehicleFlags(integer flags); Set vehicle flags
llRemoveVehicleFlags(integer flags); Clear vehicle flags

### HTTP/Dataserver
llHTTPRequest(string url, list parameters, string body); HTTP request -> http_response event
llRequestAgentData(key id, integer data); Query avatar data -> dataserver event
llRequestInventoryData(string name); Request inventory item data

### Terrain/Land
llGround(vector offset); Ground height at object position + offset
llGroundSlope(vector offset); Slope vector
llGroundNormal(vector offset); Surface normal
llGroundContour(vector offset); Contour vector
llOverMyLand(key id); TRUE if id is over land owned by object owner
llModifyLand(integer action, integer size); Modify terrain

### Textures
llSetTextureAnim(integer mode, integer face, integer sizex, integer sizey, float start, float length, float rate); Animate texture
llScaleTexture(float scale_s, float scale_t, integer face); Set scale
llOffsetTexture(float offset_s, float offset_t, integer face); Set offset
llRotateTexture(float radians, integer face); Set rotation

### Timing/State
llSetTimerEvent(float sec); Start timer (0=off). Triggers timer event
llSleep(float sec); Sleep (non-physical blocking)
llResetScript(void); Reset this script
llResetTime(void); Reset script timer
llGetTime(void); Seconds since script start
llGetFreeMemory(void); Available heap bytes
llGetScriptName(void); Name of this script

### Math
llSin(float theta); llCos(float theta); llTan(float theta); angles in radians
llAbs(integer val); llFabs(float val); Absolute value
llFloor(float val); llCeil(float val); llRound(float val);
llPow(float base, float exp); llSqrt(float val);
llVecNorm(vector v); llVecDist(vector a, vector b); llVecMag(vector v);
llRot2Euler(rotation rot); llEuler2Rot(vector vec); Rotation/Euler conversion
llAxisAngle2Rot(vector axis, float angle); Rotation from axis+angle
llRotBetween(vector a, vector b); Shortest rotation between vectors
llAngleBetween(rotation a, rotation b); Angle between rotations
llFrand(float mag); Random float [0, mag)

### Particle Systems
llParticleSystem(list parameters); Create particles (PSYS_PART_* constants)
llMakeExplosion/llMakeFire/llMakeSmoke/llMakeFountain(...) Particle effects

### Other
llSetStatus(integer status, integer value); STATUS_PHYSICS, STATUS_ROTATE_X etc
llSetDamage(float damage); Damage on collision
llGetEnergy(void); Energy percentage (0.0-1.0)
llGetOwner(void); Owner key
llGetOwnerKey(key id); Owner of object
llKey2Name(key id); Name from key
llGetRegionName(void); Region name
llGetRegionFPS(void); Region FPS
llGetSunDirection(void); Sun direction vector
llCloud(vector offset); Cloud density
llWind(vector offset); Wind velocity
llGetCenterOfMass(void); Center of mass
llGetTorque(void); Current torque
llGetAccel(void); Current acceleration
llGetVel(void); Current velocity

### Link/Group
llMessageLinked(integer linknum, integer num, string str, key id); Send to linked objects
llGetLinkNumber(void); Returns link number (0=none, 1=root, 2=first child...)
llBreakLink(integer linknum); Delink
llBreakAllLinks(void); Break all links
llCreateLink(key target, integer parent); Create link
llGetLinkKey(integer linknum); Key of linked object
llGetLinkName(integer linknum); Name of linked object
llSetLinkColor(integer linknum, vector color, integer face); Set color of linked object

### Notecard/Data
llGetNotecardLine(string name, integer line); Async read notecard -> dataserver event
llGetNextEmail(string address, string subject); Get next waiting email

### Camera (for seated avatars)
llSetCameraAtOffset(vector offset); Set camera look-at offset
llSetCameraEyeOffset(vector offset); Set camera eye offset

### Deprecated/Special
llRemoteLoadScript(key target, string name, integer running, integer param); Copy script to target
llPreloadSound(string sound); Preload sound for nearby viewers
llCollisionSound(string impact_sound, float impact_volume); Override collision sounds
llCollisionSprite(string impact_sprite); Override collision sprites
llPassCollisions(integer pass); Pass collisions to parent
llPassTouches(integer pass); Pass touches to parent
llLookAt/llRotLookAt/llPointAt(vector target, ...); Point/look at target
llStopLookAt/llStopPointAt/llStopAnimation/llStopSound/llStopMoveToTarget(); Stop actions
