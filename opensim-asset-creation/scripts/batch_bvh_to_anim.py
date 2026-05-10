#!/usr/bin/env python3
"""
Batch BVH to SL Animation Converter
Converts all .bvh files in a directory to .anim format

Usage:
  python batch_bvh_to_anim.py /path/to/bvh/files /path/to/output [--fps 30] [--priority 4]
"""

import os
import sys
import struct
import math
import glob
from concurrent.futures import ThreadPoolExecutor, as_completed

# SL Animation Constants
ANIM_HEADER_SIZE = 48
BASE_FLAGS = 0x00000007

# Bone name mapping: BVH -> Second Life
BVH_TO_SL_BONES = {
    'hip': 'mPelvis',
    'pelvis': 'mPelvis',
    'abdomen': 'mSpine',
    'spine': 'mSpine',
    'chest': 'mSpine2',
    'neck': 'mNeck',
    'head': 'mHead',
    'lcollar': 'mCollarLeft',
    'rcollar': 'mCollarRight',
    'lshoulder': 'mShoulderLeft',
    'rshoulder': 'mShoulderRight',
    'lshldr': 'mShoulderLeft',
    'rshldr': 'mShoulderRight',
    'lupperarm': 'mUpperArmLeft',
    'rupperarm': 'mUpperArmRight',
    'lforearm': 'mElbowLeft',
    'rforearm': 'mElbowRight',
    'lhand': 'mHandLeft',
    'rhand': 'mHandRight',
    'lthigh': 'mHipLeft',
    'rthigh': 'mHipRight',
    'lhip': 'mHipLeft',
    'rhip': 'mHipRight',
    'lshin': 'mKneeLeft',
    'rshin': 'mKneeRight',
    'lknee': 'mKneeLeft',
    'rknee': 'mKneeRight',
    'lfoot': 'mFootLeft',
    'rfoot': 'mFootRight',
    'lankle': 'mFootLeft',
    'rankle': 'mFootRight',
}

def bvh_name_to_sl(name):
    """Convert BVH bone name to SL bone name"""
    name_lower = name.lower().strip()
    if name_lower in BVH_TO_SL_BONES:
        return BVH_TO_SL_BONES[name_lower]
    # Try to match partial names
    for bvh, sl in BVH_TO_SL_BONES.items():
        if bvh in name_lower or name_lower in bvh:
            return sl
    return name

def parse_bvh_full(filepath):
    """Full BVH parser with proper channel mapping"""
    with open(filepath, 'r') as f:
        content = f.read()
    
    lines = content.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    
    bones = []
    bone_channels = {}
    bone_order = {}
    bone_offsets = {}
    
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        
        if line.startswith('ROOT') or line.startswith('JOINT'):
            name = line.split()[1]
            bones.append(name)
            bone_channels[name] = []
            bone_order[name] = []
            bone_offsets[name] = [0, 0, 0]
            
        elif line.startswith('CHANNELS'):
            parts = line.split()
            num_ch = int(parts[1])
            ch_list = parts[2:2+num_ch]
            # Get the last bone we saw
            if bones:
                bone_channels[bones[-1]] = ch_list
                # Extract rotation order from channel names
                rot_order = ''.join([c[0] for c in ch_list if 'rotation' in c.lower()])
                bone_order[bones[-1]] = rot_order if rot_order else 'XYZ'
                
        elif line.startswith('OFFSET') and bones:
            parts = line.split()
            bone_offsets[bones[-1]] = [float(parts[1]), float(parts[2]), float(parts[3])]
            
        elif 'End Site' in line:
            bones.append('_end')
            
        i += 1
    
    # Parse motion
    frame_count = 0
    frame_time = 0.033333
    motion_data = []
    motion_started = False
    
    for line in lines:
        line = line.strip()
        if line == 'MOTION':
            motion_started = True
        elif motion_started:
            if line.startswith('Frames:'):
                frame_count = int(line.split(':')[1])
            elif line.startswith('Frame Time:'):
                frame_time = float(line.split(':')[1])
            elif frame_count > 0 and line and not line.startswith('MOTION'):
                values = [float(x) for x in line.split()]
                if values:
                    motion_data.append(values)
    
    return {
        'bones': [b for b in bones if not b.endswith('_end')],
        'channels': bone_channels,
        'orders': bone_order,
        'offsets': bone_offsets,
        'motion': motion_data,
        'frames': frame_count,
        'frame_time': frame_time
    }

def convert_rotation(rx, ry, rz, order="XZY"):
    """Convert BVH rotation to SL rotation"""
    # Convert to radians
    if abs(rx) > 2*math.pi or abs(ry) > 2*math.pi or abs(rz) > 2*math.pi:
        rx = math.radians(rx)
        ry = math.radians(ry)
        rz = math.radians(rz)
    
    # BVH rotation order: X Z Y -> SL rotation order: Z X Y
    # Just swap: X->Z, Z->X, Y->Y
    return rz, rx, ry

