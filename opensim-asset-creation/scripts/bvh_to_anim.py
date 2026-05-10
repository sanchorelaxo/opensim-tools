#!/usr/bin/env python3
"""
BVH to Second Life / OpenSim Animation Converter
Fast version - minimal memory allocation
"""

import sys
import os
import struct
import argparse
import math

ANIM_HEADER_SIZE = 48
BASE_FLAGS = 0x00000007

def bvh_name_to_sl(name):
    """Map BVH bone names to SL bone names"""
    mapping = {
        'hip': 'mPelvis',
        'abdomen': 'mSpine',
        'spine': 'mSpine',
        'chest': 'mSpine2',
        'neck': 'mNeck',
        'head': 'mHead',
        'lcollar': 'mCollarLeft',
        'rcollar': 'mCollarRight',
        'lshldr': 'mShoulderLeft',
        'rshldr': 'mShoulderRight',
        'lforearm': 'mElbowLeft',
        'rforearm': 'mElbowRight',
        'lhand': 'mHandLeft',
        'rhand': 'mHandRight',
        'luparm': 'mUpperArmLeft',
        'ruparm': 'mUpperArmRight',
        'lthigh': 'mHipLeft',
        'rthigh': 'mHipRight',
        'lshin': 'mKneeLeft',
        'rshin': 'mKneeRight',
        'lfoot': 'mFootLeft',
        'rfoot': 'mFootRight',
    }
    return mapping.get(name.lower(), name)

def parse_bvh(filename):
    """Parse BVH file - returns (bones, motion_data, frame_count, frame_time)"""
    bones = []
    motion = []
    frame_count = 0
    frame_time = 0.033333
    
    with open(filename, 'r') as f:
        lines = f.read().replace('\r\n', '\n').replace('\r', '\n').split('\n')
    
    # Parse hierarchy
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith('ROOT') or line.startswith('JOINT'):
            name = line.split()[1]
            bones.append(name)
            i += 1
        elif line.startswith('End Site'):
            bones.append('_end')
            i += 1
        elif '}' in line:
            pass
        i += 1
    
    # Parse motion section
    in_motion = False
    for line in lines:
        line = line.strip()
        if line == 'MOTION':
            in_motion = True
        elif in_motion:
            if line.startswith('Frames:'):
                frame_count = int(line.split(':')[1])
            elif line.startswith('Frame Time:'):
                frame_time = float(line.split(':')[1])
            elif frame_count > 0 and line and not line.startswith('MOTION'):
                values = line.split()
                if len(values) >= 6:  # At least position + some rotation
                    motion.append([float(v) for v in values[:90]])  # Limit per frame
    
    return bones, motion, frame_count, frame_time

def create_anim_header(frames, fps, priority):
    """Create SL animation file header"""
    header = bytearray(ANIM_HEADER_SIZE)
    header[0:4] = b'LLSm'
    header[4:8] = struct.pack('<I', 0)
    header[8:12] = struct.pack('<I', BASE_FLAGS)
    header[12:16] = struct.pack('<I', priority)
    header[16:20] = struct.pack('<f', 0.0)
    duration = frames / fps
    header[20:24] = struct.pack('<f', duration)
    header[24:28] = struct.pack('<I', 1)
    header[28:32] = struct.pack('<f', 0.0)
    header[32:36] = struct.pack('<f', duration)
    header[36:40] = struct.pack('<f', 1.0)
    return header

def bvh_to_anim(input_bvh, output_anim, fps=30, priority=4):
    """Convert BVH to SL animation"""
    print(f"Parsing: {input_bvh}")
    bones, motion, frame_count, frame_time = parse_bvh(input_bvh)
    
    print(f"Bones: {len(bones)}, Frames: {frame_count}, Duration: {frame_count/fps:.2f}s")
    
    # Create animation
    anim = bytearray()
    anim.extend(create_anim_header(frame_count, fps, priority))
    
    # Bone count (without _end markers)
    bone_count = sum(1 for b in bones if not b.endswith('_end'))
    anim.extend(struct.pack('<I', bone_count))
    
    # Simplified keyframe generation
    keyframe_interval = max(1, fps // 10)  # 10 per second min
    channel_count = 6  # position + rotation for root
    
    for bone_name in bones:
        if bone_name.endswith('_end'):
            continue
        
        sl_name = bvh_name_to_sl(bone_name)
        
        # Generate keyframes for this bone
        keyframes = []
        for fi in range(0, frame_count, keyframe_interval):
            if fi < len(motion):
                frame = motion[fi]
                # Simple rotation - just use first 3 rotation channels
                time = fi / fps
                rx = math.radians(frame[3] if len(frame) > 3 else 0)
                ry = math.radians(frame[4] if len(frame) > 4 else 0)
                rz = math.radians(frame[5] if len(frame) > 5 else 0)
                keyframes.append((time, rx, ry, rz))
        
        # Write track
        name_bytes = sl_name.encode('utf-8')
        anim.extend(struct.pack('<I', len(name_bytes)))
        anim.extend(name_bytes)
        anim.extend(struct.pack('<I', len(keyframes)))
        
        for kf in keyframes:
            anim.extend(struct.pack('<ffff', kf[0], kf[1], kf[2], kf[3]))
    
    with open(output_anim, 'wb') as f:
        f.write(anim)
    
    print(f"Written: {output_anim} ({len(anim)} bytes)")

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: bvh_to_anim.py input.bvh output.anim [--fps N] [--priority N]")
        sys.exit(1)
    
    input_bvh = sys.argv[1]
    output_anim = sys.argv[2]
    fps = 30
    priority = 4
    
    for i in range(3, len(sys.argv)):
        if sys.argv[i] == '--fps' and i+1 < len(sys.argv):
            fps = int(sys.argv[i+1])
        elif sys.argv[i] == '--priority' and i+1 < len(sys.argv):
            priority = int(sys.argv[i+1])
    
    if os.path.exists(input_bvh):
        bvh_to_anim(input_bvh, output_anim, fps, priority)
    else:
        print(f"Error: {input_bvh} not found")