"""Camada 'Imóveis do Congresso (dados publicados)': Câmara em verde-água, Senado em roxo."""
import bpy, bmesh, json, os
S = os.path.expanduser("~/Brasilia3D/scene"); data = json.load(open(f"{S}/congresso.json"))
CORES = {"Câmara": "#14917f", "Senado": "#6c3fb0"}
def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c] + [1]
def mat(name, col):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = hexc(col); b.inputs["Roughness"].default_value = 0.55
    m.diffuse_color = hexc(col); return m
top = bpy.data.collections.get("Imóveis do Congresso (dados publicados)")
if top:
    for c in list(top.children):
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
else:
    top = bpy.data.collections.new("Imóveis do Congresso (dados publicados)"); bpy.context.scene.collection.children.link(top)
cols = {}
for k in CORES:
    c = bpy.data.collections.new(f"{k} dos Deputados" if k == "Câmara" else "Senado Federal"); top.children.link(c); cols[k] = c
for d in data:
    bm = bmesh.new(); ring = d["ring"]; n = len(ring); z0, z1 = d["z"] - 1.0, d["z"] + d["h"] + 0.8
    cx = sum(p[0] for p in ring)/n; cy = sum(p[1] for p in ring)/n
    pts = [(cx + (x - cx)*1.04, cy + (y - cy)*1.04) for x, y in ring]
    A = [bm.verts.new((x, y, z0)) for x, y in pts]; B = [bm.verts.new((x, y, z1)) for x, y in pts]
    try: bm.faces.new(A[::-1]); bm.faces.new(B)
    except ValueError: pass
    for i in range(n): bm.faces.new((A[i], A[(i+1) % n], B[(i+1) % n], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(d["endereco"]); bm.to_mesh(me); bm.free(); me.materials.append(mat(f"{d['casa']} – imóveis", CORES[d["casa"]]))
    o = bpy.data.objects.new(f"{d['casa']} – {d['endereco']}", me); cols[d["casa"]].objects.link(o)
    o["categoria"] = d["categoria"]; o["fonte"] = d["fonte"]
    # se o mesmo bloco também aparece na camada do Executivo, esconde lá para não sobrepor
    for c in (bpy.data.collections.get("Imóveis funcionais").children if bpy.data.collections.get("Imóveis funcionais") else []):
        for ob in c.objects:
            if ob.type == "MESH" and ob.get("lote_cadastro") and d["endereco"].replace(" BL ", " ") in ob.name.replace(" BL ", " "):
                ob["tambem_congresso"] = True
result = {k: len(c.objects) for k, c in cols.items()}
