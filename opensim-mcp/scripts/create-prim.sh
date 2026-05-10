#!/usr/bin/env python3
"""
create-prim.sh - Create a prim in OpenSim via XML2 SceneObjectGroup format.
Usage: create-prim.sh [options]
  --name NAME       Object name (default: MyPrim)
  --desc DESC       Description
  --type TYPE       Prim type: cylinder (default), box, sphere, torus, ring, tube
  --x FLOAT         X position (default: in front of avatar +3m)
  --y FLOAT         Y position (default: avatar Y)
  --z FLOAT         Z position (default: on terrain)
  --sx FLOAT        Scale X (default: 0.5)
  --sy FLOAT        Scale Y (default: 0.5)  
  --sz FLOAT        Scale Z (default: height param)
  --height FLOAT    Height in meters (for cylinders/boxes)
  --r INT           Red color 0-255 (default: 140)
  --g INT           Green color 0-255 (default: 69)
  --b INT           Blue color 0-255 (default: 18)
  --rotate          Rotate 90° on X axis (lie flat)
  --help            Show this help

Examples:
  create-prim.sh --name Tower --type cylinder --height 10 --r 100 --g 50 --b 20
  create-prim.sh --name Box --type box --height 2 --sx 1 --sy 1 --sz 2 --r 200
"""

import sys, argparse, xml.etree.ElementTree as ET, html, uuid, time, urllib.request, urllib.parse

OPENSIM_BASE = "http://127.0.0.1:9000"

# ── helpers ──────────────────────────────────────────────────────────────────

def rest_call(url, data=None):
    req = urllib.request.Request(url, data=data.encode() if data else None,
        headers={'Content-Type': 'application/x-www-form-urlencoded'})
    return urllib.request.urlopen(req, timeout=5).read()

def get_session():
    resp = ET.fromstring(rest_call(f"{OPENSIM_BASE}/StartSession/",
        urllib.parse.urlencode({"USER":"Test","PASS":"secret"})))
    return resp.find("SessionID").text

def cmd(session_id, command):
    rest_call(f"{OPENSIM_BASE}/SessionCommand/",
        urllib.parse.urlencode({"ID": session_id, "COMMAND": command}))
    time.sleep(0.8)
    try:
        root = ET.fromstring(rest_call(f"{OPENSIM_BASE}/ReadResponses/{session_id}/"))
        return [line.text or "" for line in root.iter("Line")]
    except:
        return []

def get_avatar_pos(session_id):
    # Query user info to find avatar position
    lines = cmd(session_id, "show users")
    for l in lines:
        if "sanchorelaxo" in l.lower() or "Algoma" in l:
            import re
            m = re.search(r'<([^>]+),([^>]+),([^>]+)>', l)
            if m:
                return float(m.group(1)), float(m.group(2)), float(m.group(3))
    return None, None, None

# ── prim type geometry ────────────────────────────────────────────────────────

PRIM_TYPES = {
    "cylinder":  {"path_curve": 16, "profile_curve": 1,  "profile_shape": "Circle"},
    "box":       {"path_curve": 16, "profile_curve": 0,  "profile_shape": "Square"},
    "sphere":    {"path_curve": 1,  "profile_curve": 1,  "profile_shape": "Circle"},
    "torus":     {"path_curve": 32, "profile_curve": 1,  "profile_shape": "Circle"},
    "ring":      {"path_curve": 32, "profile_curve": 0,  "profile_shape": "Circle"},
    "tube":      {"path_curve": 32, "profile_curve": 0,  "profile_shape": "Square"},
}

# ── build XML2 SceneObjectGroup ──────────────────────────────────────────────

