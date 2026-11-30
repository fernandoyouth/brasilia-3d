"""Monta a cena do Plano Piloto no Blender a partir de ~/Brasilia3D/scene (gerado por prep_scene.py)."""
import bpy, bmesh, json, math, os, numpy as np
from mathutils import Vector
S = os.path.expanduser("~/Brasilia3D/scene")
meta = json.load(open(f"{S}/meta.json"))
ESC = meta["escalas"]; LAKE = meta["lake_z"]

# ---------- limpar ----------
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.node_groups, bpy.data.worlds):
    for x in list(blk): blk.remove(x); sc.name = "Plano Piloto"
sc.unit_settings.system = "METRIC"

def coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or sc.collection).children.link(c); return c
def hexc(h, a=1.0):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [a]
def mat(name, color, rough=0.8, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexc(color); b.inputs["Roughness"].default_value = rough
    for k, v in kw.items(): b.inputs[k].default_value = v
    m.diffuse_color = hexc(color); return m
def mesh_obj(name, verts, faces, c, material=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.validate(); me.update()
    ob = bpy.data.objects.new(name, me); c.objects.link(ob)
    if material: me.materials.append(material)
    return ob
def split_faces(fs, fi):
    idx = np.cumsum(fs)[:-1]; return [a.tolist() for a in np.split(fi, idx)]

C_REL = coll("Relevo"); C_ED = coll("Edificações"); C_VIA = coll("Vias")
C_AG = coll("Água"); C_VEG = coll("Vegetação"); C_CULT = coll("Espaços culturais"); C_CAM = coll("Câmeras e luz")

# ---------- relevo ----------
t = np.load(f"{S}/terrain.npz"); Z = t["Z"]; cov = t["cover"]; res = float(t["res"])
ny, nx = Z.shape
xs = float(t["x0"]) + np.arange(nx) * res; ys = float(t["y0"]) + np.arange(ny) * res
GX, GY = np.meshgrid(xs, ys)
V = np.column_stack([GX.ravel(), GY.ravel(), Z.ravel()]).astype(np.float32)
me = bpy.data.meshes.new("Relevo")
me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
i = np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None, :]
quads = np.stack([i, i + 1, i + nx + 1, i + nx], -1).reshape(-1, 4)
me.loops.add(quads.size); me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
me.polygons.add(len(quads)); me.polygons.foreach_set("loop_start", (np.arange(len(quads)) * 4).astype(np.int32))
me.update(calc_edges=True)
a = me.attributes.new("cobertura", "FLOAT", "POINT"); a.data.foreach_set("value", cov.ravel().astype(np.float32))
for p in me.polygons: pass
me.shade_smooth() if hasattr(me, "shade_smooth") else None
rel = bpy.data.objects.new("Relevo", me); C_REL.objects.link(rel)
m = bpy.data.materials.new("Relevo – cobertura"); m.use_nodes = True; nt = m.node_tree
bsdf = nt.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = 0.95
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "cobertura"
mth = nt.nodes.new("ShaderNodeMath"); mth.operation = "DIVIDE"; mth.inputs[1].default_value = 4.0
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
els = cr.color_ramp.elements
els[0].position = 0.0; els[0].color = hexc("#a9a47c")     # cerrado
els[1].position = 0.125; els[1].color = hexc("#d6d0bf")   # área tombada (concreto/gramado claro)
for pos, col in ((0.375, "#7fa065"), (0.625, "#4a6e3e"), (0.875, "#557f95")):
    e = els.new(pos); e.color = hexc(col)
nt.links.new(at.outputs["Fac"], mth.inputs[0]); nt.links.new(mth.outputs[0], cr.inputs[0])
nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
m.diffuse_color = hexc("#cfc9b4"); me.materials.append(m)

# ---------- edificações ----------
CORES = {"Monumental": "#e8e4da", "Residencial": "#4f7d56", "Gregaria": "#b3672f", "Bucolica": "#2f5f45", "Complementar": "#8a8a78"}
NOMES = {"Monumental": "Escala Monumental", "Residencial": "Escala Residencial", "Gregaria": "Escala Gregária",
         "Bucolica": "Escala Bucólica", "Complementar": "Outros setores"}
m_alt = bpy.data.materials.new("Edificações – gradiente de altura"); m_alt.use_nodes = True; nt = m_alt.node_tree
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "altura"
mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Max"].default_value = 60.0
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = hexc("#efe9d8"); cr.color_ramp.elements[1].color = hexc("#7a2e1f")
nt.links.new(at.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], cr.inputs[0])
nt.links.new(cr.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
m_alt.use_fake_user = True
stats = {}
for k, nome in enumerate(ESC):
    f = f"{S}/edif_{k}.npz"
    if not os.path.exists(f): continue
    d = np.load(f)
    c = coll(NOMES[nome], C_ED)
    mt = mat(f"Escala – {NOMES[nome]}", CORES[nome], rough=0.6 if nome == "Monumental" else 0.75)
    ob = mesh_obj(f"Edificações – {NOMES[nome]}", d["v"].tolist(), split_faces(d["fs"], d["fi"]), c, mt)
    me = ob.data
    if len(me.polygons) == len(d["h"]):
        a = me.attributes.new("altura", "FLOAT", "FACE"); a.data.foreach_set("value", d["h"])
        b = me.attributes.new("edif_id", "INT", "FACE"); b.data.foreach_set("value", d["id"])
    stats[nome] = len(set(d["id"].tolist()))

# ---------- vias e água ----------
for fn, nome, cor in (("vias_locais", "Vias locais", "#e3ddc9"), ("vias_rodovias", "Eixos e rodovias", "#f3efe3")):
    d = np.load(f"{S}/{fn}.npz"); mesh_obj(nome, d["v"].tolist(), d["f"].tolist(), C_VIA, mat(nome, cor, 0.9))
m_ag = mat("Água – Lago Paranoá", "#3f6f88", rough=0.06, **{"Specular IOR Level": 0.6} if True else {})
d = np.load(f"{S}/lago.npz"); mesh_obj("Lago Paranoá", d["v"].tolist(), split_faces(d["fs"], d["fi"]), C_AG, m_ag)
d = np.load(f"{S}/rios.npz"); mesh_obj("Córregos", d["v"].tolist(), d["f"].tolist(), C_AG, m_ag)

# ---------- árvores (Geometry Nodes, instâncias) ----------
d = np.load(f"{S}/arvores.npz")
me = bpy.data.meshes.new("Árvores – pontos"); me.vertices.add(len(d["v"])); me.vertices.foreach_set("co", d["v"].ravel())
a = me.attributes.new("escala_arv", "FLOAT", "POINT"); a.data.foreach_set("value", d["s"]); me.update()
arv = bpy.data.objects.new("Árvores", me); C_VEG.objects.link(arv)
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=1, radius=3.2, matrix=__import__("mathutils").Matrix.Translation((0, 0, 6.0)))
bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.35, radius2=0.25, depth=4.0, matrix=__import__("mathutils").Matrix.Translation((0, 0, 2.0)))
tm = bpy.data.meshes.new("Árvore_proto"); bm.to_mesh(tm); bm.free()
tm.materials.append(mat("Copa", "#3e6435", 0.9))
proto = bpy.data.objects.new("Árvore (protótipo)", tm); C_VEG.objects.link(proto); proto.hide_render = True; proto.hide_viewport = True
gn = bpy.data.node_groups.new("Instanciar árvores", "GeometryNodeTree")
gn.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
gn.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
N = gn.nodes; L = gn.links
gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
iop = N.new("GeometryNodeInstanceOnPoints"); oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = proto
na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"; na.inputs["Name"].default_value = "escala_arv"
rv = N.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT_VECTOR"; rv.inputs["Max"].default_value = (0, 0, 6.283)
L.new(gi.outputs[0], iop.inputs["Points"]); L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
L.new(na.outputs["Attribute"], iop.inputs["Scale"]); L.new(rv.outputs["Value"], iop.inputs["Rotation"])
L.new(iop.outputs[0], go.inputs[0])
md = arv.modifiers.new("Árvores", "NODES"); md.node_group = gn