def create_sl_anim(bvh_data, fps=30, priority=4):
    """Create SL animation from parsed BVH data"""
    anim = bytearray()
    
    # Header (48 bytes)
    anim.extend(b'LLSm')  # Version magic
    anim.extend(struct.pack('<I', 0))  # Sub-version
    anim.extend(struct.pack('<I', BASE_FLAGS))  # Flags
    anim.extend(struct.pack('<I', priority))  # Priority
    anim.extend(struct.pack('<f', 0.0))  # Start time
    duration = bvh_data['frames'] / fps
    anim.extend(struct.pack('<f', duration))  # End time
    anim.extend(struct.pack('<I', 1))  # Loop
    anim.extend(struct.pack('<f', 0.0))  # Loop start
    anim.extend(struct.pack('<f', duration))  # Loop end
    anim.extend(struct.pack('<f', 1.0))  # Loop pin
    anim.extend(struct.pack('<I', 0))  # Ease in time
    anim.extend(struct.pack('<f', 0.0))  # Ease out start
    anim.extend(struct.pack('<f', 0.0))  # Ease out end
    
    # Bone count
    bone_count = len(bvh_data['bones'])
    anim.extend(struct.pack('<I', bone_count))
    
    # Keyframe interval (at least 10 per second)
    kf_interval = max(1, fps // 10)
    
    # Process each bone
    motion = bvh_data['motion']
    channels = bvh_data['channels']
    
    for bone_name in bvh_data['bones']:
        sl_name = bvh_name_to_sl(bone_name)
        
        # Get channel indices
        ch_list = channels.get(bone_name, [])
        idx_map = []
        for ch in ch_list:
            if 'Xposition' in ch: idx_map.append(0)
            elif 'Yposition' in ch: idx_map.append(1)
            elif 'Zposition' in ch: idx_map.append(2)
            elif 'Xrotation' in ch: idx_map.append(3)
            elif 'Yrotation' in ch: idx_map.append(4)
            elif 'Zrotation' in ch: idx_map.append(5)
        
        # Generate keyframes
        keyframes = []
        for fi in range(0, bvh_data['frames'], kf_interval):
            if fi < len(motion):
                frame = motion[fi]
                time = fi / fps
                
                # Get rotation from appropriate channels
                rx = frame[idx_map[3]] if len(idx_map) > 3 and idx_map[3] < len(frame) else 0
                ry = frame[idx_map[4]] if len(idx_map) > 4 and idx_map[4] < len(frame) else 0
                rz = frame[idx_map[5]] if len(idx_map) > 5 and idx_map[5] < len(frame) else 0
                
                # Convert rotation
                srz, srx, sry = convert_rotation(rx, ry, rz)
                
                keyframes.append((time, srx, sry, srz))
        
        # Write track
        name_bytes = sl_name.encode('utf-8')
        anim.extend(struct.pack('<I', len(name_bytes)))
        anim.extend(name_bytes)
        anim.extend(struct.pack('<I', len(keyframes)))
        
        for kf in keyframes:
            anim.extend(struct.pack('<ffff', kf[0], kf[1], kf[2], kf[3]))
    
    return bytes(anim)

def convert_file(bvh_path, output_dir, fps=30, priority=4):
    """Convert single BVH file to .anim"""
    try:
        basename = os.path.splitext(os.path.basename(bvh_path))[0]
        output_path = os.path.join(output_dir, basename + '.anim')
        
        print(f"Converting: {bvh_path}")
        bvh_data = parse_bvh_full(bvh_path)
        anim_data = create_sl_anim(bvh_data, fps, priority)
        
        with open(output_path, 'wb') as f:
            f.write(anim_data)
        
        return (basename, True, len(anim_data))
    except Exception as e:
        return (os.path.basename(bvh_path), False, str(e))

def batch_convert(input_dir, output_dir, fps=30, priority=4, workers=4):
    """Batch convert all BVH files"""
    os.makedirs(output_dir, exist_ok=True)
    
    # Find all BVH files (skip _vti_cnf and other metadata dirs)
    bvh_files = []
    for root, dirs, files in os.walk(input_dir):
        # Skip metadata directories
        dirs[:] = [d for d in dirs if not d.startswith('_') and d != 'cnf' and d != 'vti']
        for f in files:
            if f.lower().endswith('.bvh'):
                bvh_files.append(os.path.join(root, f))
    
    print(f"Found {len(bvh_files)} BVH files")
    print(f"Output: {output_dir}")
    print(f"FPS: {fps}, Priority: {priority}")
    print("-" * 50)
    
    success = 0
    failed = 0
    
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(convert_file, f, output_dir, fps, priority): f 
            for f in bvh_files
        }
        
        for future in as_completed(futures):
            name, ok, size = future.result()
            if ok:
                print(f"[OK] {name} ({size} bytes)")
                success += 1
            else:
                print(f"[FAIL] {name}: {size}")
                failed += 1
    
    print("-" * 50)
    print(f"Done: {success} converted, {failed} failed")
    return success, failed

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Batch BVH to SL Animation Converter")
        print("Usage: batch_bvh_to_anim.py <input_dir> <output_dir> [--fps N] [--priority N] [--workers N]")
        print("\nConverts all .bvh files in input_dir to .anim format")
        sys.exit(1)
    
    input_dir = sys.argv[1]
    output_dir = sys.argv[2]
    fps = 30
    priority = 4
    workers = 4
    
    for i in range(3, len(sys.argv)):
        if sys.argv[i] == '--fps' and i+1 < len(sys.argv):
            fps = int(sys.argv[i+1])
        elif sys.argv[i] == '--priority' and i+1 < len(sys.argv):
            priority = int(sys.argv[i+1])
        elif sys.argv[i] == '--workers' and i+1 < len(sys.argv):
            workers = int(sys.argv[i+1])
    
    if os.path.isdir(input_dir):
        batch_convert(input_dir, output_dir, fps, priority, workers)
    else:
        print(f"Error: {input_dir} is not a directory")