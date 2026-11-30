import os, struct, json
import numpy as np

REAL_DIR = r"d:\LaptopAI\KLTN-\KLTN_final\client\public\models\real"

def quat_to_mat(q):
    x, y, z, w = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0],
        [0, 0, 0, 1]
    ], dtype=float)

def node_mat(n):
    if "matrix" in n:
        return np.array(n["matrix"], dtype=float).reshape((4, 4)).T
    t = n.get("translation", [0, 0, 0])
    r = n.get("rotation", [0, 0, 0, 1])
    s = n.get("scale", [1, 1, 1])
    T = np.eye(4)
    T[:3, 3] = t
    R = quat_to_mat(r)
    S = np.diag([s[0], s[1], s[2], 1.0])
    return T @ R @ S

def load_verts_and_normals(rel_path):
    p = os.path.join(REAL_DIR, rel_path)
    with open(p, "rb") as fp:
        magic, ver, length = struct.unpack("<4sII", fp.read(12))
        clen, ctype = struct.unpack("<I4s", fp.read(8))
        j = json.loads(fp.read(clen).decode("utf-8"))
        blen, btype = struct.unpack("<I4s", fp.read(8))
        bin_data = fp.read(blen)
    nodes = j.get("nodes", [])
    meshes = j.get("meshes", [])
    accessors = j.get("accessors", [])
    buffer_views = j.get("bufferViews", [])
    roots = j.get("scenes", [{"nodes": [0]}])[0].get("nodes", [0])
    verts = []
    def dfs(nid, pm):
        n = nodes[nid]
        m = pm @ node_mat(n)
        if "mesh" in n:
            for prim in meshes[n["mesh"]].get("primitives", []):
                p_idx = prim.get("attributes", {}).get("POSITION")
                if p_idx is not None:
                    acc = accessors[p_idx]
                    bv = buffer_views[acc["bufferView"]]
                    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                    count = acc["count"]
                    stride = bv.get("byteStride", 12)
                    if stride == 12:
                        arr = np.frombuffer(bin_data, dtype=np.float32, count=count * 3, offset=offset).reshape((count, 3))
                    else:
                        raw = np.frombuffer(bin_data, dtype=np.uint8, count=count * stride, offset=offset).reshape((count, stride))
                        arr = np.frombuffer(raw[:, :12].tobytes(), dtype=np.float32).reshape((count, 3))
                    pts = (np.hstack([arr, np.ones((len(arr), 1))]) @ m.T)[:, :3]
                    verts.append(pts)
        for c in n.get("children", []):
            dfs(c, m)
    for r in roots:
        dfs(r, np.eye(4))
    return np.vstack(verts), j

for f in ["asus_rog_rtx_5070_oc__pbr.glb", "msi_geforce_rtx_5070_ventus_3x_oc.glb", "cooler_master_cpu_cooler.glb", "hyper_212_spectrum.glb"]:
    v, j = load_verts_and_normals(f)
    mn, mx = v.min(axis=0), v.max(axis=0)
    ext = mx - mn
    print(f"\n=== {f} ===")
    print(f"min={np.round(mn, 4).tolist()} | max={np.round(mx, 4).tolist()} | ext={np.round(ext, 4).tolist()}")
    # Slice along each axis in 5 bins to see where protrusions (I/O bracket, PCIe tab, heatpipes) live!
    for ax, ax_name in enumerate(['X', 'Y', 'Z']):
        print(f"  Slices along {ax_name}:")
        for b in range(5):
            lo = mn[ax] + (b / 5.0) * ext[ax]
            hi = mn[ax] + ((b + 1) / 5.0) * ext[ax]
            sub = v[(v[:, ax] >= lo) & (v[:, ax] <= hi)]
            if len(sub):
                smn, smx = sub.min(axis=0), sub.max(axis=0)
                print(f"    bin {b} [{lo:.3f}..{hi:.3f}] (#pts={len(sub):5d}): min={np.round(smn,3).tolist()} max={np.round(smx,3).tolist()} span={np.round(smx-smn,3).tolist()}")
