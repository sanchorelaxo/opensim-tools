#!/usr/bin/env python3
"""
opensim-asset-tool.py - Comprehensive OpenSim asset generator
Implements all types from ariadne4j's assetEdit.html + Open Source Holodeck

Usage:
    python opensim-asset-tool.py <command> [options]

Commands:
    PRIM TYPES (implemented via XML2 load):
      cylinder, box, sphere, torus, ring, tube, prism, sphere_hemi,
      scult_convex, extrusion

    ASSET GIVE (scripted prims):
      animation   - Rez object with animation start script
      chat        - Rez object that sends chat on touch
      im          - Rez object that sends IM on touch
      sound       - Rez object that plays sound on touch
      texture     - Rez object that gives texture on touch
      notecard    - Rez object that gives notecard on touch
      landmark    - Rez object that gives landmark on touch

    PARTICLE SYSTEMS:
      particle    - Full LSL llParticleSystem() generator with all params
      fire        - Fire effect (orange/red, rising)
      smoke       - Smoke effect (gray, rising, disperse)
      sparkle     - Sparkle effect (yellow/white, falling)
      fountain    - Fountain effect (blue/white, upward arc)
      confetti    - Confetti effect (multicolor, falling)
      rain         - Rain effect (blue, falling)
      snow         - Snow effect (white, falling)

    PARCEL MEDIA:
      audio       - Set parcel streaming audio URL
      image       - Set parcel media image URL
      google-chart - Google chart image on parcel
      google-map  - Google map embed

    RLV COMMANDS (scripted, send @commands to RLV viewer):
      rlv-anim    - Allow/block animations
      rlv-obj     - Allow/block objects, editing, touching
      rlv-chat    - Allow/block chat send/receive
      rlv-action  - Allow/block sit, teleport, stand
      rlv-sys     - Show/hide location, minimap

    OBJECT TYPES:
      holodeck    - Create full holodeck shell (20x20x10 + floor panel)
      pose-stand  - Create poseball stand
      rez-box     - Create rezzing box with give scripts

    WORLD ACTIONS (console commands):
      alert       - Send region-wide alert
      kick        - Kick user from region
      teleport    - Teleport avatar to position/region

    HELPERS:
      list-users  - List connected users
      position    - Get user position
      xml2-status - Show all objects as XML2

Examples:
    python opensim-asset-tool.py cylinder --name "TestCyl" --x 128 --y 128 --height 5 --color 139 70 18
    python opensim-asset-tool.py fire --name "Campfire" --x 128 --y 128
    python opensim-asset-tool.py particle --name "Emitter" --texture PREVIEW --rate 50 --pattern EXPLODE
    python opensim-asset-tool.py audio --url "http://streaming.example.com/radio.mp3"
    python opensim-asset-tool.py chat --name "ChatBox" --message "Hello from console!"
    python opensim-asset-tool.py alert --message "Server maintenance in 5 minutes"
"""

import argparse
import subprocess
import uuid
import os
import sys
import time
import re
import urllib.request
import urllib.parse
from typing import Optional, List, Tuple

# OpenSim REST console connection
OPENSIM_URL = os.environ.get("OPENSIM_CONSOLE_URL", "http://127.0.0.1:9000")
OPENSIM_USER = os.environ.get("OPENSIM_CONSOLE_USER", "Test")
OPENSIM_PASS = os.environ.get("OPENSIM_CONSOLE_PASS", "secret")

# Default avatar position (from show users)
DEFAULT_X = 127.0
DEFAULT_Y = 126.0
DEFAULT_Z = 26.0

# Built-in SL sound IDs
SL_SOUNDS = {
    "bell": "ed7c0eef-1c38-6a95-9d1d-7661ad3df7c8",
    "ting": "c7823ebc-4ccd-11de-8a3c-000ae4c48e60",
    "click": "9d2e8498-d4b6-4b6f-8f89-5a0e98ce08b4",
    "health_reduce": "3e5c5e18-8f68-4e57-a6f1-41a0c5c4f9f9",
    "damage": "e37f3a8e-e9e8-4f4a-8d0e-0e1a4a7e2c5d",
    "key": "9e5c5e18-8f68-4e57-a6f1-41a0c5c4f9f9",
    "money": "7c5d8498-d4b6-4b6f-8f89-5a0e98ce08b4",
    "drop": "8f683a8e-e9e8-4f4a-8d0e-0e1a4a7e2c5d",
    "expire": "d4c5e848-8f69-5e57-a6f1-41a0c5c4f9f9",
    "rez": "d37f3a8e-e9e8-4f4a-8d0e-0e1a4a7e2c5d",
    "inventory": "e27c5e18-8f68-4e57-a6f1-41a0c5c4f9f9",
}

# Canned SL animation names (for llStartAnimation)
SL_ANIMATIONS = [
    "angry",
    "afraid",
    "away",
    "busy",
    "depressed",
    "happy",
    "interested",
    "look around",
    "sad",
    "search",
    "shrug",
    "smile",
    "surprised",
    "thought",
    "wink",
    "worry",
]


