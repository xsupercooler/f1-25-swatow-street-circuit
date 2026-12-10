"""Blender 5.2 headless exporter for authoritative signed 132-zhongshan-pavilion-canonical-r6.blend -> NPZ cache.
Exports BOTH LOD0 and LOD1 single-host geometry mapped cleanly to usr_smallpark_pavilion slots 01..06,
skipping opaque non-emissive 145 观察期灯笼 (handled by glowing usr_rc23_landmark_fixtures — ZERO duplicates!)
and cleanly decimating 145 四向狮座候选 LOD1 for driver-visible real-time triangle budget (~5.5k LOD0 / ~2.0k LOD1).
"""
import json
import math
from pathlib import Path
import bpy
import bmesh
import mathutils
import numpy as np

OUT_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r30_132_export")
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_NPZ = OUT_DIR / "pavilion_132_canonical_r6_lods.npz"
OUT_JSON = OUT_DIR / "pavilion_132_canonical_r6_manifest.json"

# Exact authoritative visible r6 collections (excluding 145 观察期灯笼 to avoid duplicating glowing ERP lanterns!)
LOD0_COLS = [
    "145 骨架和四向可见裙台基底 LOD0",
    "145 原物保留网格 LOD0",
    "145 132 主体和已签台阶石栏 LOD0",
    "145 132 南北题匾和托枋 LOD0",
    "145 实体承托 LOD0",
    "145 裙台和檐板候选 LOD0",
    "145 檐角与格木 LOD0",
    "145 独立宝顶 LOD0",
]
LOD1_COLS = [
    "145 骨架和四向可见裙台基底 LOD1",
    "145 原物保留网格 LOD1",
    "145 132 主体和已签台阶石栏 LOD1",
    "145 132 南北题匾和托枋 LOD1",
    "145 实体承托 LOD1",
    "145 裙台和檐板候选 LOD1",
    "145 檐角与格木 LOD1",
    "145 独立宝顶 LOD1",
]
LION_COL = "145 四向狮座候选 LOD1"  # 15,320 polys -> cleanly decimated to ~5.5k tris LOD0 & ~2.0k tris LOD1!

# Exact material name -> usr_smallpark_pavilion slot ('01'..'06') mapping!
#   01: Gold / ochre ceramic finial, spire & 3-tier ceramic ridge scrollwork
#   02: Emerald-green glazed roof tiles & glazed cylindrical drip tiles (瓦当)
#   03: Granite plinth, steps, stone railings, skirt walls & 4-way stone lions
#   04: Gray stone roof ridges & curved stone eave ribs
#   05: Carved dark mahogany beams, dougong corbels, eave boards, plaques & 2-tier 16-bay open-work lattice windows
#   06: 8 Red lacquered octagonal columns & crimson lower lintel beams
def map_mat_to_slot(mat_name: str, obj_name: str) -> str:
    m = (mat_name or "").strip()
    o = (obj_name or "").strip()
    if any(k in m for k in ("宝顶", "避雷针", "卷草", "浅金赭釉", "ST_GOLD", "金漆字")):
        return "01"
    if any(k in m for k in ("ST_ROOF_TILE", "绿釉", "瓦当")):
        return "02"
    if any(k in m for k in ("ST_STONE_TILE_RIDGE",)):
        return "04"
    if any(k in m for k in ("ST_STONE_LIGHT", "花岗岩", "石缘", "石雕", "狮身")):
        return "03"
    if any(k in m for k in ("ST_WOOD_RED", "朱漆下枋", "朱漆压口", "朱漆小木托")):
        return "06"
    if any(k in m for k in ("ST_WOOD_DARK", "承托", "梁底", "格心", "格边", "面木", "檐板", "南匾", "北匾", "窄侧缘")):
        return "05"
    # Fallback by object name
    if "宝顶" in o or "卷草" in o:
        return "01"
    if "瓷瓦" in o and "ROOF_TILE" in o:
        return "02"
    if "狮" in o or "石" in o or "踏" in o or "裙" in o:
        return "03"
    if "柱" in o:
        return "06"
    return "05"


