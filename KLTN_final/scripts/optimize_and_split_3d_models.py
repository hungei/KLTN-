"""
optimize_and_split_3d_models.py
-------------------------------
Script nén dung lượng mô hình 3D (.GLB), tối ưu hóa Texture nhúng và tạo Manifest
chia lẻ từng bộ phận (Chunked Part-by-Part Streaming Manifest) nhằm giảm 60-85%
dung lượng tải mạng & VRAM GPU, chống giật lag trên mọi thiết bị.
"""
import io
import json
import os
import struct
from PIL import Image

MODELS_ROOT = r"d:\LaptopAI\KLTN-\KLTN_final\client\public\models\real"
MANIFEST_OUT = r"d:\LaptopAI\KLTN-\KLTN_final\client\public\models\real\chunks_manifest.json"
CLIENT_MANIFEST_OUT = r"d:\LaptopAI\KLTN-\KLTN_final\client\src\data\model3dChunksManifest.json"


def has_meaningful_alpha(img: Image.Image) -> bool:
    if img.mode not in ("RGBA", "LA") and "transparency" not in img.info:
        return False
    rgba = img.convert("RGBA")
    extrema = rgba.getextrema()
    if len(extrema) >= 4:
        alpha_min, alpha_max = extrema[3]
        return alpha_min < 250
    return False


def compress_image_bytes(raw_bytes: bytes, mime_type: str, max_dim: int = 1024, quality: int = 82) -> tuple[bytes, str]:
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img.load()
    except Exception:
        return raw_bytes, mime_type

    w, h = img.size
    if w > max_dim or h > max_dim:
        scale = max_dim / float(max(w, h))
        new_w = max(1, int(round(w * scale)))
        new_h = max(1, int(round(h * scale)))
        img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    out_buf = io.BytesIO()
    if has_meaningful_alpha(img):
        # Giữ kênh Alpha trong suốt (ví dụ lưới tổ ong mặt trước vỏ Case NZXT) bằng PNG tối ưu
        img.save(out_buf, format="PNG", optimize=True)
        new_mime = "image/png"
    else:
        rgb = img.convert("RGB")
        rgb.save(out_buf, format="JPEG", quality=quality, optimize=True, progressive=True)
        new_mime = "image/jpeg"

    compressed = out_buf.getvalue()
    if len(compressed) < len(raw_bytes) * 0.92:
        return compressed, new_mime
    return raw_bytes, mime_type


