// ========================================================================
// ARIADNE PARTICLE SYSTEM v1
// ========================================================================
// LSL Particle System generator for OpenSim.
//
// CHAT COMMANDS (channel 997):
//   !preset <name>   - Apply particle preset
//   !on             - Enable particles
//   !off            - Disable particles (clear)
//   !menu           - Show dialog menu
//   !list           - List available presets
//   !info           - Show current settings
//
// PRESETS AVAILABLE:
//   fire, smoke, smoke_light, fountain, bubble, sparkle
//   rain, snow, leaf, dust, magic, heart
//   star, cloud, flame, ember, aura, vortex
//
// Particle parameters controlled:
//   - Pattern (0-4): PSTEMIT_PATTERN_*
//   - Count, Intervals
//   - Life, Size, Velocity, Acceleration
//   - Color, Alpha (fade)
//   - Texture, Omega (spin)
// ========================================================================

integer gChatChannel = 997;
integer gMenuChannel = -8997;

integer gEnabled = FALSE;
list gCurrentPS = [];

// ========================================================================
default
{
    state_entry()
    {
        llOwnerSay("=== PARTICLE v1 READY ===");
        llOwnerSay("Say '!997 list' for presets");
        llOwnerSay("Say '!997 !preset <name>' to apply");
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
// PARTICLE CONSTANTS (PSYS_PART_*)
// ========================================================================

// Patterns
integer PSTEMIT_PATTERN = 0;
integer PATTYPE_EXPLODE = 1;
integer PATTYPE_ANGLE = 2;
integer PATTYPE_ANGLE_CONE = 4;

// Flags (PSYS_PART_*)
integer PARTICLE_FLAGS = 16;
integer PAT_TRAIL = 1;           // PSYS_PART_TRAIL
integer PAT_EMISSIVE = 2048;    // PSYS_PART_EMISSIVE
integer PAT_BACKLIGHT = 8192;    // PSYS_PART_BACKLIGHT
integer PAT_BEAM = 16384;        // PSYS_PART_BEAM
integer PAT_WIND = 256;         // PSYS_PART_WIND
integer PAT_INTERP_COLOR = 2;    // PSYS_PART_INTERP_COLOR
integer PAT_INTERP_SCALE = 4;    // PSYS_PART_INTERP_SCALE
integer PAT_BOUNCE = 8;         // PSYS_PART_BOUNCE
integer PAT_DEF = 0;             // PSYS_PART_DEFAULT

// Properties (indices into llParticleSystem list)
integer PSYS_SRC_PATTERN = 0;
integer PSYS_SRC_BURST_RATE = 3;
integer PSYS_SRC_BURST_PART_COUNT = 4;
integer PSYS_SRC_BURST_RADIUS = 18;
integer PSYS_SRC_MAX_AGE = 2;
integer PSYS_SRC_ACCEL = 7;
integer PSYS_SRC_OMEGA = 21;
integer PSYS_SRC_ANGLE_BEGIN = 19;
integer PSYS_SRC_ANGLE_END = 20;

integer PSYS_PART_START_COLOR = 10;
integer PSYS_PART_END_COLOR = 11;
integer PSYS_PART_START_ALPHA = 12;
integer PSYS_PART_END_ALPHA = 13;
integer PSYS_PART_START_SCALE = 14;
integer PSYS_PART_END_SCALE = 15;
integer PSYS_PART_MAX_AGE = 6;
integer PSYS_SRC_TEXTURE = 8;
integer PSYS_VELOCITY_OFFSET = 9;

// ========================================================================
// PRESETS
// ========================================================================

list makeFire()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 8.0,
        PSYS_SRC_BURST_PART_COUNT, 15,
        PSYS_SRC_MAX_AGE, 2.0,
        PSYS_PART_MAX_AGE, 2.0,
        PSYS_SRC_ACCEL, <0.0, 0.0, 2.0>,
        PSYS_PART_START_COLOR, <1.0, 0.8, 0.2, 1.0>,
        PSYS_PART_END_COLOR, <1.0, 0.1, 0.0, 0.0>,
        PSYS_PART_START_ALPHA, 1.0,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.5, 0.5, 1.0>,
        PSYS_PART_END_SCALE, <0.2, 0.2, 1.0>,
        PSYS_SRC_TEXTURE, "5748decc-f629-461c-9a36-a4f2c2e2b086",  // Default fire texture
        PARTICLE_FLAGS, PAT_EMISSIVE | PAT_INTERP_COLOR | PAT_INTERP_SCALE,
        PSYS_SRC_OMEGA, <0.0, 0.0, 0.0>
    ];
}

