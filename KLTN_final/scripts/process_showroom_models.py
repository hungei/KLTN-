"""
process_showroom_models.py
--------------------------
1. Phân tích cấu trúc, kích thước hộp bao (Bounding Box) và hướng trục của 6 mô hình 3D
   trong `d:\LaptopAI\KLTN-\KLTN_final\showroom`:
   - screen.glb (Màn hình Gaming 3D)
   - gaming_keyboard.glb (Bàn phím cơ Gaming 3D)
   - ice_claw_mouse.glb (Chuột Gaming Ice Claw 3D)
   - mouse_pad_keyboard_pad.glb (Lót chuột & bàn phím XXL 3D)
   - gaming_headphone.glb (Tai nghe Gaming 3D)
   - ghe_gaming.glb (Ghế Gaming Công thái học 3D)
2. Nén tối ưu các Texture 4K nhúng bên trong 6 file .GLB và sao chép vào:
   - `d:\LaptopAI\KLTN-\KLTN_final\client\public\models\showroom\`
   - `d:\LaptopAI\KLTN-\KLTN_final\client\public\models\real\`
"""
import os
import shutil
import struct
import json
import sys

sys.path.insert(0, os.path.dirname(__file__))
from optimize_and_split_3d_models import optimize_glb_file

SHOWROOM_SRC = r"d:\LaptopAI\KLTN-\KLTN_final\showroom"
PUBLIC_SHOWROOM_DST = r"d:\LaptopAI\KLTN-\KLTN_final\client\public\models\showroom"
PUBLIC_REAL_DST = r"d:\LaptopAI\KLTN-\KLTN_final\client\public\models\real"


def inspect_glb_nodes(path):
    with open(path, "rb") as fp:
        magic, ver, length = struct.unpack("<4sII", fp.read(12))
        clen, ctype = struct.unpack("<I4s", fp.read(8))
        j = json.loads(fp.read(clen).decode("utf-8"))
    print(f"\n=== {os.path.basename(path)} ===")
    for ni, n in enumerate(j.get("nodes", [])):
        if "mesh" in n:
            m = j["meshes"][n["mesh"]]
            for pi, p0 in enumerate(m.get("primitives", [])):
                acc = j["accessors"][p0["attributes"]["POSITION"]]
                mat_name = j["materials"][p0["material"]].get("name", "") if "material" in p0 else ""
                mn = [round(x, 3) for x in acc.get("min", [])]
                mx = [round(x, 3) for x in acc.get("max", [])]
                print(f"  Node[{ni}] {n.get('name',''):24s} | Mat={mat_name:18s} | min={mn} max={mx}")


def main():
    os.makedirs(PUBLIC_SHOWROOM_DST, exist_ok=True)
    os.makedirs(PUBLIC_REAL_DST, exist_ok=True)

    total_orig = 0
    total_opt = 0

    for fname in sorted(os.listdir(SHOWROOM_SRC)):
        if not fname.lower().endswith(".glb"):
            continue
        src_path = os.path.join(SHOWROOM_SRC, fname)
        inspect_glb_nodes(src_path)

        dst_showroom = os.path.join(PUBLIC_SHOWROOM_DST, fname)
        shutil.copy2(src_path, dst_showroom)

        stats = optimize_glb_file(dst_showroom, max_tex_dim=1024)
        # Cũng cập nhật lại vào thư mục showroom gốc và /models/real để đồng bộ
        shutil.copy2(dst_showroom, os.path.join(PUBLIC_REAL_DST, fname))
        shutil.copy2(dst_showroom, src_path)

        total_orig += stats["orig"]
        total_opt += stats["new"]
        print(
            f"  -> Optimized {fname}: {stats['orig']/1024/1024:.2f} MB -> {stats['new']/1024/1024:.2f} MB "
            f"(Saved {stats['saved']/1024/1024:.2f} MB)"
        )

    print(
        f"\nSHOWROOM MODELS TOTAL: {total_orig/1024/1024:.2f} MB -> {total_opt/1024/1024:.2f} MB "
        f"(Saved {(total_orig - total_opt)/1024/1024:.2f} MB)"
    )


if __name__ == "__main__":
    main()