def build_prim_xml(name, desc, ptype, x, y, z, sx, sy, sz, r, g, b, rotate, creator_id="96c38396-5692-4e0d-a54a-6c58ae7029da"):
    part_uuid   = str(uuid.uuid4())
    folder_uuid = str(uuid.uuid4())
    shape_uuid  = str(uuid.uuid4())
    now         = int(time.time())

    geo = PRIM_TYPES.get(ptype, PRIM_TYPES["cylinder"])

    # Rotation
    if rotate:
        rot_x, rot_y, rot_z, rot_w = 0.7071, 0, 0, 0.7071  # 90° on X
    else:
        rot_x, rot_y, rot_z, rot_w = 0, 0, 0, 1

    # Color components
    color_r = str(min(255, max(0, r)))
    color_g = str(min(255, max(0, g)))
    color_b = str(min(255, max(0, b)))

    xml_text = f'''<scene>
<SceneObjectGroup>
<SceneObjectPart xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema">
<AllowedDrop>false</AllowedDrop>
<CreatorID><UUID>{creator_id}</UUID></CreatorID>
<FolderID><UUID>{folder_uuid}</UUID></FolderID>
<InventorySerial>1</InventorySerial>
<TaskInventory/>
<UUID><UUID>{part_uuid}</UUID></UUID>
<LocalId>0</LocalId>
<Name>{html.escape(name)}</Name>
<Material>3</Material>
<PassTouches>false</PassTouches>
<PassCollisions>false</PassCollisions>
<RegionHandle>1099511628032000</RegionHandle>
<ScriptAccessPin>0</ScriptAccessPin>
<GroupPosition><X>{x:.4f}</X><Y>{y:.4f}</Y><Z>{z:.4f}</Z></GroupPosition>
<OffsetPosition><X>0</X><Y>0</Y><Z>0</Z></OffsetPosition>
<RotationOffset><X>{rot_x}</X><Y>{rot_y}</Y><Z>{rot_z}</Z><W>{rot_w}</W></RotationOffset>
<Velocity><X>0</X><Y>0</Y><Z>0</Z></Velocity>
<AngularVelocity><X>0</X><Y>0</Y><Z>0</Z></AngularVelocity>
<Acceleration><X>0</X><Y>0</Y><Z>0</Z></Acceleration>
<Description>{html.escape(desc)}</Description>
<Color><R>{color_r}</R><G>{color_g}</G><B>{color_b}</B><A>255</A></Color>
<Text></Text>
<SitName></SitName>
<TouchName></TouchName>
<LinkNum>0</LinkNum>
<ClickAction>0</ClickAction>
<Shape>
<ProfileCurve>{geo["profile_curve"]}</ProfileCurve>
<TextureEntry>AAAAAAAAIiIzMxAAAAAQNgAAAAAAAAAAgD8AAACAPwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA==</TextureEntry>
<ExtraParams>AA==</ExtraParams>
<PathBegin>0</PathBegin>
<PathCurve>{geo["path_curve"]}</PathCurve>
<PathEnd>0</PathEnd>
<PathRadiusOffset>0</PathRadiusOffset>
<PathRevolutions>0</PathRevolutions>
<PathScaleX>100</PathScaleX>
<PathScaleY>100</PathScaleY>
<PathShearX>0</PathShearX>
<PathShearY>0</PathShearY>
<PathSkew>0</PathSkew>
<PathTaperX>0</PathTaperX>
<PathTaperY>0</PathTaperY>
<PathTwist>0</PathTwist>
<PathTwistBegin>0</PathTwistBegin>
<PCode>9</PCode>
<ProfileBegin>0</ProfileBegin>
<ProfileEnd>0</ProfileEnd>
<ProfileHollow>0</ProfileHollow>
<State>0</State>
<LastAttachPoint>0</LastAttachPoint>
<ProfileShape>{geo["profile_shape"]}</ProfileShape>
<HollowShape>Same</HollowShape>
<SculptTexture><UUID>00000000-0000-0000-0000-000000000000</UUID></SculptTexture>
<SculptType>0</SculptType>
<FlexiEntry>false</FlexiEntry>
<LightEntry>false</LightEntry>
<SculptEntry>false</SculptEntry>
</Shape>
<Scale><X>{sx}</X><Y>{sy}</Y><Z>{sz}</Z></Scale>
<PCode>9</PCode>
<ParentID>0</ParentID>
<ParentPartID>0</ParentPartID>
<CreationDate>{now}</CreationDate>
<CreatorID><UUID>{creator_id}</UUID></CreatorID>
<OwnerID><UUID>{creator_id}</UUID></OwnerID>
<GroupID><UUID>00000000-0000-0000-0000-000000000000</UUID></GroupID>
<LastOwnerID><UUID>{creator_id}</UUID></LastOwnerID>
<BasePermissions>2147483647</BasePermissions>
<CurrentPermissions>2147483647</CurrentPermissions>
<EveryonePermissions>0</EveryonePermissions>
<GroupPermissions>0</GroupPermissions>
<NextPermissions>532480</NextPermissions>
<PermsGranter><UUID>00000000-0000-0000-0000-000000000000</UUID></PermsGranter>
<PermsMask>0</PermsMask>
<OwnerChanged>false</OwnerChanged>
<PhysicsShapeType>0</PhysicsShapeType>
<Density>1000</Density>
<GravityModifier>1</GravityModifier>
<Friction>0.6</Friction>
<Restitution>0.5</Restitution>
<SalePrice>0</SalePrice>
<SaleType>none</SaleType>
<SitTargetOrientation><X>0</X><Y>0</Y><Z>0</Z><W>1</W></SitTargetOrientation>
<SitTargetPosition><X>0</X><Y>0</Y><Z>0</Z></SitTargetPosition>
<SitTargetPositionLL><X>0</X><Y>0</Y><Z>0</Z></SitTargetPositionLL>
<SitTargetOrientationLL><X>0</X><Y>0</Y><Z>0</Z><W>1</W></SitTargetOrientationLL>
</SceneObjectPart>
<OtherParts/>
</SceneObjectGroup>
</scene>'''
    return xml_text