list makeSmoke()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 5.0,
        PSYS_SRC_BURST_PART_COUNT, 8,
        PSYS_SRC_MAX_AGE, 4.0,
        PSYS_PART_MAX_AGE, 4.0,
        PSYS_SRC_ACCEL, <0.0, 0.0, 0.5>,
        PSYS_PART_START_COLOR, <0.3, 0.3, 0.3, 0.8>,
        PSYS_PART_END_COLOR, <0.1, 0.1, 0.1, 0.0>,
        PSYS_PART_START_ALPHA, 0.6,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.8, 0.8, 1.0>,
        PSYS_PART_END_SCALE, <2.0, 2.0, 1.0>,
        PSYS_SRC_TEXTURE, "8f8d27d2-ac3a-4d3c-b1a8-1d2c0e24a1ba",  // Smoke
        PARTICLE_FLAGS, PAT_INTERP_COLOR | PAT_INTERP_SCALE | PAT_WIND,
        PSYS_SRC_OMEGA, <0.0, 0.0, 0.1>
    ];
}

list makeFountain()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 10.0,
        PSYS_SRC_BURST_PART_COUNT, 20,
        PSYS_SRC_MAX_AGE, 0.0,
        PSYS_PART_MAX_AGE, 3.0,
        PSYS_SRC_ACCEL, <0.0, 0.0, -1.5>,
        PSYS_PART_START_COLOR, <0.8, 0.9, 1.0, 1.0>,
        PSYS_PART_END_COLOR, <0.4, 0.7, 1.0, 0.5>,
        PSYS_PART_START_ALPHA, 1.0,
        PSYS_PART_END_ALPHA, 0.3,
        PSYS_PART_START_SCALE, <0.2, 0.2, 1.0>,
        PSYS_PART_END_SCALE, <0.3, 0.3, 1.0>,
        PSYS_SRC_TEXTURE, "7958b1b0-7e95-4de4-9e8e-bc9e0aa0b6a5",  // Water drop
        PARTICLE_FLAGS, PAT_INTERP_COLOR | PAT_BOUNCE | PAT_WIND,
        PSYS_SRC_OMEGA, <0.0, 0.0, 0.0>
    ];
}

list makeBubble()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 15.0,
        PSYS_SRC_BURST_PART_COUNT, 5,
        PSYS_SRC_MAX_AGE, 3.0,
        PSYS_PART_MAX_AGE, 5.0,
        PSYS_SRC_ACCEL, <0.0, 0.0, 0.3>,
        PSYS_PART_START_COLOR, <0.7, 0.9, 1.0, 0.6>,
        PSYS_PART_END_COLOR, <0.9, 0.95, 1.0, 0.0>,
        PSYS_PART_START_ALPHA, 0.5,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.15, 0.15, 1.0>,
        PSYS_PART_END_SCALE, <0.4, 0.4, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",  // Blank
        PARTICLE_FLAGS, PAT_INTERP_COLOR | PAT_INTERP_SCALE | PAT_BOUNCE | PAT_WIND,
        PSYS_SRC_OMEGA, <0.0, 0.0, 0.0>
    ];
}

list makeSparkle()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_EXPLODE,
        PSYS_SRC_BURST_RATE, 3.0,
        PSYS_SRC_BURST_PART_COUNT, 30,
        PSYS_SRC_MAX_AGE, 0.0,
        PSYS_PART_MAX_AGE, 1.5,
        PSYS_SRC_ACCEL, <0.0, 0.0, 0.0>,
        PSYS_PART_START_COLOR, <1.0, 1.0, 0.8, 1.0>,
        PSYS_PART_END_COLOR, <1.0, 0.5, 0.2, 0.0>,
        PSYS_PART_START_ALPHA, 1.0,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.1, 0.1, 1.0>,
        PSYS_PART_END_SCALE, <0.05, 0.05, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_EMISSIVE | PAT_INTERP_COLOR | PAT_TRAIL,
        PSYS_SRC_OMEGA, <0.0, 0.0, 3.0>
    ];
}