# ---------- espaços culturais ----------
ec = json.load(open(f"{S}/espacos_culturais.json"))
pin = bpy.data.meshes.new("Marcador")
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=6, radius2=6, depth=60,
    matrix=__import__("mathutils").Matrix.Translation((0, 0, 30))); bm.to_mesh(pin); bm.free()
pin.materials.append(mat("Espaço cultural", "#6b5b7a", 0.5, **{"Emission Color": hexc("#9b7bc4"), "Emission Strength": 0.6}))
for x, y, z, nm in ec:
    o = bpy.data.objects.new((nm or "Espaço cultural")[:60], pin); o.location = (x, y, z); C_CULT.objects.link(o)
C_CULT.hide_render = False

# ---------- sol, céu, câmeras ----------
sun = bpy.data.objects.new("Sol (fim de tarde)", bpy.data.lights.new("Sol", "SUN")); C_CAM.objects.link(sun)
sun.data.energy = 4.0; sun.data.angle = math.radians(1.2)
sun.rotation_euler = (math.radians(62), 0, math.radians(-115))   # sol baixo a oeste-noroeste
w = bpy.data.worlds.new("Céu de Brasília"); sc.world = w; w.use_nodes = True
sky = w.node_tree.nodes.new("ShaderNodeTexSky")
for tname in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
    try: sky.sky_type = tname; break
    except Exception: pass
try:
    sky.sun_elevation = math.radians(28); sky.sun_rotation = math.radians(295); sky.altitude = 1100
except Exception: pass
w.node_tree.links.new(sky.outputs[0], w.node_tree.nodes["Background"].inputs[0])
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

def cam(nome, loc, alvo, lente=35):
    cd = bpy.data.cameras.new(nome); cd.lens = lente; cd.clip_start = 1; cd.clip_end = 60000
    o = bpy.data.objects.new(nome, cd); C_CAM.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
c1 = cam("Câmera – Vista aérea das asas", (6500, -7500, 6200), (900, 300, 1100), 30)
c2 = cam("Câmera – Eixo Monumental (da Torre de TV)", (-520, 690, 1240), (2550, -275, 1180), 40)
c3 = cam("Câmera – Esplanada e Congresso", (1150, -120, 1195), (2700, -300, 1185), 28)
c4 = cam("Câmera – Lago e Ponte JK", (8300, -4300, 1500), (5200, -1200, 1050), 35)
sc.camera = c1
r = sc.render; r.resolution_x, r.resolution_y = 2560, 1440
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: r.engine = eng; break
    except Exception: pass
try: sc.view_settings.view_transform = "AgX"
except Exception: pass
for a in bpy.context.screen.areas if bpy.context.screen else []:
    if a.type == "VIEW_3D":
        for s in a.spaces:
            if s.type == "VIEW_3D":
                s.clip_start = 1; s.clip_end = 60000; s.shading.type = "MATERIAL"
                s.region_3d.view_perspective = "CAMERA"
out = os.path.expanduser("~/Brasilia3D/Brasilia_PlanoPiloto_3D.blend")
bpy.ops.wm.save_as_mainfile(filepath=out)
result = {"ok": True, "salvo": out, "edificacoes": stats, "terreno": [nx, ny], "arvores": len(d["v"]) if False else int(len(arv.data.vertices)), "espacos": len(ec)}
