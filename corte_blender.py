"""Cortes ortográficos 3D (Esplanada e Superquadra 309 Sul) no estilo ilustrado, com poché (miolo cortado em preto).
A câmera ortográfica tem clip_start no plano de corte: tudo entre a câmera e o plano some; o que foi cortado mostra
as faces internas (backfacing), pintadas de preto."""
import bpy, os, json, math
import numpy as np
from mathutils import Vector
H = os.path.expanduser("~/Brasilia3D")
M = bpy.data.materials


def S(socks, name, typ=None):
    return [x for x in socks if x.name == name and (typ is None or x.type == typ)][0]


def run(path, **kw):
    g = {"__name__": "__x__"}
    g.update(kw)
    exec(open(path).read(), g)


def poche(m, cor=(0.035, 0.03, 0.026, 1)):
    """Mistura preto nas faces vistas por trás (o miolo cortado)."""
    nt = m.node_tree
    if any(n.label == "poché" for n in nt.nodes):
        return
    bs = nt.nodes.get("Principled BSDF")
    if not bs:
        return
    link = next((l for l in nt.links if l.to_socket == bs.inputs["Base Color"]), None)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.label = "poché"
    nt.links.new(geo.outputs["Backfacing"], S(mx.inputs, "Factor", "VALUE"))
    if link:
        nt.links.new(link.from_socket, S(mx.inputs, "A", "RGBA"))
    else:
        S(mx.inputs, "A", "RGBA").default_value = bs.inputs["Base Color"].default_value
    S(mx.inputs, "B", "RGBA").default_value = cor
    nt.links.new(S(mx.outputs, "Result", "RGBA"), bs.inputs["Base Color"])
    # sem brilho no miolo
    rg = nt.nodes.new("ShaderNodeMath"); rg.operation = "MAXIMUM"; rg.inputs[1].default_value = 0.0
    nt.links.new(geo.outputs["Backfacing"], rg.inputs[0])


cena = bpy.context.scene
cena.render.engine = "CYCLES"
cena.cycles.device = "CPU"
cena.cycles.samples = 20
cena.cycles.use_denoising = True
cena.cycles.texture_limit_render = "4096"
run(f"{H}/modo_ilustrado.py", MODO="ilustrado")
for m in M:
    if m.name.startswith("Ilustrado – "):
        poche(m)
CC = bpy.data.collections["Câmeras e luz"]


def chao(x, y):
    dg = bpy.context.evaluated_depsgraph_get()
    o = Vector((x, y, 3000))
    for _ in range(60):   # atravessa prédios e árvores até achar o relevo
        ok, loc, _n, _i, ob, _m = cena.ray_cast(dg, o, Vector((0, 0, -1)))
        if not ok:
            return 1100
        if any(k in ob.name.lower() for k in ("terreno", "relevo")):
            return loc.z
        o = loc - Vector((0, 0, 0.05))
    return 1100


def cam_corte(nome, centro, direcao_linha, dist, largura, z_acima):
    d = Vector((direcao_linha[0], direcao_linha[1], 0)).normalized()
    z_centro = chao(centro[0], centro[1]) + z_acima
    n = Vector((-d.y, d.x, 0))            # câmera olha ao longo de n
    o = bpy.data.objects.get(nome)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new(nome); cd.type = "ORTHO"; cd.ortho_scale = largura
    cd.clip_start = dist; cd.clip_end = dist + 20000
    o = bpy.data.objects.new(nome, cd); CC.objects.link(o)
    o.location = Vector((centro[0], centro[1], z_centro)) - n * dist
    o.rotation_euler = n.to_track_quat("-Z", "Y").to_euler()
    return o


TH = math.radians(-17.3)
U = (math.cos(TH), math.sin(TH))
CN = Vector((2571.0, -263.0, 0))
NU = Vector((-U[1], U[0], 0))
c1 = CN + Vector((U[0], U[1], 0)) * (-1000) - NU * 160   # plano passa pela fileira de ministérios
cam1 = cam_corte("Câmera – Corte da Esplanada", (c1.x, c1.y), U, 3000, 2700, 70)
# superquadra: corte pelo meio do bloco C da 309 Sul, no sentido do lado menor (atravessa o bloco)
d = next(x for x in json.load(open(f"{H}/scene/congresso.json")) if x["endereco"] == "SQS 309 BL C")
ring = np.array(d["ring"]); cxy = ring.mean(0)
_, _, vt = np.linalg.svd(ring - cxy); longo = vt[0]
curto = (-longo[1], longo[0])
cam2 = cam_corte("Câmera – Corte da Superquadra 309 Sul", (cxy[0], cxy[1]), curto, 1500, 360, 28)
for cam, out, rx, ry in ((cam1, "corte_esplanada", 1920, 460), (cam2, "corte_superquadra", 1920, 640)):
    cena.camera = cam
    cena.render.resolution_x, cena.render.resolution_y, cena.render.resolution_percentage = rx, ry, 100
    cena.render.filepath = f"{H}/renders/{out}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDER_OK", out, cam.location.z, flush=True)
run(f"{H}/modo_ilustrado.py", MODO="realista")
cena.camera = bpy.data.objects["Câmera – Vista aérea das asas"]
cena.render.resolution_x, cena.render.resolution_y = 2560, 1440
bpy.ops.wm.save_mainfile()
print("FIM_OK", flush=True)