def extract_collection_tris(col_names, lion_decimate_ratio: float | None):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    slot_data = {f"{i:02d}": {"pos": [], "nrm": [], "uv": []} for i in range(1, 7)}
    col_records = []

    def process_obj(obj, col_label, dec_ratio=None, allow_font=False):
        if obj.type not in (("MESH", "FONT") if allow_font else ("MESH",)):
            return 0
        # Duplicate mesh in memory so we never modify blend file
        eval_obj = obj.evaluated_get(depsgraph)
        if dec_ratio is not None and dec_ratio < 0.999:
            me_src = bpy.data.meshes.new_from_object(eval_obj)
            tmp = bpy.data.objects.new("_tmp_dec", me_src)
            bpy.context.scene.collection.objects.link(tmp)
            mod = tmp.modifiers.new("Dec", "DECIMATE")
            mod.ratio = dec_ratio
            bpy.context.view_layer.update()
            dg2 = bpy.context.evaluated_depsgraph_get()
            tmp_eval = tmp.evaluated_get(dg2)
            me = bpy.data.meshes.new_from_object(tmp_eval)
            bpy.data.objects.remove(tmp, do_unlink=True)
            bpy.data.meshes.remove(me_src, do_unlink=True)
            need_remove_me = True
        elif obj.type == "FONT":
            # Evaluate Blender FONT calligraphy directly into exact vector-faithful 3D mesh!
            me = bpy.data.meshes.new_from_object(eval_obj)
            need_remove_me = True
        else:
            me = eval_obj.to_mesh()
            need_remove_me = False

        me.calc_loop_triangles()
        M = obj.matrix_world
        M_nrm = M.to_3x3().inverted_safe().transposed()
        uv_layer = me.uv_layers.active.data if me.uv_layers.active else None
        mats = me.materials
        verts = me.vertices
        loops = me.loops

        tri_cnt = len(me.loop_triangles)
        # Group by material_index for fast numpy conversion
        by_mat = {}
        for lt in me.loop_triangles:
            mi = lt.material_index
            by_mat.setdefault(mi, []).append(lt)

        for mi, lts in by_mat.items():
            mname = mats[mi].name if (0 <= mi < len(mats) and mats[mi]) else ""
            slot = map_mat_to_slot(mname, obj.name)
            n_t = len(lts)
            p_arr = np.empty((n_t * 3, 3), dtype=np.float32)
            n_arr = np.empty((n_t * 3, 3), dtype=np.float32)
            u_arr = np.empty((n_t * 3, 2), dtype=np.float32)
            k = 0
            for lt in lts:
                # Reverse winding when converting Blender right-handed (X, Y, Z) -> EGO (X, Z, -Y)
                # Wait: det([[1,0,0],[0,0,1],[0,-1,0]]) = +1! Proper rotation (+90 deg around X)!
                # So winding is PRESERVED (det = +1)! Verify face normal matches!
                for li in lt.loops:
                    lp = loops[li]
                    v = M @ verts[lp.vertex_index].co
                    # Blender (X, Y_north, Z_up) -> EGO World (X, Y_up=Z, Z_ego=-Y_north)
                    p_arr[k, 0] = v.x
                    p_arr[k, 1] = v.z
                    p_arr[k, 2] = -v.y
                    nn = (M_nrm @ (lp.normal if lp.normal.length > 1e-6 else lt.normal)).normalized()
                    n_arr[k, 0] = nn.x
                    n_arr[k, 1] = nn.z
                    n_arr[k, 2] = -nn.y
                    if uv_layer is not None:
                        uv = uv_layer[li].uv
                        u_arr[k, 0] = uv.x
                        u_arr[k, 1] = 1.0 - uv.y  # DX11 V-down convention
                    else:
                        # Clean world-scale box projection fallback for procedural Blender materials
                        ax, ay, az = abs(nn.x), abs(nn.z), abs(nn.y)
                        if ay >= ax and ay >= az:
                            u_arr[k, 0] = v.x * 0.35
                            u_arr[k, 1] = v.y * 0.35
                        elif ax >= az:
                            u_arr[k, 0] = v.y * 0.35
                            u_arr[k, 1] = -v.z * 0.35
                        else:
                            u_arr[k, 0] = v.x * 0.35
                            u_arr[k, 1] = -v.z * 0.35
                    k += 1
            slot_data[slot]["pos"].append(p_arr)
            slot_data[slot]["nrm"].append(n_arr)
            slot_data[slot]["uv"].append(u_arr)

        if need_remove_me:
            bpy.data.meshes.remove(me, do_unlink=True)
        else:
            eval_obj.to_mesh_clear()
        return tri_cnt

    for cname in col_names:
        col = bpy.data.collections.get(cname)
        if col is None:
            raise RuntimeError(f"Missing collection: {cname}")
        c_tris = 0
        c_objs = []
        allow_font = ("LOD0" in cname)  # Include crisp 3D vector calligraphy in LOD0; LOD1 keeps clean plaque board!
        for obj in col.objects:
            if obj.type in (("MESH", "FONT") if allow_font else ("MESH",)) and obj.name not in ORIG_OBJ_HIDDEN:
                t = process_obj(obj, cname, None, allow_font=allow_font)
                c_tris += t
                c_objs.append({"name": obj.name, "type": obj.type, "tris": t})
        col_records.append({"collection": cname, "objs": len(c_objs), "tris": c_tris})

    if lion_decimate_ratio is not None:
        lcol = bpy.data.collections.get(LION_COL)
        l_tris = 0
        for obj in lcol.objects:
            if obj.type == "MESH":
                l_tris += process_obj(obj, LION_COL, lion_decimate_ratio)
        col_records.append({"collection": f"{LION_COL} (decimate={lion_decimate_ratio})", "objs": len([o for o in lcol.objects if o.type=='MESH']), "tris": l_tris})

    out = {}
    slot_summary = {}
    for s in sorted(slot_data.keys()):
        if slot_data[s]["pos"]:
            pos = np.concatenate(slot_data[s]["pos"], axis=0)
            nrm = np.concatenate(slot_data[s]["nrm"], axis=0)
            uv = np.concatenate(slot_data[s]["uv"], axis=0)
            out[s] = (pos, nrm, uv)
            slot_summary[s] = {
                "tris": int(len(pos) // 3),
                "ego_y_range": [round(float(pos[:, 1].min()), 3), round(float(pos[:, 1].max()), 3)],
            }
        else:
            out[s] = (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.float32), np.zeros((0, 2), np.float32))
            slot_summary[s] = {"tris": 0, "ego_y_range": None}
    return out, col_records, slot_summary


