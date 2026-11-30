"""Camada 'Imóveis funcionais' no Blender: um volume por bloco, colorido pelo órgão majoritário; marcador vermelho = unidade vaga."""
import bpy, bmesh, json, os
from mathutils import Matrix
S = os.path.expanduser("~/Brasilia3D/scene")
data = json.load(open(f"{S}/funcionais.json"))
NOMES = {"MRE": "Itamaraty (MRE)", "SPU": "SPU (outros ministérios)", "MD": "Ministério da Defesa", "PR": "Presidência da República"}
CORES = {"MRE": "#1f5fa8", "SPU": "#d08a1e", "MD": "#5b7a2e", "PR": "#9b2c4e"}
def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c] + [1]
def mat(name, col, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = hexc(col); b.inputs["Roughness"].default_value = 0.55
    if emit: b.inputs["Emission Color"].default_value = hexc(col); b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = hexc(col); return m
top = bpy.data.collections.get("Imóveis funcionais")
if top:
    for c in list(top.children):
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
else:
    top = bpy.data.collections.new("Imóveis funcionais"); bpy.context.scene.collection.children.link(top)
cols = {}
for k, nm in NOMES.items():
    c = bpy.data.collections.new(nm); top.children.link(c); cols[k] = c
cv = bpy.data.collections.new("Com unidade vaga"); top.children.link(cv)
mvago = mat("Funcional – unidade vaga", "#e0301e", emit=1.5)
pin = bpy.data.meshes.new("Marcador vago"); bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=3.0, radius2=0.2, depth=7, matrix=Matrix.Translation((0, 0, 3.5)))
bm.to_mesh(pin); bm.free(); pin.materials.append(mvago)
for d in data:
    bm = bmesh.new(); ring = d["ring"]; n = len(ring); z0, z1 = d["z"] - 1.0, d["z"] + d["h"] + 0.6
    cx = sum(p[0] for p in ring)/n; cy = sum(p[1] for p in ring)/n
    pts = [(cx + (x - cx)*1.03, cy + (y - cy)*1.03) for x, y in ring]   # 3% maior que o prédio, para envolver
    A = [bm.verts.new((x, y, z0)) for x, y in pts]; B = [bm.verts.new((x, y, z1)) for x, y in pts]
    try:
        bm.faces.new(A[::-1]); bm.faces.new(B)
    except ValueError: pass
    for i in range(n): bm.faces.new((A[i], A[(i+1) % n], B[(i+1) % n], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    org = d["orgao"]; nome = d["lote"].replace("SHCS ", "").replace("SHCN ", "")
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); me.materials.append(mat(f"Funcional – {NOMES[org]}", CORES[org]))
    o = bpy.data.objects.new(nome, me); cols[org].objects.link(o)
    o["lote_cadastro"] = d["lote"]; o["unidades_funcionais"] = d["n"]; o["unidades_vagas"] = d["vagos"]
    o["por_orgao"] = ", ".join(f"{k}: {v}" for k, v in d["orgaos"].items())
    o["situacao"] = ", ".join(f"{k}: {v}" for k, v in d["situacao"].items())
    if d["vagos"]:
        p = bpy.data.objects.new(f"Vago – {nome}", pin); p.location = (d["c"][0], d["c"][1], z1 + 1); cv.objects.link(p)
        p["unidades_vagas"] = d["vagos"]
result = {"blocos": len(data), "com_vago": len(cv.objects), "por_orgao": {k: len(c.objects) for k, c in cols.items()}}