# ── main ──────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(usage=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name"); ap.add_argument("--desc", default="")
    ap.add_argument("--type", default="cylinder")
    ap.add_argument("--x", type=float); ap.add_argument("--y", type=float); ap.add_argument("--z", type=float)
    ap.add_argument("--sx", type=float, default=0.5)
    ap.add_argument("--sy", type=float, default=0.5)
    ap.add_argument("--sz", type=float)
    ap.add_argument("--height", type=float)
    ap.add_argument("--r", type=int, default=140); ap.add_argument("--g", type=int, default=69)
    ap.add_argument("--b", type=int, default=18)
    ap.add_argument("--rotate", action="store_true")
    args = ap.parse_args()

    name = args.name or "MyPrim"
    ptype = args.type.lower()
    if ptype not in PRIM_TYPES:
        print(f"Error: unknown type '{ptype}'. Options: {', '.join(PRIM_TYPES)}", file=sys.stderr)
        sys.exit(1)

    # Height defaults
    sz = args.sz or args.height or 2.0
    if ptype == "cylinder" and args.height:
        # height is the Z dimension (tall), x/y are radius
        sz = args.height

    session_id = get_session()
    cmd(session_id, "show version")
    time.sleep(0.3)
    cmd(session_id, "ReadResponses")

    # Get avatar position if not all coords provided
    ax, ay, az = args.x, args.y, args.z
    if ax is None or ay is None or az is None:
        av_x, av_y, av_z = get_avatar_pos(session_id)
        ax = args.x if args.x is not None else (av_x + 3 if av_x else 122.41)
        ay = args.y if args.y is not None else (av_y if av_y else 126.05)
        az = args.z if args.z is not None else (av_z + 0.0 if av_z else 26.0)

    # Adjust position for cylinder height (center = base + half height)
    z_center = az + sz / 2

    xml_text = build_prim_xml(name, args.desc, ptype, ax, ay, z_center,
                               args.sx, args.sy, sz, args.r, args.g, args.b, args.rotate)

    xml_path = "/tmp/create_prim.xml"
    with open(xml_path, "w", encoding="utf-8") as f:
        f.write(xml_text)

    lines = cmd(session_id, f"load xml2 {xml_path}")
    success = any("Command error" not in l and l.strip() for l in lines)
    errors = [l for l in lines if "error" in l.lower() or "failed" in l.lower()]

    if errors:
        print("ERRORS:")
        for e in errors:
            print(f"  {e.strip()}")
        sys.exit(1)
    elif success:
        print(f"SUCCESS: Created '{name}' at <{ax:.2f}, {ay:.2f}, {z_center:.3f}>")
        print(f"  Type: {ptype}, Scale: {args.sx}x{args.sy}x{sz}, Color: RGB({args.r},{args.g},{args.b})")
    else:
        print("UNEXPECTED: No success, no errors. Output:")
        for l in lines:
            print(f"  {l}")

if __name__ == "__main__":
    main()