# Capture original object-level hide_viewport BEFORE unhiding collections!
ORIG_OBJ_HIDDEN = {o.name for o in bpy.data.objects if o.hide_viewport or o.hide_render}


def unhide_all_collections():
    """Ensure every collection evaluates its true parented matrix_world in Blender 5.2,
    while preserving object-level hide_viewport exclusions (e.g. legacy ST_GOLD_DETAIL)!"""
    for col in bpy.data.collections:
        col.hide_viewport = False
    def _walk(lc):
        lc.exclude = False
        lc.hide_viewport = False
        for ch in lc.children:
            _walk(ch)
    _walk(bpy.context.view_layer.layer_collection)
    for o in bpy.data.objects:
        if o.name not in ORIG_OBJ_HIDDEN:
            o.hide_viewport = False
    bpy.context.view_layer.update()


unhide_all_collections()
print("Exporting canonical r6 LOD0...")
lod0, rec0, sum0 = extract_collection_tris(LOD0_COLS, lion_decimate_ratio=0.18)
print("Exporting canonical r6 LOD1...")
lod1, rec1, sum1 = extract_collection_tris(LOD1_COLS, lion_decimate_ratio=0.07)

# Hard assert ZERO outlier vertices outside the Pavilion's 8.0m radius around (-464.492, -144.995)!
for lod_tag, data in (("lod0", lod0), ("lod1", lod1)):
    for s, (pos, nrm, uv) in data.items():
        if len(pos) > 0:
            d = np.hypot(pos[:, 0] - (-464.492), pos[:, 2] - (-144.995))
            if float(d.max()) > 8.0:
                raise RuntimeError(f"OUTLIER DETECTED in {lod_tag} slot {s}: max_d={float(d.max()):.2f}m!")

npz_dict = {}
for lod_tag, data in (("lod0", lod0), ("lod1", lod1)):
    for s, (pos, nrm, uv) in data.items():
        npz_dict[f"{lod_tag}_s{s}_pos"] = pos
        npz_dict[f"{lod_tag}_s{s}_nrm"] = nrm
        npz_dict[f"{lod_tag}_s{s}_uv"] = uv
np.savez_compressed(str(OUT_NPZ), **npz_dict)

manifest = {
    "source_blend": "F125_Shantou/assets/sequential-review-20261204/132-smallpark-zhongshan-pavilion/132-zhongshan-pavilion-canonical-r6.blend",
    "coord_transform": "Blender (X, Y_north, Z_up) -> EGO World (X, Y_up=Z, Z_ego=-Y_north), det=+1 (winding preserved)",
    "excluded_collections": ["145 观察期灯笼 LOD0/LOD1 (avoid duplicating glowing usr_rc23_landmark_fixtures lanterns)"],
    "lod0_collections": rec0,
    "lod0_slots": sum0,
    "lod0_total_tris": sum(v["tris"] for v in sum0.values()),
    "lod1_collections": rec1,
    "lod1_slots": sum1,
    "lod1_total_tris": sum(v["tris"] for v in sum1.values()),
}
OUT_JSON.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(manifest, indent=2, ensure_ascii=False))