list makeMagic()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 15.0,
        PSYS_SRC_BURST_PART_COUNT, 25,
        PSYS_SRC_MAX_AGE, 2.0,
        PSYS_PART_MAX_AGE, 3.0,
        PSYS_SRC_ACCEL, <0.0, 0.0, 0.2>,
        PSYS_PART_START_COLOR, <0.8, 0.4, 1.0, 1.0>,
        PSYS_PART_END_COLOR, <0.2, 0.8, 1.0, 0.0>,
        PSYS_PART_START_ALPHA, 1.0,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.2, 0.2, 1.0>,
        PSYS_PART_END_SCALE, <0.5, 0.5, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_EMISSIVE | PAT_INTERP_COLOR | PAT_INTERP_SCALE,
        PSYS_SRC_OMEGA, <0.0, 0.0, 1.0>
    ];
}

list makeHeart()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 5.0,
        PSYS_SRC_BURST_PART_COUNT, 3,
        PSYS_SRC_MAX_AGE, 1.0,
        PSYS_PART_MAX_AGE, 2.5,
        PSYS_SRC_ACCEL, <0.0, 0.0, 0.5>,
        PSYS_PART_START_COLOR, <1.0, 0.2, 0.4, 1.0>,
        PSYS_PART_END_COLOR, <1.0, 0.1, 0.3, 0.0>,
        PSYS_PART_START_ALPHA, 1.0,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.3, 0.3, 1.0>,
        PSYS_PART_END_SCALE, <0.1, 0.1, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_EMISSIVE | PAT_INTERP_COLOR | PAT_INTERP_SCALE,
        PSYS_SRC_OMEGA, <0.0, 0.0, 0.0>
    ];
}

list makeStar()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_EXPLODE,
        PSYS_SRC_BURST_RATE, 2.0,
        PSYS_SRC_BURST_PART_COUNT, 40,
        PSYS_SRC_MAX_AGE, 0.0,
        PSYS_PART_MAX_AGE, 2.0,
        PSYS_SRC_ACCEL, <0.0, 0.0, 0.0>,
        PSYS_PART_START_COLOR, <1.0, 1.0, 0.6, 1.0>,
        PSYS_PART_END_COLOR, <1.0, 0.8, 0.4, 0.0>,
        PSYS_PART_START_ALPHA, 1.0,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.15, 0.15, 1.0>,
        PSYS_PART_END_SCALE, <0.1, 0.1, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_EMISSIVE | PAT_INTERP_COLOR | PAT_TRAIL,
        PSYS_SRC_OMEGA, <0.0, 0.0, 2.0>
    ];
}

list makeCloud()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 3.0,
        PSYS_SRC_BURST_PART_COUNT, 10,
        PSYS_SRC_MAX_AGE, 5.0,
        PSYS_PART_MAX_AGE, 6.0,
        PSYS_SRC_ACCEL, <0.1, 0.0, 0.0>,
        PSYS_PART_START_COLOR, <0.95, 0.95, 1.0, 0.5>,
        PSYS_PART_END_COLOR, <0.9, 0.9, 0.95, 0.0>,
        PSYS_PART_START_ALPHA, 0.4,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <1.5, 1.5, 1.0>,
        PSYS_PART_END_SCALE, <3.0, 3.0, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_INTERP_COLOR | PAT_INTERP_SCALE | PAT_WIND,
        PSYS_SRC_OMEGA, <0.0, 0.0, 0.05>
    ];
}

list makeRain()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE,
        PSYS_SRC_BURST_RATE, 30.0,
        PSYS_SRC_BURST_PART_COUNT, 50,
        PSYS_SRC_MAX_AGE, 0.0,
        PSYS_PART_MAX_AGE, 1.0,
        PSYS_SRC_ACCEL, <0.0, 0.0, -5.0>,
        PSYS_PART_START_COLOR, <0.6, 0.7, 0.9, 0.7>,
        PSYS_PART_END_COLOR, <0.5, 0.6, 0.8, 0.5>,
        PSYS_PART_START_ALPHA, 0.6,
        PSYS_PART_END_ALPHA, 0.4,
        PSYS_PART_START_SCALE, <0.05, 0.5, 1.0>,
        PSYS_PART_END_SCALE, <0.05, 0.3, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_BOUNCE,
        PSYS_SRC_OMEGA, <0.0, 0.0, 0.0>,
        PSYS_SRC_ANGLE_BEGIN, 0.0,
        PSYS_SRC_ANGLE_END, 0.0
    ];
}

