# OpenSimulator XML2 Prim Creation Reference

## ⚠️ Known Bug: `load xml2` Silently Fails

**Confirmed on OpenSim 0.9.3.0:** `load xml2` returns to the prompt with no error, but objects are **NOT** added to the scene. `show object name <name>` finds nothing afterward.

**Cause:** SceneXmlLoader deserializes XML without parse errors, but AddSceneObject() silently drops the object — suspected UUID collision or internal state issue in this version.

**Workaround:** Use `llRezObject()` in an LSL script inside a rezzer prim. See `references/lsl-functions.md` → `llRezObject`. Console has no working prim creation command.

This reference documents the XML2 format that *should* work once the bug is fixed in a future OpenSim version.

## The XML2 Format

This is the XML2 SceneObjectGroup format that OpenSim successfully loads via `load xml2`. Derived from a working `save xml2` export.

```xml
<scene>
<SceneObjectGroup>
<SceneObjectPart xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema">
<AllowedDrop>false</AllowedDrop>
<CreatorID><UUID>CREATOR-UUID-HERE</UUID></CreatorID>
<FolderID><UUID>FOLDER-UUID-HERE</UUID></FolderID>
<InventorySerial>1</InventorySerial>
<TaskInventory/>
<UUID><UUID>PRIM-UUID-HERE</UUID></UUID>
<LocalId>0</LocalId>
<Name>CylinderName</Name>
<Material>3</Material>
<PassTouches>false</PassTouches>
<PassCollisions>false</PassCollisions>
<RegionHandle>1099511628032000</RegionHandle>
<ScriptAccessPin>0</ScriptAccessPin>
<GroupPosition><X>122.41</X><Y>126.05</Y><Z>27.69</Z></GroupPosition>
<OffsetPosition><X>0</X><Y>0</Y><Z>0</Z></OffsetPosition>
<RotationOffset><X>0</X><Y>0</Y><Z>0</Z><W>1</W></RotationOffset>
<Velocity><X>0</X><Y>0</Y><Z>0</Z></Velocity>
<AngularVelocity><X>0</X><Y>0</Y><Z>0</Z></AngularVelocity>
<Acceleration><X>0</X><Y>0</Y><Z>0</Z></Acceleration>
<Description></Description>
<Color><R>140</R><G>69</G><B>18</B><A>255</A></Color>
<Text></Text>
<SitName></SitName>
<TouchName></TouchName>
<LinkNum>0</LinkNum>
<ClickAction>0</ClickAction>
<Shape>
<ProfileCurve>1</ProfileCurve>
<TextureEntry>AAAAAAAAIiIzMxAAAAAQNgAAAAAAAAAAgD8AAACAPwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA==</TextureEntry>
<ExtraParams>AA==</ExtraParams>
<PathBegin>0</PathBegin>
<PathCurve>16</PathCurve>  <!-- 16=cylinder, 1=sphere, 32=tube -->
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
<ProfileShape>Circle</ProfileShape>  <!-- Circle|Square|HalfCircle|SquareHollow|CircleHollow|HalfSquare -->
<HollowShape>Same</HollowShape>
<SculptTexture><UUID>00000000-0000-0000-0000-000000000000</UUID></SculptTexture>
<SculptType>0</SculptType>
<FlexiEntry>false</FlexiEntry>
<LightEntry>false</LightEntry>
<SculptEntry>false</SculptEntry>
</Shape>
<Scale><X>0.5</X><Y>0.5</Y><Z>5.1</Z></Scale>
<PCode>9</PCode>
<ParentID>0</ParentID>  <!-- 0 for root/unlinked objects -->
<ParentPartID>0</ParentPartID>
<CreationDate>INT_TIMESTAMP</CreationDate>
<CreatorID><UUID>CREATOR-UUID-HERE</UUID></CreatorID>
<OwnerID><UUID>OWNER-UUID-HERE</UUID></OwnerID>
<GroupID><UUID>00000000-0000-0000-0000-000000000000</UUID></GroupID>
<LastOwnerID><UUID>OWNER-UUID-HERE</UUID></LastOwnerID>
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
</scene>
```

## Prim Type Geometry Reference

| Type | PathCurve | ProfileCurve | ProfileShape |
|------|-----------|---------------|--------------|
| Cylinder | 16 | 1 | Circle |
| Box | 16 | 0 | Square |
| Sphere | 1 | 1 | Circle |
| Torus | 32 | 1 | Circle |
| Ring | 32 | 0 | Circle |
| Tube | 32 | 0 | Square |

## REST Console Workflow for Loading

```python
import urllib.request, urllib.parse, xml.etree.ElementTree as ET, time

BASE = "http://127.0.0.1:9000"

def rest_call(url, data=None):
    req = urllib.request.Request(url, data=data.encode() if data else None,
        headers={'Content-Type': 'application/x-www-form-urlencoded'})
    return urllib.request.urlopen(req, timeout=5).read()

def cmd(session_id, command):
    rest_call(f"{BASE}/SessionCommand/", urllib.parse.urlencode({"ID": session_id, "COMMAND": command}))
    time.sleep(0.8)
    try:
        root = ET.fromstring(rest_call(f"{BASE}/ReadResponses/{session_id}/"))
        return [line.text or "" for line in root.iter("Line")]
    except:
        return []

# Start session
resp = ET.fromstring(rest_call(f"{BASE}/StartSession/", urllib.parse.urlencode({"USER": "Test", "PASS": "secret"})))
session_id = resp.find("SessionID").text
cmd(session_id, "show version")  # Prime the session
time.sleep(0.3)
cmd(session_id, "ReadResponses")  # Clear response buffer

# Load the XML2 file
lines = cmd(session_id, 'load xml2 /tmp/my-prim.xml')
errors = [l for l in lines if "error" in l.lower() or "failed" in l.lower()]
if errors:
    print("FAILED:", errors)
else:
    print("SUCCESS")
```

## Common Console Commands for Objects

| Command | Description |
|---------|-------------|
| `show object name "Name"` | Find an object by name, get LocalID and UUID |
| `show object id LOCALID` | Full object details by LocalID |
| `remove object LOCALID` | Delete object by LocalID (not name — name variant may not exist) |
| `edit scale "Name" X Y Z` | Resize object (works — e.g. `edit scale "BrownCylinder" 0.5 0.5 5.1`) |
| `save xml2 /path/file.xml` | Export all prims to XML2 |
| `load xml2 /path/file.xml` | Import prims from XML2 |
| `backup` | Force persistence of all changes |
| `show scene` | Scene stats (Total prims, Avatars, etc.) |
| `show users` | List avatars with position info |

Note: Many edit commands like `edit move`, `edit position`, `move object`, `teleport` return `Invalid command`. `edit scale` does work.