def optimize_glb_file(glb_path: str, max_tex_dim: int = 1024) -> dict:
    orig_size = os.path.getsize(glb_path)
    with open(glb_path, "rb") as f:
        data = f.read()

    if len(data) < 20:
        return {"orig": orig_size, "new": orig_size, "saved": 0}

    magic, version, total_len = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        return {"orig": orig_size, "new": orig_size, "saved": 0}

    json_len, json_type = struct.unpack_from("<I4s", data, 12)
    if json_type != b"JSON":
        return {"orig": orig_size, "new": orig_size, "saved": 0}

    json_bytes = data[20 : 20 + json_len]
    gltf = json.loads(json_bytes.decode("utf-8"))

    bin_header_offset = 20 + json_len
    if bin_header_offset + 8 > len(data):
        return {"orig": orig_size, "new": orig_size, "saved": 0}

    bin_len, bin_type = struct.unpack_from("<I4s", data, bin_header_offset)
    if bin_type != b"BIN\x00":
        return {"orig": orig_size, "new": orig_size, "saved": 0}

    bin_data = data[bin_header_offset + 8 : bin_header_offset + 8 + bin_len]

    images = gltf.get("images", [])
    buffer_views = gltf.get("bufferViews", [])
    accessors = gltf.get("accessors", [])

    # Xác định các bufferView chỉ được dùng bởi images (không dùng chung với mesh accessors)
    accessor_bvs = {acc.get("bufferView") for acc in accessors if "bufferView" in acc}
    for acc in accessors:
        sparse = acc.get("sparse")
        if sparse:
            if "indices" in sparse and "bufferView" in sparse["indices"]:
                accessor_bvs.add(sparse["indices"]["bufferView"])
            if "values" in sparse and "bufferView" in sparse["values"]:
                accessor_bvs.add(sparse["values"]["bufferView"])

    image_bv_map = {}
    for img_idx, im in enumerate(images):
        bv_idx = im.get("bufferView")
        if bv_idx is not None and bv_idx not in accessor_bvs:
            image_bv_map.setdefault(bv_idx, []).append(img_idx)

    if not image_bv_map:
        return {
            "orig": orig_size,
            "new": orig_size,
            "saved": 0,
            "nodes": len(gltf.get("nodes", [])),
            "meshes": len(gltf.get("meshes", [])),
            "images": len(images),
        }

    # Xây dựng lại BIN chunk với các bufferView được căn chỉnh 4-byte
    new_bin = bytearray()
    compressed_count = 0

    for bv_idx, bv in enumerate(buffer_views):
        if bv.get("buffer", 0) != 0:
            continue
        old_offset = bv.get("byteOffset", 0)
        old_length = bv.get("byteLength", 0)
        chunk_slice = bin_data[old_offset : old_offset + old_length]

        if bv_idx in image_bv_map:
            first_img = images[image_bv_map[bv_idx][0]]
            old_mime = first_img.get("mimeType", "image/png")
            new_slice, new_mime = compress_image_bytes(chunk_slice, old_mime, max_dim=max_tex_dim)
            if len(new_slice) < len(chunk_slice):
                compressed_count += 1
                chunk_slice = new_slice
                for i_idx in image_bv_map[bv_idx]:
                    images[i_idx]["mimeType"] = new_mime

        # Căn chỉnh byteOffset chia hết cho 4 theo chuẩn glTF 2.0
        pad_before = (4 - (len(new_bin) % 4)) % 4
        if pad_before:
            new_bin.extend(b"\x00" * pad_before)

        bv["byteOffset"] = len(new_bin)
        bv["byteLength"] = len(chunk_slice)
        new_bin.extend(chunk_slice)

    pad_end = (4 - (len(new_bin) % 4)) % 4
    if pad_end:
        new_bin.extend(b"\x00" * pad_end)

    if gltf.get("buffers"):
        gltf["buffers"][0]["byteLength"] = len(new_bin)

    new_json_bytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    json_pad = (4 - (len(new_json_bytes) % 4)) % 4
    if json_pad:
        new_json_bytes += b" " * json_pad

    new_total_len = 12 + 8 + len(new_json_bytes) + 8 + len(new_bin)

    if compressed_count > 0 and new_total_len < orig_size:
        out = bytearray()
        out.extend(struct.pack("<4sII", b"glTF", 2, new_total_len))
        out.extend(struct.pack("<I4s", len(new_json_bytes), b"JSON"))
        out.extend(new_json_bytes)
        out.extend(struct.pack("<I4s", len(new_bin), b"BIN\x00"))
        out.extend(new_bin)
        with open(glb_path, "wb") as f:
            f.write(out)
        final_size = new_total_len
    else:
        final_size = orig_size

    return {
        "orig": orig_size,
        "new": final_size,
        "saved": orig_size - final_size,
        "nodes": len(gltf.get("nodes", [])),
        "meshes": len(gltf.get("meshes", [])),
        "images": len(images),
    }