list makeSnow()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 10.0,
        PSYS_SRC_BURST_PART_COUNT, 30,
        PSYS_SRC_MAX_AGE, 2.0,
        PSYS_PART_MAX_AGE, 4.0,
        PSYS_SRC_ACCEL, <0.2, 0.0, -0.3>,
        PSYS_PART_START_COLOR, <1.0, 1.0, 1.0, 1.0>,
        PSYS_PART_END_COLOR, <1.0, 1.0, 1.0, 0.5>,
        PSYS_PART_START_ALPHA, 0.8,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.15, 0.15, 1.0>,
        PSYS_PART_END_SCALE, <0.1, 0.1, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_WIND | PAT_INTERP_SCALE,
        PSYS_SRC_OMEGA, <0.1, 0.0, 0.0>
    ];
}

list makeLeaf()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 5.0,
        PSYS_SRC_BURST_PART_COUNT, 8,
        PSYS_SRC_MAX_AGE, 3.0,
        PSYS_PART_MAX_AGE, 5.0,
        PSYS_SRC_ACCEL, <0.3, 0.0, -0.2>,
        PSYS_PART_START_COLOR, <0.4, 0.8, 0.2, 1.0>,
        PSYS_PART_END_COLOR, <0.6, 0.3, 0.1, 0.0>,
        PSYS_PART_START_ALPHA, 1.0,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.3, 0.3, 1.0>,
        PSYS_PART_END_SCALE, <0.2, 0.2, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_INTERP_COLOR | PAT_WIND,
        PSYS_SRC_OMEGA, <0.2, 0.1, 0.3>
    ];
}

list makeDust()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 2.0,
        PSYS_SRC_BURST_PART_COUNT, 15,
        PSYS_SRC_MAX_AGE, 4.0,
        PSYS_PART_MAX_AGE, 6.0,
        PSYS_SRC_ACCEL, <0.0, 0.0, 0.0>,
        PSYS_PART_START_COLOR, <0.7, 0.6, 0.5, 0.3>,
        PSYS_PART_END_COLOR, <0.5, 0.4, 0.3, 0.0>,
        PSYS_PART_START_ALPHA, 0.2,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.1, 0.1, 1.0>,
        PSYS_PART_END_SCALE, <0.2, 0.2, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_WIND | PAT_INTERP_SCALE,
        PSYS_SRC_OMEGA, <0.0, 0.0, 0.0>
    ];
}

list makeFlame()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 20.0,
        PSYS_SRC_BURST_PART_COUNT, 10,
        PSYS_SRC_MAX_AGE, 0.0,
        PSYS_PART_MAX_AGE, 1.5,
        PSYS_SRC_ACCEL, <0.0, 0.0, 3.0>,
        PSYS_PART_START_COLOR, <1.0, 0.9, 0.3, 1.0>,
        PSYS_PART_END_COLOR, <1.0, 0.2, 0.0, 0.0>,
        PSYS_PART_START_ALPHA, 1.0,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.2, 0.2, 1.0>,
        PSYS_PART_END_SCALE, <0.1, 0.1, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_EMISSIVE | PAT_INTERP_COLOR,
        PSYS_SRC_OMEGA, <0.0, 0.0, 0.0>
    ];
}