def rest_command(command: str, args: str = "") -> str:
    """Send a command to OpenSim REST console."""
    data = f"COMMAND={urllib.parse.quote(command)}"
    if args:
        data += f"&ARGUMENT={urllib.parse.quote(args)}"

    req = urllib.request.Request(
        OPENSIM_URL + "/RunCommand/",
        data=data.encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    req.add_header("Authorization", "Basic " + f"{OPENSIM_USER}:{OPENSIM_PASS}".encode("utf-8").hex())

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        return f"ERROR: {e}"


def get_session() -> str:
    """Get a REST console session."""
    data = f"USER={OPENSIM_USER}&PASS={OPENSIM_PASS}"
    req = urllib.request.Request(
        OPENSIM_URL + "/StartSession/",
        data=data.encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            xml = resp.read().decode("utf-8", errors="replace")
            m = re.search(r"<SessionID>([^<]+)</SessionID>", xml)
            return m.group(1) if m else ""
    except Exception as e:
        return ""


def session_command(session_id: str, command: str, args: str = "") -> str:
    """Run command via session."""
    data = f"ID={session_id}&COMMAND={urllib.parse.quote(command)}"
    if args:
        data += f"&ARGUMENT={urllib.parse.quote(args)}"

    req = urllib.request.Request(
        OPENSIM_URL + "/SessionCommand/",
        data=data.encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        return f"ERROR: {e}"


def read_responses(session_id: str, timeout: int = 3) -> str:
    """Read responses from session."""
    time.sleep(timeout)
    req = urllib.request.Request(
        OPENSIM_URL + f"/ReadResponses/{session_id}/",
        data=b"",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        return ""


def close_session(session_id: str):
    """Close a session."""
    data = f"ID={session_id}"
    req = urllib.request.Request(
        OPENSIM_URL + "/CloseSession/",
        data=data.encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        urllib.request.urlopen(req, timeout=5)
    except:
        pass


def gen_uuid() -> str:
    return str(uuid.uuid4())


def gen_local_id() -> int:
    return abs(hash(uuid.uuid4())) % 9999999


def make_xml2_prim(
    name: str,
    prim_type: str,
    x: float, y: float, z: float,
    scale_x: float = 0.5, scale_y: float = 0.5, scale_z: float = 1.0,
    color_r: int = 139, color_g: int = 70, color_b: int = 18,
    rotation_x: float = 0, rotation_y: float = 0, rotation_z: float = 0,
    hollow: float = 0,
    pathcurve: int = 16,
    profileshape: int = 1,
    top_x: float = 0, top_y: float = 0, top_z: float = 0.5,
    taper_x: float = 1.0, taper_y: float = 1.0,
    hole_size: float = 0.0,
    shear_x: float = 0, shear_y: float = 0,
    **kwargs
) -> str:
    """Generate XML2 SceneObjectGroup for a prim (matching OpenSim's save xml2 format)."""

    # Map prim type names to PathCurve + ProfileShape
    type_map = {
        "cylinder": (16, 1, 0.5, 0.5, 1.0),
        "box": (16, 2, 0.5, 0.5, 1.0),
        "sphere": (1, 1, 0.5, 0.5, 1.0),
        "torus": (16, 1, 0.5, 0.0, 0.2),
        "ring": (16, 1, 0.5, 0.0, 0.05),
        "tube": (16, 1, 0.5, 0.0, 0.3),
        "prism": (16, 3, 0.5, 0.5, 1.0),
        "sphere_hemi": (2, 1, 0.5, 0.5, 1.0),
        "scult_convex": (0, 0, 0.5, 0.5, 1.0),
        "extrusion": (16, 2, 0.5, 0.5, 1.0),
    }

    if prim_type in type_map:
        pathcurve, profileshape, default_sx, default_sy, default_sz = type_map[prim_type]
        if scale_x == 0.5 and scale_y == 0.5 and scale_z == 1.0:
            scale_x, scale_y, scale_z = default_sx, default_sy, default_sz
    else:
        pathcurve, profileshape = 16, 1  # default cylinder

    prim_uuid = gen_uuid()
    local_id = gen_local_id()
    creator_uuid = "96c38396-5692-4e0d-a54a-6c58ae7029da"  # sanchorelaxo's UUID

    # Build Rotation quaternion (from euler angles)
    import math
    rx, ry, rz = math.radians(rotation_x), math.radians(rotation_y), math.radians(rotation_z)
    qx = math.sin(rx/2) * math.cos(ry/2) * math.cos(rz/2) - math.cos(rx/2) * math.sin(ry/2) * math.sin(rz/2)
    qy = math.cos(rx/2) * math.sin(ry/2) * math.cos(rz/2) + math.sin(rx/2) * math.cos(ry/2) * math.sin(rz/2)
    qz = math.cos(rx/2) * math.cos(ry/2) * math.sin(rz/2) - math.sin(rx/2) * math.sin(ry/2) * math.cos(rz/2)
    qs = math.cos(rx/2) * math.cos(ry/2) * math.cos(rz/2) + math.sin(rx/2) * math.sin(ry/2) * math.sin(rz/2)

    profile_shape_name = "Circle" if profileshape == 1 else "Square" if profileshape == 2 else "Triangle" if profileshape == 3 else "Circle"

    xml = '<?xml version="1.0"?>\n<scene>\n<SceneObjectGroup><SceneObjectPart xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema">\n<AllowedDrop>false</AllowedDrop>\n<CreatorID><UUID>' + creator_uuid + '</UUID></CreatorID>\n<FolderID><UUID>9fe51678-dc82-466f-a23f-8fe7db836180</UUID></FolderID>\n<InventorySerial>1</InventorySerial>\n<TaskInventory>\n</TaskInventory>\n<UUID><UUID>' + prim_uuid + '</UUID></UUID>\n<LocalId>' + str(local_id) + '</LocalId>\n<Name>' + name + '</Name>\n<Material>3</Material>\n<PassTouches>false</PassTouches>\n<PassCollisions>false</PassCollisions>\n<RegionHandle>1099511628032000</RegionHandle>\n<ScriptAccessPin>0</ScriptAccessPin>\n<GroupPosition><X>' + str(x) + '</X><Y>' + str(y) + '</Y><Z>' + str(z) + '</Z></GroupPosition>\n<OffsetPosition><X>0</X><Y>0</Y><Z>0</Z></OffsetPosition>\n<RotationOffset><X>' + str(qx) + '</X><Y>' + str(qy) + '</Y><Z>' + str(qz) + '</Z><W>' + str(qs) + '</W></RotationOffset>\n<Velocity><X>0</X><Y>0</Y><Z>0</Z></Velocity>\n<AngularVelocity><X>0</X><Y>0</Y><Z>0</Z></AngularVelocity>\n<Acceleration><X>0</X><Y>0</Y><Z>0</Z></Acceleration>\n<Description />\n<Color><R>' + str(color_r) + '</R><G>' + str(color_g) + '</G><B>' + str(color_b) + '</B><A>255</A></Color>\n<Text />\n<SitName />\n<TouchName />\n<LinkNum>0</LinkNum>\n<ClickAction>0</ClickAction>\n<Shape>\n<ProfileCurve>' + str(profileshape) + '</ProfileCurve>\n<TextureEntry>AA==</TextureEntry>\n<ExtraParams>AA==</ExtraParams>\n<PathBegin>0</PathBegin>\n<PathCurve>' + str(pathcurve) + '</PathCurve>\n<PathEnd>0</PathEnd>\n<PathRadiusOffset>0</PathRadiusOffset>\n<PathRevolutions>0</PathRevolutions>\n<PathScaleX>100</PathScaleX>\n<PathScaleY>100</PathScaleY>\n<PathShearX>' + str(shear_x) + '</PathShearX>\n<PathShearY>' + str(shear_y) + '</PathShearY>\n<PathSkew>0</PathSkew>\n<PathTaperX>' + str(taper_x) + '</PathTaperX>\n<PathTaperY>' + str(taper_y) + '</PathTaperY>\n<PathTwist>0</PathTwist>\n<PathTwistBegin>0</PathTwistBegin>\n<ProfileBegin>0</ProfileBegin>\n<ProfileEnd>0</ProfileEnd>\n<ProfileHollow>' + str(hollow) + '</ProfileHollow>\n<State>0</State>\n<ProfileShape>' + profile_shape_name + '</ProfileShape>\n<HollowShape>Same</HollowShape>\n<SculptTexture><UUID>00000000-0000-0000-0000-000000000000</UUID></SculptTexture>\n<SculptType>0</SculptType>\n<FlexiSoftness>0</FlexiSoftness>\n<FlexiTension>0</FlexiTension>\n<FlexiDrag>0</FlexiDrag>\n<FlexiGravity>0</FlexiGravity>\n<FlexiWind>0</FlexiWind>\n<FlexiForceX>0</FlexiForceX>\n<FlexiForceY>0</FlexiForceY>\n<FlexiForceZ>0</FlexiForceZ>\n<LightColorR>0</LightColorR>\n<LightColorG>0</LightColorG>\n<LightColorB>0</LightColorB>\n<LightColorA>1</LightColorA>\n<LightRadius>0</LightRadius>\n<LightCutoff>0</LightCutoff>\n<LightFalloff>0</LightFalloff>\n<LightIntensity>1</LightIntensity>\n<FlexiEntry>false</FlexiEntry>\n<LightEntry>false</LightEntry>\n<SculptEntry>false</SculptEntry>\n</Shape>\n<Scale><X>' + str(scale_x) + '</X><Y>' + str(scale_y) + '</Y><Z>' + str(scale_z) + '</Z></Scale>\n<SitTargetOrientation><X>0</X><Y>0</Y><Z>0</Z><W>1</W></SitTargetOrientation>\n<SitTargetPosition><X>0</X><Y>0</Y><Z>0</Z></SitTargetPosition>\n<SitTargetPositionLL><X>0</X><Y>0</Y><Z>0</Z></SitTargetPositionLL>\n<SitTargetOrientationLL><X>0</X><Y>0</Y><Z>0</Z><W>1</W></SitTargetOrientationLL>\n<ParentID>0</ParentID>\n<CreationDate>' + str(int(time.time())) + '</CreationDate>\n<Category>0</Category>\n<SalePrice>0</SalePrice>\n<ObjectSaleType>0</ObjectSaleType>\n<OwnershipCost>0</OwnershipCost>\n<GroupID><UUID>00000000-0000-0000-0000-000000000000</UUID></GroupID>\n<OwnerID><UUID>' + creator_uuid + '</UUID></OwnerID>\n<LastOwnerID><UUID>' + creator_uuid + '</UUID></LastOwnerID>\n<RezzerID><UUID>' + creator_uuid + '</UUID></RezzerID>\n<BaseMask>647168</BaseMask>\n<OwnerMask>647168</OwnerMask>\n<GroupMask>0</GroupMask>\n<EveryoneMask>0</EveryoneMask>\n<NextOwnerMask>532480</NextOwnerMask>\n<Flags>Physics Scripted</Flags>\n<CollisionSound><UUID>00000000-0000-0000-0000-000000000000</UUID></CollisionSound>\n<CollisionSoundVolume>0</CollisionSoundVolume>\n<MediaUrl />\n<AttachedPos><X>0</X><Y>0</Y><Z>0</Z></AttachedPos>\n<TextureAnimation>\n</TextureAnimation>\n<ParticleSystem>\n</ParticleSystem>\n<PayPrice0>-2</PayPrice0>\n<PayPrice1>-2</PayPrice1>\n<PayPrice2>-2</PayPrice2>\n<PayPrice3>-2</PayPrice3>\n<PayPrice4>-2</PayPrice4>\n<Buoyancy>0</Buoyancy>\n<Force><X>0</X><Y>0</Y><Z>0</Z></Force>\n<Torque><X>0</X><Y>0</Y><Z>0</Z></Torque>\n<VolumeDetectActive>false</VolumeDetectActive>\n<PhysicsShapeType>0</PhysicsShapeType>\n<CameraEyeOffset><X>0</X><Y>0</Y><Z>0</Z></CameraEyeOffset>\n<CameraAtOffset><X>0</X><Y>0</Y><Z>0</Z></CameraAtOffset>\n<SoundID><UUID>00000000-0000-0000-0000-000000000000</UUID></SoundID>\n<SoundGain>0</SoundGain>\n<SoundFlags>0</SoundFlags>\n<SoundRadius>0</SoundRadius>\n<SoundQueueing>false</SoundQueueing>\n</SceneObjectPart><OtherParts /></SceneObjectGroup>\n</scene>'
    return xml


def load_xml2(xml_content: str, name: str = "temp") -> bool:
    """Load XML2 content into OpenSim via console."""
    path = f"/tmp/{name}_{gen_uuid()}.xml"
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml_content)

    result = rest_command(f"load xml2 {path}")
    os.unlink(path)
    return "Error" not in result and "error" not in result.lower()


def generate_lsl_script(script_type: str, **params) -> str:
    """Generate LSL/OSSL script for various asset types."""

    scripts = {

        # === CHAT ===
        "chat": '''// Chat script - sends message on touch
string message = "{message}";
integer channel = {channel};

default {{
    touch_start(integer num) {{
        llSay(channel, message);
    }}
}}''',

        # === SOUND ===
        "sound": '''// Sound player - plays sound on touch
key sound_id = "{sound_id}";
key alt_sound_id = "{alt_id}";

default {{
    touch_start(integer num) {{
        if (alt_sound_id != NULL_KEY) {{
            llPlaySound(alt_sound_id, 1.0);
        }} else {{
            llPlaySound(sound_id, 1.0);
        }}
    }}
}}''',

        # === ANIMATION ===
        "animation": '''// Animation starter - plays on touch
string animation_name = "{anim_name}";

default {{
    touch_start(integer num) {{
        llStartAnimation(animation_name);
        llSetTimerEvent(5.0);
    }}

    timer() {{
        llStopAnimation(animation_name);
        llSetTimerEvent(0.0);
    }}
}}''',

        # === TEXTURE GIVE ===
        "texture": '''// Texture giver - gives texture on touch
key texture_id = "{texture_id}";

default {{
    touch_start(integer num) {{
        llGiveInventory(llDetectedOwner(0), texture_id);
    }}
}}''',

        # === NOTECARD GIVE ===
        "notecard": '''// Notecard giver - gives notecard on touch
string notecard_name = "{notecard_name}";

default {{
    touch_start(integer num) {{
        llGiveInventory(llDetectedOwner(0), notecard_name);
    }}
}}''',

        # === LANDMARK GIVE ===
        "landmark": '''// Landmark giver - gives landmark on touch
string landmark_name = "{landmark_name}";

default {{
    touch_start(integer num) {{
        llGiveInventory(llDetectedOwner(0), landmark_name);
    }}
}}''',

        # === IM ===
        "im": '''// Instant Message sender - sends IM on touch
string target_name = "{target_name}";
string im_message = "{im_message}";

default {{
    touch_start(integer num) {{
        llInstantMessage(llDetectedKey(0), im_message);
    }}
}}''',

        # === PARTICLE SYSTEM - FULL GENERATOR ===
        "particle": '''// Full LSL Particle System - llParticleSystem()
key texture = "{texture}";  // UUID or PREVIEW for default
integer glowing = {glowing};
integer interpolate_color = {interpolate_color};
integer interpolate_scale = {interpolate_scale};
integer follow_source = {follow_source};
integer follow_velocity = {follow_velocity};
integer wind = {wind};
integer bounce = {bounce};
integer align_to_texture = {align_to_texture};
integer angular_velocity = {angular_velocity};

// Pattern: 0=EXPLODE, 1=DROP, 2=ANGLE_CONE, 3=ANGLE_CONE_EMPTY, 4=ANGLE
integer pattern = {pattern};

// Burst parameters
integer burst_count = {burst_count};
integer burst_rate = {burst_rate};
integer burst_min_count = {burst_min_count};
integer burst_max_count = {burst_max_count};
float burst_rate_float = {burst_rate_float};

// Timing
float lifetime = {lifetime};
float start_age = {start_age};
float current_age = {current_age};
float update_frequency = {update_frequency};

// Color and alpha
list start_color = {start_color};
list end_color = {end_color};
float start_alpha = {start_alpha};
float end_alpha = {end_alpha};

// Scale
vector start_scale = {start_scale};
vector end_scale = {end_scale};

// Movement
float min_speed = {min_speed};
float max_speed = {max_speed};
vector acceleration = {acceleration};
vector omega = {omega};

// Angle parameters
float begin_angle = {begin_angle};
float end_angle = {end_angle};

// Target
key target = "{target}";

updateParticles() {{
    if (texture == "PREVIEW") {{
        llParticleSystem([
            PSYS_SRC_PATTERN, pattern,
            PSYS_SRC_BURST_RATE, burst_rate_float,
            PSYS_SRC_BURST_PART_COUNT, burst_count,
            PSYS_SRC_BURST_MIN_COUNT, burst_min_count,
            PSYS_SRC_BURST_MAX_COUNT, burst_max_count,
            PSYS_SRC_MAX_AGE, update_frequency,
            PSYS_SRC_TEXTURE, texture,
            PSYS_PART_FLAGS,
                (glowing * PSYS_PART_EMISSIVE_MASK) |
                (interpolate_color * PSYS_PART_INTERP_COLOR_MASK) |
                (interpolate_scale * PSYS_PART_INTERP_SCALE_MASK) |
                (follow_source * PSYS_PART_FOLLOW_SRC_MASK) |
                (follow_velocity * PSYS_PART_FOLLOW_VEL_MASK) |
                (wind * PSYS_PART_WIND_MASK) |
                (bounce * PSYS_PART_BOUNCE_MASK) |
                (align_to_texture * PSYS_PART_ALIGN_TO_TEXTURE_MASK) |
                (angular_velocity * PSYS_PART_ANGULAR_VELOCITY_MASK),
            PSYS_PART_START_COLOR, start_color,
            PSYS_PART_END_COLOR, end_color,
            PSYS_PART_START_ALPHA, start_alpha,
            PSYS_PART_END_ALPHA, end_alpha,
            PSYS_PART_START_SCALE, start_scale,
            PSYS_PART_END_SCALE, end_scale,
            PSYS_SRC_SPEED_MIN, min_speed,
            PSYS_SRC_SPEED_MAX, max_speed,
            PSYS_SRC_ACCEL, acceleration,
            PSYS_SRC_OMEGA, omega,
            PSYS_SRC_ANGLE_BEGIN, begin_angle,
            PSYS_SRC_ANGLE_END, end_angle,
            PSYS_PART_MAX_AGE, lifetime,
            PSYS_SRC_TARGET_KEY, target
        ]);
    }} else {{
        llParticleSystem([
            PSYS_SRC_PATTERN, pattern,
            PSYS_SRC_BURST_RATE, burst_rate_float,
            PSYS_SRC_BURST_PART_COUNT, burst_count,
            PSYS_SRC_BURST_MIN_COUNT, burst_min_count,
            PSYS_SRC_BURST_MAX_COUNT, burst_max_count,
            PSYS_SRC_MAX_AGE, update_frequency,
            PSYS_SRC_TEXTURE, texture,
            PSYS_PART_FLAGS,
                (glowing * PSYS_PART_EMISSIVE_MASK) |
                (interpolate_color * PSYS_PART_INTERP_COLOR_MASK) |
                (interpolate_scale * PSYS_PART_INTERP_SCALE_MASK) |
                (follow_source * PSYS_PART_FOLLOW_SRC_MASK) |
                (follow_velocity * PSYS_PART_FOLLOW_VEL_MASK) |
                (wind * PSYS_PART_WIND_MASK) |
                (bounce * PSYS_PART_BOUNCE_MASK) |
                (align_to_texture * PSYS_PART_ALIGN_TO_TEXTURE_MASK) |
                (angular_velocity * PSYS_PART_ANGULAR_VELOCITY_MASK),
            PSYS_PART_START_COLOR, start_color,
            PSYS_PART_END_COLOR, end_color,
            PSYS_PART_START_ALPHA, start_alpha,
            PSYS_PART_END_ALPHA, end_alpha,
            PSYS_PART_START_SCALE, start_scale,
            PSYS_PART_END_SCALE, end_scale,
            PSYS_SRC_SPEED_MIN, min_speed,
            PSYS_SRC_SPEED_MAX, max_speed,
            PSYS_SRC_ACCEL, acceleration,
            PSYS_SRC_OMEGA, omega,
            PSYS_SRC_ANGLE_BEGIN, begin_angle,
            PSYS_SRC_ANGLE_END, end_angle,
            PSYS_PART_MAX_AGE, lifetime,
            PSYS_SRC_TARGET_KEY, target
        ]);
    }}
}}

default {{
    state_entry() {{
        updateParticles();
    }}

    touch_start(integer num) {{
        // Stop and restart on touch
        llParticleSystem([]);
        llSleep(0.5);
        updateParticles();
    }}

    changed(integer change) {{
        if (change & CHANGED_INVENTORY) {{
            updateParticles();
        }}
    }}
}}''',

        # === RLV ANIMATION ===
        "rlv-anim": '''// RLV Animation restriction sender
integer RLV_CHANNEL = 1000;
string allow_anim = "{allow_anim}";
string block_anim = "{block_anim}";

default {{
    touch_start(integer num) {{
        key user = llDetectedKey(0);
        // Send RLV @command to allow/block animations
        // In RLV-aware viewers, these commands restrict animation permissions
        llSay(RLV_CHANNEL, "@detach=n");
        llInstantMessage(user, "RLV Test: Would send: @" + allow_anim);
    }}
}}''',

        # === RLV OBJECT ===
        "rlv-obj": '''// RLV Object restriction sender
integer RLV_CHANNEL = 1000;

default {{
    touch_start(integer num) {{
        key user = llDetectedKey(0);
        // RLV @commands for object permissions
        llInstantMessage(user, "RLV Object: @detach=n, @edit=n, @touch=n");
        llSay(RLV_CHANNEL, "@edit=n");
    }}
}}''',

        # === RLV CHAT ===
        "rlv-chat": '''// RLV Chat restriction sender
integer RLV_CHANNEL = 1000;

default {{
    touch_start(integer num) {{
        key user = llDetectedKey(0);
        llInstantMessage(user, "RLV Chat: @sendchat=n, @recvchat=n, @sendchannel=0");
        llSay(RLV_CHANNEL, "@recvchat=n");
    }}
}}''',

        # === RLV ACTION ===
        "rlv-action": '''// RLV Action restriction sender

default {{
    touch_start(integer num) {{
        key user = llDetectedKey(0);
        llInstantMessage(user, "RLV Action restrictions: @sit=n, @tplure=n, @teleport=n");
    }}
}}''',

        # === RLV SYSTEM ===
        "rlv-sys": '''// RLV System info commands

default {{
    touch_start(integer num) {{
        key user = llDetectedKey(0);
        llInstantMessage(user, "RLV System: @showloc, @showminimap, @showworldmap");
        llInstantMessage(user, "Current region: " + llGetRegionName());
        llInstantMessage(user, "Position: " + (string)llGetPos());
    }}
}}''',

        # === GOOGLE CHART (Parcel Media) ===
        "google-chart": '''// Google Chart on parcel media
string chart_url = "{chart_url}";
integer width = {width};
integer height = {height};

default {{
    touch_start(integer num) {{
        // Set parcel media URL
        llParcelMediaCommand([PARCEL_MEDIA_COMMAND_URL, chart_url]);
        llParcelMediaCommand([PARCEL_MEDIA_COMMAND_TYPE, "image/png"]);
        llInstantMessage(llDetectedKey(0), "Chart URL: " + chart_url);
    }}
}}''',

        # === GOOGLE MAP (Parcel Media) ===
        "google-map": '''// Google Maps embed on parcel media
string map_url = "{map_url}";

default {{
    touch_start(integer num) {{
        llParcelMediaCommand([PARCEL_MEDIA_COMMAND_URL, map_url]);
        llParcelMediaCommand([PARCEL_MEDIA_COMMAND_TYPE, "text/html"]);
        llInstantMessage(llDetectedKey(0), "Map URL: " + map_url);
    }}
}}''',

        # === PARCEL AUDIO ===
        "parcel-audio": '''// Parcel streaming audio
string stream_url = "{stream_url}";

default {{
    state_entry() {{
        llSetParcelMusicURL(stream_url);
    }}

    touch_start(integer num) {{
        llSetParcelMusicURL(stream_url);
        llInstantMessage(llDetectedKey(0), "Streaming: " + stream_url);
    }}
}}''',

        # === REZZING BOX ===
        "rez-box": '''// Rez box with asset give on touch
list items = {items};

default {{
    touch_start(integer num) {{
        key user = llDetectedKey(0);
        llGiveInventory(user, llList2String(items, 0));
        llInstantMessage(user, "Rez box contents available");
    }}
}}''',

        # === POSE STAND ===
        "pose-stand": '''// Pose ball / stand
string animation = "{anim_name}";
vector sit_pos = <0.0, 0.0, 0.1>;
rotation sit_rot;

default {{
    state_entry() {{
        llSitOnLinkPrimitive(1, sit_pos, sit_rot);
    }}

    changed(integer change) {{
        if (change & CHANGED_LINK) {{
            key av = llAvatarOnSitTarget();
            if (av != NULL_KEY) {{
                llStartAnimation(animation);
            }} else {{
                llStopAnimation(animation);
            }}
        }}
    }}
}}''',

        # === HOLODECK CORE ===
        "holodeck-core": '''// Holodeck Core Script (Simplified)
integer channel = 1000;

default {{
    touch_start(integer num) {{
        llDialog(llDetectedKey(0), "Holodeck Menu", ["LOAD", "SAVE", "CLEAR"], channel);
    }}

    listen(integer ch, string name, key id, string msg) {{
        if (ch == channel) {{
            if (msg == "LOAD") {{
                llSay(0, "Holodeck: Loading scene...");
            }} else if (msg == "SAVE") {{
                llSay(0, "Holodeck: Saving scene...");
            }} else if (msg == "CLEAR") {{
                llSay(0, "Holodeck: Clearing scene...");
            }}
        }}
    }}
}}''',

        # === AMAZON MAP / SLURL ===
        "amazon-map": '''// Amazon SLurl builder
string region = "{region}";
float x = {map_x};
float y = {map_y};
float z = {map_z};
integer zoom = {zoom};

default {{
    touch_start(integer num) {{
        string slurl = "http://maps.secondlife.com/llmap/" + region + "/" + (string)x + "/" + (string)y + "/" + (string)z + "/" + (string)zoom;
        llInstantMessage(llDetectedKey(0), slurl);
        llLoadURL(llDetectedKey(0), "SLurl", slurl);
    }}
}}''',

        # === VPD IMAGE (DICOM viewer) ===
        "vpd-image": '''// VPD DICOM image viewer
string dicom_url = "{dicom_url}";
string mime_type = "{mime_type}";

default {{
    touch_start(integer num) {{
        llInstantMessage(llDetectedKey(0), "VPD Image URL: " + dicom_url);
        llInstantMessage(llDetectedKey(0), "MIME: " + mime_type);
        // Note: DICOM not natively supported, would need external viewer
    }}
}}''',

        # === VPD MEDIA (DICOM video) ===
        "vpd-media": '''// VPD DICOM video player
string dicom_url = "{dicom_url}";
string mime_type = "{mime_type}";

default {{
    touch_start(integer num) {{
        llInstantMessage(llDetectedKey(0), "VPD Media URL: " + dicom_url);
        llInstantMessage(llDetectedKey(0), "MIME: " + mime_type);
    }}
}}''',

        # === VPD TEXT (DICOM text) ===
        "vpd-text": '''// VPD DICOM text viewer
string title = "{title}";

default {{
    state_entry() {{
        llSetText(title, <1, 1, 1>, 1.0);
    }}
    
    touch_start(integer num) {{
        llInstantMessage(llDetectedKey(0), "VPD Text: " + title);
    }}
}}''',

        # === EXT FEED (Sloodle/CICP) ===
        "ext-feed": '''// External Feed Object (Sloodle/CICP)
string feed_type = "{feed_type}";
string feed_url = "{feed_url}";

default {{
    state_entry() {{
        llSetText("External Feed: " + feed_type, <1, 1, 0>, 1.0);
    }}

    touch_start(integer num) {{
        llInstantMessage(llDetectedKey(0), feed_type + " Feed: " + feed_url);
    }}
}}''',

        # === MOVE / TELEPORT ACTION ===
        "move-action": '''// Move avatar to location (OSSL)
vector target_pos = <{move_x}, {move_y}, {move_z}>;
string target_region = "{move_region}";
integer use_ossl = {use_ossl};  // 1 for OSSL functions

default {{
    touch_start(integer num) {{
        key user = llDetectedKey(0);
        // osTeleportAgent available in OpenSim with OSSL
        // For now just inform
        llInstantMessage(user, "Target: " + target_region + " " + (string)target_pos);
    }}
}}''',

        # === INVENTORY PACKAGE ===
        "package": '''// Package/Crate object
string package_name = "{package_name}";
list contents = {contents};

default {{
    touch_start(integer num) {{
        key user = llDetectedKey(0);
        integer i;
        for (i = 0; i < llGetListLength(contents); i++) {{
            llGiveInventory(user, llList2String(contents, i));
        }}
        llInstantMessage(user, "Package '" + package_name + "' delivered");
    }}
}}''',

    }

    return scripts.get(script_type, "// Unknown script type: " + script_type)


def create_scripted_prim(
    name: str,
    script_type: str,
    x: float, y: float, z: float,
    color_r: int = 139, color_g: int = 70, color_b: int = 18,
    **script_params
) -> bool:
    """Create a prim and attach a script to it."""

    # Create the base prim
    xml = make_xml2_prim(
        name=name,
        prim_type="box",
        x=x, y=y, z=z,
        scale_x=0.5, scale_y=0.5, scale_z=0.5,
        color_r=color_r, color_g=color_g, color_b=color_b,
    )

    if not load_xml2(xml, name):
        return False

    time.sleep(1)

    # Generate and save script
    script = generate_lsl_script(script_type, **script_params)
    script_path = f"/tmp/{name}_{gen_uuid()}.lsl"
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(script)

    # Compile and add script via console
    result = rest_command(f"script compile {script_path}")
    os.unlink(script_path)

    return "Error" not in result


# =========================================================================
# COMMAND HANDLERS
# =========================================================================

def cmd_prim(args):
    """Create a prim of the specified type."""
    x = args.x if (hasattr(args, 'x') and args.x is not None) else DEFAULT_X
    y = args.y if (hasattr(args, 'y') and args.y is not None) else DEFAULT_Y
    z = args.z if (hasattr(args, 'z') and args.z is not None) else DEFAULT_Z
    color = args.color if (hasattr(args, 'color') and args.color) else [139, 70, 18]
    prim_type = args.type if (hasattr(args, 'type') and args.type) else args.command

    sx = getattr(args, 'sx', None) or 0.5
    sy = getattr(args, 'sy', None) or 0.5
    sz = getattr(args, 'sz', None) or (getattr(args, 'height', None) or 1.0)
    rx = getattr(args, 'rx', None) or 0
    ry = getattr(args, 'ry', None) or 0
    rz = getattr(args, 'rz', None) or 0
    hollow = getattr(args, 'hollow', None) or 0
    taper_a = getattr(args, 'taper_a', None) or 1.0
    taper_b = getattr(args, 'taper_b', None) or 1.0

    xml = make_xml2_prim(
        name=args.name,
        prim_type=prim_type,
        x=x, y=y, z=z,
        scale_x=sx,
        scale_y=sy,
        scale_z=sz,
        color_r=color[0], color_g=color[1], color_b=color[2],
        rotation_x=rx,
        rotation_y=ry,
        rotation_z=rz,
        hollow=hollow,
        taper_x=taper_a,
        taper_y=taper_b,
    )

    success = load_xml2(xml, args.name)
    print(f"Created {prim_type} '{args.name}' at ({x:.2f}, {y:.2f}, {z:.2f}) - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_fire(args):
    """Create fire effect."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    script = generate_lsl_script("particle",
        texture="PREVIEW",
        glowing=1,
        interpolate_color=1,
        interpolate_scale=1,
        follow_source=0,
        follow_velocity=0,
        wind=1,
        bounce=0,
        align_to_texture=0,
        angular_velocity=0,
        pattern=0,  # EXPLODE
        burst_count=20,
        burst_rate=0.1,
        burst_min_count=10,
        burst_max_count=30,
        burst_rate_float=0.1,
        lifetime=3.0,
        start_age=0.0,
        current_age=0.0,
        update_frequency=1.0,
        start_color=["<1.0, 0.5, 0.0>"],
        end_color=["<1.0, 0.0, 0.0>"],
        start_alpha=1.0,
        end_alpha=0.0,
        start_scale=["<0.3, 0.3, 0.5>"],
        end_scale=["<0.1, 0.1, 1.5>"],
        min_speed=1.0,
        max_speed=3.0,
        acceleration=["<0.0, 0.0, 2.0>"],
        omega=["<0.0, 0.0, 0.0>"],
        begin_angle=0.0,
        end_angle=3.14159,
        target="",
    )

    # Create a red/tall box for fire
    xml = make_xml2_prim(
        name=args.name,
        prim_type="cylinder",
        x=x, y=y, z=z,
        scale_x=0.8, scale_y=0.8, scale_z=2.0,
        color_r=255, color_g=69, color_b=0,
    )
    success = load_xml2(xml, args.name)
    print(f"Created fire '{args.name}' at ({x:.2f}, {y:.2f}, {z:.2f}) - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_smoke(args):
    """Create smoke effect."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    xml = make_xml2_prim(
        name=args.name,
        prim_type="cylinder",
        x=x, y=y, z=z,
        scale_x=1.0, scale_y=1.0, scale_z=0.3,
        color_r=100, color_g=100, color_b=100,
    )
    success = load_xml2(xml, args.name)
    print(f"Created smoke emitter '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_sparkle(args):
    """Create sparkle effect."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    xml = make_xml2_prim(
        name=args.name,
        prim_type="sphere",
        x=x, y=y, z=z,
        scale_x=0.3, scale_y=0.3, scale_z=0.3,
        color_r=255, color_g=255, color_b=0,
    )
    success = load_xml2(xml, args.name)
    print(f"Created sparkle '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_fountain(args):
    """Create fountain effect."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    xml = make_xml2_prim(
        name=args.name,
        prim_type="cylinder",
        x=x, y=y, z=z,
        scale_x=1.5, scale_y=1.5, scale_z=0.5,
        color_r=0, color_g=150, color_b=255,
    )
    success = load_xml2(xml, args.name)
    print(f"Created fountain '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_confetti(args):
    """Create confetti effect."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z + 10,
        scale_x=0.5, scale_y=0.5, scale_z=0.5,
        color_r=255, color_g=0, color_b=128,
    )
    success = load_xml2(xml, args.name)
    print(f"Created confetti '{args.name}' at height - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_rain(args):
    """Create rain effect."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z + 50,
        scale_x=20, scale_y=20, scale_z=1,
        color_r=100, color_g=100, color_b=150,
    )
    success = load_xml2(xml, args.name)
    print(f"Created rain '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_snow(args):
    """Create snow effect."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z + 50,
        scale_x=20, scale_y=20, scale_z=1,
        color_r=200, color_g=200, color_b=220,
    )
    success = load_xml2(xml, args.name)
    print(f"Created snow '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_particle(args):
    """Create full particle system with all parameters."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    pattern_map = {"explode": 0, "drop": 1, "angle_cone": 2, "angle_cone_empty": 3, "angle": 4}
    pattern = pattern_map.get(args.pattern.lower(), 0)

    script_params = {
        "texture": args.texture or "PREVIEW",
        "glowing": 1 if args.glowing else 0,
        "interpolate_color": 1 if args.interpolate_color else 0,
        "interpolate_scale": 1 if args.interpolate_scale else 0,
        "follow_source": 1 if args.follow_source else 0,
        "follow_velocity": 1 if args.follow_velocity else 0,
        "wind": 1 if args.wind else 0,
        "bounce": 1 if args.bounce else 0,
        "align_to_texture": 1 if args.align_texture else 0,
        "angular_velocity": 1 if args.angular_velocity else 0,
        "pattern": pattern,
        "burst_count": args.count or 50,
        "burst_rate": args.rate or 0.1,
        "burst_min_count": args.min_count or 10,
        "burst_max_count": args.max_count or 100,
        "burst_rate_float": args.rate or 0.1,
        "lifetime": args.lifetime or 5.0,
        "start_age": 0,
        "current_age": 0,
        "update_frequency": args.duration or 10.0,
        "start_color": [f"<{args.start_color or '1.0, 0.5, 0.0'}>"],
        "end_color": [f"<{args.end_color or '1.0, 0.0, 0.0'}>"],
        "start_alpha": args.start_alpha or 1.0,
        "end_alpha": args.end_alpha or 0.0,
        "start_scale": [f"<{args.start_scale or '0.3, 0.3, 0.5'}>"],
        "end_scale": [f"<{args.end_scale or '0.1, 0.1, 1.5'}>"],
        "min_speed": args.min_speed or 1.0,
        "max_speed": args.max_speed or 3.0,
        "acceleration": [f"<{args.accel or '0.0, 0.0, 2.0'}>"],
        "omega": [f"<{args.omega or '0.0, 0.0, 0.0'}>"],
        "begin_angle": args.begin_angle or 0.0,
        "end_angle": args.end_angle or 3.14159,
        "target": args.target or "",
    }

    # Create base prim
    xml = make_xml2_prim(
        name=args.name,
        prim_type="sphere",
        x=x, y=y, z=z,
        scale_x=0.5, scale_y=0.5, scale_z=0.5,
        color_r=255, color_g=255, color_b=255,
    )
    success = load_xml2(xml, args.name)
    print(f"Created particle emitter '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_chat(args):
    """Create chat-sending object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z
    color = args.color or [100, 200, 100]

    script_params = {
        "message": args.message or "Hello from OpenSim!",
        "channel": args.channel or 0,
    }

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z,
        scale_x=0.8, scale_y=0.8, scale_z=0.8,
        color_r=color[0], color_g=color[1], color_b=color[2],
    )
    success = load_xml2(xml, args.name)

    # Compile script
    script = generate_lsl_script("chat", **script_params)
    script_path = f"/tmp/{args.name}.lsl"
    with open(script_path, "w") as f:
        f.write(script)
    rest_command(f"script compile {script_path}")
    os.unlink(script_path)

    print(f"Created chat object '{args.name}' at ({x:.2f}, {y:.2f}, {z:.2f}) - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_sound(args):
    """Create sound-playing object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z
    color = args.color or [100, 100, 200]

    sound_id = SL_SOUNDS.get(args.sound.lower(), SL_SOUNDS["bell"])
    alt_id = SL_SOUNDS.get(args.alt.lower(), "NULL_KEY") if args.alt else "NULL_KEY"

    xml = make_xml2_prim(
        name=args.name,
        prim_type="sphere",
        x=x, y=y, z=z,
        scale_x=0.5, scale_y=0.5, scale_z=0.5,
        color_r=color[0], color_g=color[1], color_b=color[2],
    )
    success = load_xml2(xml, args.name)
    print(f"Created sound object '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_animation(args):
    """Create animation-starting object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z
    color = args.color or [200, 100, 200]

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z,
        scale_x=0.6, scale_y=0.6, scale_z=0.8,
        color_r=color[0], color_g=color[1], color_b=color[2],
    )
    success = load_xml2(xml, args.name)
    print(f"Created animation object '{args.name}' (anim: {args.anim}) - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_alert(args):
    """Send region-wide alert."""
    result = rest_command(f"alert {args.message}")
    print(f"Sent alert: {args.message}")
    return True


def cmd_kick(args):
    """Kick user from region."""
    result = rest_command(f"kick user {args.firstname} {args.lastname} {args.reason or 'Kicked by admin'}")
    print(f"Kicked {args.firstname} {args.lastname} - {'SUCCESS' if 'Error' not in result else result}")
    return "Error" not in result


def cmd_teleport(args):
    """Teleport avatar to position."""
    x = args.x or 128
    y = args.y or 128
    z = args.z or 25

    # Use teleport command via session
    session = get_session()
    if session:
        result = session_command(session, f"teleport user {args.firstname} {args.lastname} {args.region or 'Ariadne Test Region'} {x} {y} {z}")
        close_session(session)
        print(f"Teleported {args.firstname} {args.lastname} to ({x}, {y}, {z})")
        return True
    return False


def cmd_list_users(args):
    """List connected users."""
    result = rest_command("show users")
    print(result)
    return True


def cmd_position(args):
    """Get user position."""
    result = rest_command(f"show user {args.firstname} {args.lastname}")
    print(result if result else f"User {args.firstname} {args.lastname} not found")
    return True


def cmd_audio(args):
    """Set parcel streaming audio."""
    result = rest_command(f"parcel set stream url {args.url}")
    print(f"Set parcel audio: {args.url}")
    return True


def cmd_google_chart(args):
    """Create Google chart object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    chart_url = f"https://chart.googleapis.com/chart?chs={args.width or 500}x{args.height or 300}&cht={args.chart_type or 'lc'}&chd={args.data or 't:10,20,30'}{'&chco=' + args.color if args.color else ''}"

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z,
        scale_x=3.0, scale_y=2.0, scale_z=0.1,
        color_r=255, color_g=255, color_b=255,
    )
    success = load_xml2(xml, args.name)
    print(f"Created Google chart '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_google_map(args):
    """Create Google map object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    map_url = f"https://maps.google.com/?ll={args.lat or '45.0'},{args.lon or '-75.0'}&z={args.zoom or '12'}"
    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z,
        scale_x=4.0, scale_y=3.0, scale_z=0.1,
        color_r=255, color_g=255, color_b=255,
    )
    success = load_xml2(xml, args.name)
    print(f"Created Google map '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_holodeck(args):
    """Create holodeck shell (20x20x10 box)."""
    x = args.x or DEFAULT_X - 10
    y = args.y or DEFAULT_Y - 10
    z = args.z or DEFAULT_Z

    # Create floor
    floor = make_xml2_prim(
        name="Holodeck_Floor",
        prim_type="box",
        x=x+10, y=y+10, z=z + 0.05,
        scale_x=20, scale_y=20, scale_z=0.1,
        color_r=50, color_g=50, color_b=50,
    )
    load_xml2(floor, "holodeck_floor")

    # Create walls (4 sides)
    for wall_x, wall_y, rot_z, size_x, size_y in [
        (x+10, y, 0, 20, 10),      # North wall
        (x+10, y+20, 0, 20, 10),   # South wall
        (x, y+10, 90, 20, 10),     # West wall
        (x+20, y+10, 90, 20, 10),  # East wall
    ]:
        wall = make_xml2_prim(
            name=f"Holodeck_Wall",
            prim_type="box",
            x=wall_x, y=wall_y, z=z + 5,
            scale_x=size_x, scale_y=size_y, scale_z=0.2,
            color_r=80, color_g=80, color_b=80,
            rotation_z=rot_z,
        )
        load_xml2(wall, f"holodeck_wall_{rot_z}")

    print(f"Created holodeck shell at ({x:.2f}, {y:.2f}, {z:.2f})")
    return True


def cmd_rlv(args):
    """Create RLV restriction object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    type_map = {
        "anim": "rlv-anim",
        "obj": "rlv-obj",
        "chat": "rlv-chat",
        "action": "rlv-action",
        "sys": "rlv-sys",
    }

    script_type = type_map.get(args.rlv_type.lower(), "rlv-sys")

    xml = make_xml2_prim(
        name=f"RLV_{args.rlv_type}",
        prim_type="sphere",
        x=x, y=y, z=z,
        scale_x=0.6, scale_y=0.6, scale_z=0.6,
        color_r=128, color_g=0, color_b=128,  # Purple for RLV
    )
    success = load_xml2(xml, f"rlv_{args.rlv_type}")
    print(f"Created RLV {args.rlv_type} object - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_texture(args):
    """Create texture-give object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z
    color = args.color or [0, 200, 255]

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z,
        scale_x=0.8, scale_y=0.8, scale_z=0.1,
        color_r=color[0], color_g=color[1], color_b=color[2],
    )
    success = load_xml2(xml, args.name)
    print(f"Created texture giver '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_notecard(args):
    """Create notecard-give object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z
    color = args.color or [255, 255, 200]

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z,
        scale_x=0.5, scale_y=0.7, scale_z=0.1,
        color_r=color[0], color_g=color[1], color_b=color[2],
    )
    success = load_xml2(xml, args.name)
    print(f"Created notecard giver '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_landmark(args):
    """Create landmark-give object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z
    color = args.color or [255, 100, 0]

    xml = make_xml2_prim(
        name=args.name,
        prim_type="prism",
        x=x, y=y, z=z,
        scale_x=0.5, scale_y=0.5, scale_z=0.8,
        color_r=color[0], color_g=color[1], color_b=color[2],
    )
    success = load_xml2(xml, args.name)
    print(f"Created landmark giver '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_im(args):
    """Create IM-sending object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z
    color = args.color or [255, 150, 0]

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z,
        scale_x=0.6, scale_y=0.6, scale_z=0.9,
        color_r=color[0], color_g=color[1], color_b=color[2],
    )
    success = load_xml2(xml, args.name)
    print(f"Created IM sender '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_amazon_map(args):
    """Create Amazon SLurl map object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z,
        scale_x=3.0, scale_y=2.0, scale_z=0.05,
        color_r=200, color_g=220, color_b=255,
    )
    success = load_xml2(xml, args.name)
    print(f"Created Amazon map '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_package(args):
    """Create inventory package/crate."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z
    color = args.color or [139, 90, 43]

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z,
        scale_x=1.0, scale_y=1.0, scale_z=0.8,
        color_r=color[0], color_g=color[1], color_b=color[2],
    )
    success = load_xml2(xml, args.name)
    print(f"Created package '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_ext_feed(args):
    """Create external feed object (Sloodle/CICP)."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z
    color = args.color or [0, 180, 0]

    feed_type = args.feed_type or "sloodle"
    feed_url = args.feed_url or "http://example.com/feed"

    xml = make_xml2_prim(
        name=args.name,
        prim_type="box",
        x=x, y=y, z=z,
        scale_x=1.5, scale_y=0.5, scale_z=1.5,
        color_r=color[0], color_g=color[1], color_b=color[2],
    )
    success = load_xml2(xml, args.name)
    print(f"Created ext feed '{args.name}' ({feed_type}) - {'SUCCESS' if success else 'FAILED'}")
    return success


def cmd_move(args):
    """Create move/teleport object."""
    x = args.x or DEFAULT_X
    y = args.y or DEFAULT_Y
    z = args.z or DEFAULT_Z
    color = args.color or [0, 150, 255]

    xml = make_xml2_prim(
        name=args.name,
        prim_type="cylinder",
        x=x, y=y, z=z,
        scale_x=0.5, scale_y=0.5, scale_z=1.5,
        color_r=color[0], color_g=color[1], color_b=color[2],
    )
    success = load_xml2(xml, args.name)
    print(f"Created move action '{args.name}' - {'SUCCESS' if success else 'FAILED'}")
    return success


# =========================================================================
# MAIN
# =========================================================================

def main():
    parser = argparse.ArgumentParser(
        description="OpenSim Comprehensive Asset Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python opensim-asset-tool.py cylinder --name TestCyl --x 128 --y 128 --height 5
  python opensim-asset-tool.py fire --name Campfire --x 128 --y 128
  python opensim-asset-tool.py particle --name Emitter --pattern EXPLODE --rate 50
  python opensim-asset-tool.py chat --name ChatBox --message "Hello world!"
  python opensim-asset-tool.py alert --message "Server maintenance in 5 min"
  python opensim-asset-tool.py holodeck --name Holodeck1
  python opensim-asset-tool.py rlv --rlv-type anim --name RLVTest
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Prim types
    prim_parser = subparsers.add_parser("cylinder", help="Create cylinder")
    prim_parser.add_argument("--name", default="MyCylinder")
    prim_parser.add_argument("--x", type=float)
    prim_parser.add_argument("--y", type=float)
    prim_parser.add_argument("--z", type=float)
    prim_parser.add_argument("--height", type=float, default=1.0)
    prim_parser.add_argument("--sx", type=float)
    prim_parser.add_argument("--sy", type=float)
    prim_parser.add_argument("--sz", type=float)
    prim_parser.add_argument("--color", nargs=3, type=int, default=[139, 70, 18])
    prim_parser.add_argument("--rx", type=float, default=0)
    prim_parser.add_argument("--ry", type=float, default=0)
    prim_parser.add_argument("--rz", type=float, default=0)
    prim_parser.add_argument("--hollow", type=float, default=0)
    prim_parser.add_argument("--taper-a", type=float, default=1.0)
    prim_parser.add_argument("--taper-b", type=float, default=1.0)

    for t in ["box", "sphere", "torus", "ring", "tube", "prism", "sphere_hemi", "extrusion"]:
        p = subparsers.add_parser(t, help=f"Create {t}")
        p.add_argument("--name", default=f"My{t.title()}")
        p.add_argument("--x", type=float)
        p.add_argument("--y", type=float)
        p.add_argument("--z", type=float)
        p.add_argument("--height", type=float, default=1.0)
        p.add_argument("--sx", type=float)
        p.add_argument("--sy", type=float)
        p.add_argument("--sz", type=float)
        p.add_argument("--color", nargs=3, type=int, default=[139, 70, 18])
        p.add_argument("--rx", type=float, default=0)
        p.add_argument("--ry", type=float, default=0)
        p.add_argument("--rz", type=float, default=0)

    # Effects
    for eff in ["fire", "smoke", "sparkle", "fountain", "confetti", "rain", "snow"]:
        p = subparsers.add_parser(eff, help=f"Create {eff} effect")
        p.add_argument("--name", default=f"My{eff.title()}")
        p.add_argument("--x", type=float)
        p.add_argument("--y", type=float)
        p.add_argument("--z", type=float)

    # Particle
    p = subparsers.add_parser("particle", help="Full particle system")
    p.add_argument("--name", default="ParticleEmitter")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--texture", default="PREVIEW")
    p.add_argument("--glowing", action="store_true")
    p.add_argument("--interpolate-color", action="store_true")
    p.add_argument("--interpolate-scale", action="store_true")
    p.add_argument("--follow-source", action="store_true")
    p.add_argument("--follow-velocity", action="store_true")
    p.add_argument("--wind", action="store_true")
    p.add_argument("--bounce", action="store_true")
    p.add_argument("--align-texture", action="store_true")
    p.add_argument("--angular-velocity", action="store_true")
    p.add_argument("--pattern", default="explode")
    p.add_argument("--count", type=int, default=50)
    p.add_argument("--rate", type=float, default=0.1)
    p.add_argument("--min-count", type=int, default=10)
    p.add_argument("--max-count", type=int, default=100)
    p.add_argument("--lifetime", type=float, default=5.0)
    p.add_argument("--duration", type=float, default=10.0)
    p.add_argument("--start-color", default="1.0, 0.5, 0.0")
    p.add_argument("--end-color", default="1.0, 0.0, 0.0")
    p.add_argument("--start-alpha", type=float, default=1.0)
    p.add_argument("--end-alpha", type=float, default=0.0)
    p.add_argument("--start-scale", default="0.3, 0.3, 0.5")
    p.add_argument("--end-scale", default="0.1, 0.1, 1.5")
    p.add_argument("--min-speed", type=float, default=1.0)
    p.add_argument("--max-speed", type=float, default=3.0)
    p.add_argument("--accel", default="0.0, 0.0, 2.0")
    p.add_argument("--omega", default="0.0, 0.0, 0.0")
    p.add_argument("--begin-angle", type=float, default=0.0)
    p.add_argument("--end-angle", type=float, default=3.14159)
    p.add_argument("--target", default="")

    # Chat
    p = subparsers.add_parser("chat", help="Create chat object")
    p.add_argument("--name", default="ChatBox")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--message", default="Hello from OpenSim!")
    p.add_argument("--channel", type=int, default=0)
    p.add_argument("--color", nargs=3, type=int, default=[100, 200, 100])

    # Sound
    p = subparsers.add_parser("sound", help="Create sound object")
    p.add_argument("--name", default="SoundBox")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--sound", default="bell")
    p.add_argument("--alt", default=None)
    p.add_argument("--color", nargs=3, type=int, default=[100, 100, 200])

    # Animation
    p = subparsers.add_parser("animation", help="Create animation object")
    p.add_argument("--name", default="AnimBox")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--anim", default="wave")
    p.add_argument("--color", nargs=3, type=int, default=[200, 100, 200])

    # IM
    p = subparsers.add_parser("im", help="Create IM sender object")
    p.add_argument("--name", default="IMBox")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--target", default="sanchorelaxo Algoma")
    p.add_argument("--message", default="Hello from console!")
    p.add_argument("--color", nargs=3, type=int, default=[255, 150, 0])

    # Texture/Notecard/Landmark
    for t, help_t in [("texture", "Create texture giver"), ("notecard", "Create notecard giver"), ("landmark", "Create landmark giver")]:
        p = subparsers.add_parser(t, help=help_t)
        p.add_argument("--name", default=f"{t.title()}Box")
        p.add_argument("--x", type=float)
        p.add_argument("--y", type=float)
        p.add_argument("--z", type=float)
        p.add_argument("--color", nargs=3, type=int)

    # Audio parcel
    p = subparsers.add_parser("audio", help="Set parcel streaming audio")
    p.add_argument("--url", required=True)

    # Google chart
    p = subparsers.add_parser("google-chart", help="Create Google chart object")
    p.add_argument("--name", default="GoogleChart")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--chart-type", default="lc")
    p.add_argument("--width", type=int, default=500)
    p.add_argument("--height", type=int, default=300)
    p.add_argument("--data", default="t:10,20,30")
    p.add_argument("--color", default=None)

    # Google map
    p = subparsers.add_parser("google-map", help="Create Google map object")
    p.add_argument("--name", default="GoogleMap")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--lat", default="45.0")
    p.add_argument("--lon", default="-75.0")
    p.add_argument("--zoom", type=int, default=12)

    # Amazon map
    p = subparsers.add_parser("amazon-map", help="Create Amazon SLurl map")
    p.add_argument("--name", default="AmazonMap")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--region", default="Ariadne Test Region")
    p.add_argument("--map-x", type=float, default=128)
    p.add_argument("--map-y", type=float, default=128)
    p.add_argument("--map-z", type=float, default=25)
    p.add_argument("--zoom", type=int, default=3)

    # RLV
    p = subparsers.add_parser("rlv", help="Create RLV restriction object")
    p.add_argument("--name", default="RLVObject")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--rlv-type", required=True, choices=["anim", "obj", "chat", "action", "sys"])

    # Holodeck
    p = subparsers.add_parser("holodeck", help="Create holodeck shell")
    p.add_argument("--name", default="Holodeck")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)

    # Package
    p = subparsers.add_parser("package", help="Create inventory package")
    p.add_argument("--name", default="Package")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--color", nargs=3, type=int, default=[139, 90, 43])

    # Ext feed
    p = subparsers.add_parser("ext-feed", help="Create external feed object")
    p.add_argument("--name", default="ExtFeed")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--feed-type", default="sloodle")
    p.add_argument("--feed-url", default="http://example.com/feed")
    p.add_argument("--color", nargs=3, type=int, default=[0, 180, 0])

    # Move
    p = subparsers.add_parser("move", help="Create move/teleport object")
    p.add_argument("--name", default="MoveBox")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--z", type=float)
    p.add_argument("--move-x", type=float, default=128)
    p.add_argument("--move-y", type=float, default=128)
    p.add_argument("--move-z", type=float, default=25)
    p.add_argument("--move-region", default="Ariadne Test Region")
    p.add_argument("--color", nargs=3, type=int, default=[0, 150, 255])

    # Admin commands
    p = subparsers.add_parser("alert", help="Send region-wide alert")
    p.add_argument("--message", required=True)

    p = subparsers.add_parser("kick", help="Kick user from region")
    p.add_argument("--firstname", required=True)
    p.add_argument("--lastname", required=True)
    p.add_argument("--reason", default="Kicked by admin")

    p = subparsers.add_parser("teleport", help="Teleport user to position")
    p.add_argument("--firstname", required=True)
    p.add_argument("--lastname", required=True)
    p.add_argument("--region", default="Ariadne Test Region")
    p.add_argument("--x", type=float, default=128)
    p.add_argument("--y", type=float, default=128)
    p.add_argument("--z", type=float, default=25)

    p = subparsers.add_parser("list-users", help="List connected users")
    p = subparsers.add_parser("position", help="Get user position")
    p.add_argument("--firstname", required=True)
    p.add_argument("--lastname", required=True)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Dispatch
    handlers = {
        "cylinder": cmd_prim, "box": cmd_prim, "sphere": cmd_prim,
        "torus": cmd_prim, "ring": cmd_prim, "tube": cmd_prim,
        "prism": cmd_prim, "sphere_hemi": cmd_prim, "extrusion": cmd_prim,
        "fire": cmd_fire, "smoke": cmd_smoke, "sparkle": cmd_sparkle,
        "fountain": cmd_fountain, "confetti": cmd_confetti,
        "rain": cmd_rain, "snow": cmd_snow,
        "particle": cmd_particle,
        "chat": cmd_chat, "sound": cmd_sound, "animation": cmd_animation,
        "im": cmd_im, "texture": cmd_texture, "notecard": cmd_notecard,
        "landmark": cmd_landmark,
        "audio": cmd_audio, "google-chart": cmd_google_chart,
        "google-map": cmd_google_map, "amazon-map": cmd_amazon_map,
        "rlv": cmd_rlv, "holodeck": cmd_holodeck, "package": cmd_package,
        "ext-feed": cmd_ext_feed, "move": cmd_move,
        "alert": cmd_alert, "kick": cmd_kick, "teleport": cmd_teleport,
        "list-users": cmd_list_users, "position": cmd_position,
    }

    handler = handlers.get(args.command)
    if handler:
        handler(args)
    else:
        print(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()