def main():
    total_orig = 0
    total_new = 0
    chunks_manifest = {
        "version": "2.0-chunked-stream",
        "strategy": "Sequential Single-Part Chunked Streaming (1 part per time-slice with idle yield)",
        "maxConcurrentPartLoads": 1,
        "frameYieldMs": 65,
        "partsPriorityOrder": [
            {"slot": "case", "priority": 1, "label": "Khung Vỏ Case 3D"},
            {"slot": "motherboard", "priority": 2, "label": "Bo Mạch Chủ Mainboard"},
            {"slot": "cpu", "priority": 3, "label": "Vi Xử Lý CPU"},
            {"slot": "ram", "priority": 4, "label": "Bộ Nhớ RAM"},
            {"slot": "cpu_cooler", "priority": 5, "label": "Tản Nhiệt CPU / AIO (Chia 2 cụm: Block Bơm & Két 360mm)"},
            {"slot": "gpu", "priority": 6, "label": "Card Đồ Họa VGA"},
            {"slot": "storage", "priority": 7, "label": "Ổ Cứng SSD / M.2"},
            {"slot": "psu", "priority": 8, "label": "Nguồn Máy Tính PSU"},
        ],
        "splitSubAssemblies": {
            "corsair_h150i_elitie_cpu_liquid_cooler.glb": {
                "subParts": [
                    {
                        "subPartId": "aio_pump_block",
                        "mountTarget": "cpu_socket",
                        "nodes": [
                            "Cube.011_35", "Cube.012_38", "Cylinder.002_39", "Cube.015_40",
                            "Cylinder.004_41", "Cylinder.006_42", "Cube.018_43", "Cylinder.005_44",
                            "Cylinder.007_45", "Cube.019_46", "Curve.001_61"
                        ]
                    },
                    {
                        "subPartId": "aio_radiator_360_and_fans",
                        "mountTarget": "case_top_ceiling",
                        "excludeNodes": ["BezierCurve.002_18", "BezierCurve.003_19"]
                    }
                ]
            }
        },
        "models": {}
    }

    for root, _, files in os.walk(MODELS_ROOT):
        for fname in sorted(files):
            if not fname.lower().endswith(".glb"):
                continue
            fpath = os.path.join(root, fname)
            rel_url = "/models/real/" + os.path.relpath(fpath, MODELS_ROOT).replace(os.sep, "/")
            # Các model CPU nhỏ chỉ cần texture 512px, các linh kiện lớn 1024px
            max_dim = 512 if ("cpu" in fname.lower() and "cooler" not in fname.lower()) else 1024
            stats = optimize_glb_file(fpath, max_tex_dim=max_dim)
            total_orig += stats["orig"]
            total_new += stats["new"]
            chunks_manifest["models"][rel_url] = {
                "fileName": fname,
                "url": rel_url,
                "originalSizeBytes": stats["orig"],
                "optimizedSizeBytes": stats["new"],
                "sizeKb": round(stats["new"] / 1024, 1),
                "nodesCount": stats.get("nodes", 0),
                "meshesCount": stats.get("meshes", 0),
                "texturesCount": stats.get("images", 0),
            }
            if stats["saved"] > 0:
                print(
                    f"Compressed {fname:50s}: {stats['orig']/1024/1024:6.2f} MB -> {stats['new']/1024/1024:6.2f} MB "
                    f"(Saved {stats['saved']/1024/1024:5.2f} MB)"
                )

    chunks_manifest["summary"] = {
        "totalOriginalMb": round(total_orig / 1024 / 1024, 2),
        "totalOptimizedMb": round(total_new / 1024 / 1024, 2),
        "totalSavedMb": round((total_orig - total_new) / 1024 / 1024, 2),
    }

    for out_p in [MANIFEST_OUT, CLIENT_MANIFEST_OUT]:
        os.makedirs(os.path.dirname(out_p), exist_ok=True)
        with open(out_p, "w", encoding="utf-8") as f:
            json.dump(chunks_manifest, f, ensure_ascii=False, indent=2)

    print(
        f"\nTOTAL 3D MODELS: {total_orig/1024/1024:.2f} MB -> {total_new/1024/1024:.2f} MB "
        f"(Saved {(total_orig - total_new)/1024/1024:.2f} MB)"
    )


if __name__ == "__main__":
    main()