list makeEmber()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_EXPLODE,
        PSYS_SRC_BURST_RATE, 1.0,
        PSYS_SRC_BURST_PART_COUNT, 50,
        PSYS_SRC_MAX_AGE, 0.0,
        PSYS_PART_MAX_AGE, 3.0,
        PSYS_SRC_ACCEL, <0.0, 0.0, 1.0>,
        PSYS_PART_START_COLOR, <1.0, 0.6, 0.1, 1.0>,
        PSYS_PART_END_COLOR, <0.8, 0.2, 0.0, 0.0>,
        PSYS_PART_START_ALPHA, 1.0,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.08, 0.08, 1.0>,
        PSYS_PART_END_SCALE, <0.02, 0.02, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_EMISSIVE | PAT_INTERP_COLOR | PAT_TRAIL,
        PSYS_SRC_OMEGA, <0.0, 0.0, 5.0>
    ];
}

list makeAura()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 30.0,
        PSYS_SRC_BURST_PART_COUNT, 40,
        PSYS_SRC_MAX_AGE, 0.5,
        PSYS_PART_MAX_AGE, 1.5,
        PSYS_SRC_ACCEL, <0.0, 0.0, -1.0>,
        PSYS_PART_START_COLOR, <0.6, 0.3, 1.0, 0.8>,
        PSYS_PART_END_COLOR, <0.2, 0.8, 0.9, 0.0>,
        PSYS_PART_START_ALPHA, 0.6,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.1, 0.1, 1.0>,
        PSYS_PART_END_SCALE, <0.4, 0.4, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_EMISSIVE | PAT_INTERP_COLOR | PAT_INTERP_SCALE,
        PSYS_SRC_OMEGA, <0.0, 0.0, 2.0>
    ];
}

list makeVortex()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 40.0,
        PSYS_SRC_BURST_PART_COUNT, 50,
        PSYS_SRC_MAX_AGE, 0.0,
        PSYS_PART_MAX_AGE, 3.0,
        PSYS_SRC_ACCEL, <0.0, 0.0, 0.5>,
        PSYS_PART_START_COLOR, <0.3, 0.8, 1.0, 0.9>,
        PSYS_PART_END_COLOR, <0.1, 0.5, 0.8, 0.0>,
        PSYS_PART_START_ALPHA, 0.8,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <0.1, 0.1, 1.0>,
        PSYS_PART_END_SCALE, <0.2, 0.2, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_INTERP_COLOR | PAT_INTERP_SCALE | PAT_WIND,
        PSYS_SRC_OMEGA, <0.0, 0.0, 10.0>
    ];
}

list makeSmokeLight()
{
    return [
        PSYS_SRC_PATTERN, PATTYPE_ANGLE_CONE,
        PSYS_SRC_BURST_RATE, 3.0,
        PSYS_SRC_BURST_PART_COUNT, 5,
        PSYS_SRC_MAX_AGE, 5.0,
        PSYS_PART_MAX_AGE, 6.0,
        PSYS_SRC_ACCEL, <0.0, 0.0, 0.3>,
        PSYS_PART_START_COLOR, <0.5, 0.5, 0.5, 0.3>,
        PSYS_PART_END_COLOR, <0.3, 0.3, 0.3, 0.0>,
        PSYS_PART_START_ALPHA, 0.2,
        PSYS_PART_END_ALPHA, 0.0,
        PSYS_PART_START_SCALE, <1.0, 1.0, 1.0>,
        PSYS_PART_END_SCALE, <2.5, 2.5, 1.0>,
        PSYS_SRC_TEXTURE, "00000000-0000-0000-0000-000000000001",
        PARTICLE_FLAGS, PAT_BACKLIGHT | PAT_INTERP_SCALE | PAT_WIND,
        PSYS_SRC_OMEGA, <0.0, 0.0, 0.05>
    ];
}

// ========================================================================
// MENU
// ========================================================================
showMenu(key user)
{
    list buttons = [
        "Fire", "Smoke", "Fountain",
        "Bubble", "Sparkle", "Magic",
        "Heart", "Star", "Cloud",
        "Rain", "Snow", "Leaf",
        "Dust", "Flame", "Ember",
        "Aura", "Vortex", "[Off]"
    ];
    llDialog(user, "PARTICLE v1\nSelect preset:", buttons, gMenuChannel);
}

