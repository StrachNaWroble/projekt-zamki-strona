
import struct
import os

def get_image_info(file_path):
    with open(file_path, 'rb') as f:
        data = f.read(25)
        # PNG signature
        if data[:8] == b'\x89PNG\r\n\x1a\n':
            w, h = struct.unpack('>LL', data[16:24])
            return w, h
        # JPG (simplistic)
        # ... logic for JPG is more complex, assuming PNG provided user said "bez_tla" (no background) usually implies PNG
    return None, None

w, h = get_image_info('/home/duch/projekt-zamki/public/logo_pl_ang_bez_tla.png')
print(f"Dimensions: {w}x{h}")