handleMenu(key user, string choice)
{
    if (choice == "[Off]") {
        disableParticles();
        llOwnerSay("Particles OFF");
        return;
    }
    
    list presets = ["Fire", "Smoke", "Fountain", "Bubble", "Sparkle",
                    "Magic", "Heart", "Star", "Cloud", "Rain", "Snow",
                    "Leaf", "Dust", "Flame", "Ember", "Aura", "Vortex"];
    
    integer idx = llListFindList(presets, [choice]);
    if (idx >= 0) {
        string presetName = llToLower(choice);
        applyPreset(presetName, user);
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
    
    if (cmd == "preset" || cmd == "p") {
        string presetName = llList2String(args, 1);
        if (presetName == "") {
            llOwnerSay("Usage: !preset <name> - try: fire, smoke, fountain, sparkle, etc.");
        } else {
            applyPreset(presetName, user);
        }
    }
    else if (cmd == "on") {
        if (gCurrentPS != []) {
            llParticleSystem(gCurrentPS);
            gEnabled = TRUE;
            llOwnerSay("Particles ON");
        } else {
            llOwnerSay("No preset loaded. Use !preset first.");
        }
    }
    else if (cmd == "off") {
        disableParticles();
        llOwnerSay("Particles OFF");
    }
    else if (cmd == "menu") {
        showMenu(user);
    }
    else if (cmd == "list" || cmd == "l") {
        listPresets(user);
    }
    else if (cmd == "info" || cmd == "i") {
        showInfo(user);
    }
    else if (cmd == "help" || cmd == "h") {
        showHelp(user);
    }
    else {
        llOwnerSay("Unknown: " + cmd + " - !help for commands");
    }
}

// ========================================================================
// PRESET APPLICATION
// ========================================================================
applyPreset(string name, key user)
{
    list ps = [];
    string presetName = name;
    
    if (presetName == "fire") ps = makeFire();
    else if (presetName == "smoke") ps = makeSmoke();
    else if (presetName == "smoke_light") ps = makeSmokeLight();
    else if (presetName == "fountain") ps = makeFountain();
    else if (presetName == "bubble") ps = makeBubble();
    else if (presetName == "sparkle") ps = makeSparkle();
    else if (presetName == "magic") ps = makeMagic();
    else if (presetName == "heart") ps = makeHeart();
    else if (presetName == "star") ps = makeStar();
    else if (presetName == "cloud") ps = makeCloud();
    else if (presetName == "rain") ps = makeRain();
    else if (presetName == "snow") ps = makeSnow();
    else if (presetName == "leaf") ps = makeLeaf();
    else if (presetName == "dust") ps = makeDust();
    else if (presetName == "flame") ps = makeFlame();
    else if (presetName == "ember") ps = makeEmber();
    else if (presetName == "aura") ps = makeAura();
    else if (presetName == "vortex") ps = makeVortex();
    else {
        llOwnerSay("Unknown preset: " + name);
        llOwnerSay("Try: fire, smoke, fountain, bubble, sparkle, magic, heart, star, cloud, rain, snow, leaf, dust, flame, ember, aura, vortex");
        return;
    }
    
    gCurrentPS = ps;
    llParticleSystem(ps);
    gEnabled = TRUE;
    llOwnerSay("Applied preset: " + presetName);
}

disableParticles()
{
    llParticleSystem([]);
    gEnabled = FALSE;
}

listPresets(key user)
{
    llOwnerSay("=== PARTICLE PRESETS ===");
    llOwnerSay("Fire Effects: fire, flame, ember, smoke, smoke_light");
    llOwnerSay("Water Effects: fountain, bubble, rain");
    llOwnerSay("Nature Effects: snow, leaf, cloud, dust");
    llOwnerSay("Magic Effects: sparkle, magic, star, heart, aura, vortex");
    llOwnerSay("Use: !preset <name> or touch for menu");
}

showInfo(key user)
{
    if (gEnabled) {
        llOwnerSay("Particles: ON");
        llOwnerSay("Say !preset <name> to change");
    } else {
        llOwnerSay("Particles: OFF");
        llOwnerSay("Say !preset <name> or !on");
    }
}

showHelp(key user)
{
    llOwnerSay("=== PARTICLE v1 HELP ===");
    llOwnerSay("!preset <name> - Apply preset");
    llOwnerSay("!on - Enable particles");
    llOwnerSay("!off - Disable particles");
    llOwnerSay("!list - List presets");
    llOwnerSay("!info - Status");
    llOwnerSay("Touch for menu");
}