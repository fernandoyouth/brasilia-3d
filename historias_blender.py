"""Histórias com dados sobre a maquete branca:
 - População por setor censitário (Censo 2010) em prismas: altura e cor pela densidade (hab/ha).
 - Gabarito das superquadras: blocos que destoam em 2+ pavimentos da régua da faixa (cadastro IDE-DF).
 - Sol e sombra: solstícios de inverno (21/06) e verão (21/12) às 9h e às 15h na 309 Sul.
Roda em segundo plano sobre Brasilia_PlanoPiloto_3D_maquete_branca.blend e salva como _historias.blend."""
import bpy, os, json, math
import numpy as np
from mathutils import Vector
H = os.path.expanduser("~/Brasilia3D")
cena = bpy.context.scene
cena.render.engine = "CYCLES"; cena.cycles.device = "CPU"
cena.cycles.samples = 24; cena.cycles.use_denoising = True
cena.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in cena.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
SO = globals().get("SO")      # lista de renders a fazer (None = todos)


def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


def col(nome):
    c = bpy.data.collections.get(nome)
    if c:
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    else:
        c = bpy.data.collections.new(nome); cena.collection.children.link(c)
    return c


def mat(nome, cor, emis=0.0, rough=0.7):
    m = bpy.data.materials.get(nome) or bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexc(cor); b.inputs["Roughness"].default_value = rough
    if emis:
        b.inputs["Emission Color"].default_value = hexc(cor); b.inputs["Emission Strength"].default_value = emis
    m.diffuse_color = hexc(cor)
    return m


def relevo_z(x, y, dg):
    o = Vector((x, y, 3000))
    for _ in range(80):
        ok, loc, _n, _i, ob, _m = cena.ray_cast(dg, o, Vector((0, 0, -1)))
        if not ok:
            return None
        if "relevo" in ob.name.lower():
            return loc.z
        o = loc - Vector((0, 0, 0.05))
    return None


def prisma(nome, ring, z0, z1, m, colecao):
    ring = ring[:-1] if ring[0] == ring[-1] else ring
    n = len(ring)
    vs = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    fs = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    me = bpy.data.meshes.new(nome); me.from_pydata(vs, [], fs); me.validate()
    o = bpy.data.objects.new(nome, me); o.data.materials.append(m); colecao.objects.link(o)
    return o


def camera(nome, loc, alvo, lente=35, orto=None):
    o = bpy.data.objects.get(nome)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new(nome); cd.lens = lente; cd.clip_end = 60000
    if orto:
        cd.type = "ORTHO"; cd.ortho_scale = orto
    o = bpy.data.objects.new(nome, cd); cena.collection.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def render(cam, out, rx=1920, ry=1080):
    if SO and out not in SO:
        return
    cena.camera = cam
    cena.render.resolution_x, cena.render.resolution_y, cena.render.resolution_percentage = rx, ry, 100
    cena.render.filepath = f"{H}/renders/{out}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDER_OK", out, flush=True)


edif = [o for o in bpy.data.objects if o.name.startswith("Edificações")]
sol = next(o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN")
dg = bpy.context.evaluated_depsgraph_get()

# ---------------- população ----------------
P = json.load(open(f"{H}/scene/populacao.json"))
CP = col("Histórias – População 2010")
rampa = ["#fbf3d5", "#f6d58e", "#f0a95a", "#df7340", "#b8442f", "#7d2a22"]
cortes = [0, 25, 75, 150, 250, 400]
mats_p = [mat(f"Pop – {i}", c, rough=0.8) for i, c in enumerate(rampa)]
for i, s in enumerate(P):
    if s["pop"] <= 0:
        continue
    k = max(j for j, c in enumerate(cortes) if s["dens"] >= c)
    for j, r in enumerate(s["rings"]):
        r = np.array(r)
        c = r.mean(0)
        z = relevo_z(c[0], c[1], dg) or 1050
        # recua 6 m para os prismas não se tocarem
        rr = c + (r - c) * np.clip(1 - 6 / (np.linalg.norm(r - c, axis=1).mean() + 1e-6), 0.5, 1)
        prisma(f"Setor {s['setor']}_{j}", rr.tolist(), z - 2, z + 1.2 * s["dens"] + 3, mats_p[k], CP)
print("PRISMAS_OK", len(CP.objects), flush=True)

# ---------------- gabarito ----------------
G = json.load(open(f"{H}/scene/gabarito_sq.json"))
moda = {100: 8, 200: 9, 300: 8, 400: 4}
CG = col("Histórias – Gabarito das superquadras")
m_alto = mat("Gabarito – acima", "#d1495b", emis=0.4, rough=0.5)
m_baixo = mat("Gabarito – abaixo", "#2f6eb5", emis=0.4, rough=0.5)
m_regua = mat("Gabarito – na régua", "#8f98a3", rough=0.8)
n_a = n_b = 0
for b in G["blocos"]:
    d = b["pav"] - moda[b["faixa"]]
    fora = abs(d) >= 2
    r = np.array(b["ring"]); c = r.mean(0)
    z = relevo_z(c[0], c[1], dg) or 1050
    r = c + (r - c) * (1.35 if fora else 1.04)
    h = max(b.get("alt") or 3 * b["pav"], 4)
    prisma(f"Bloco {b['end']}", r.tolist(), z - 0.5, z + h + (3.0 if fora else 0.6),
           (m_alto if d > 0 else m_baixo) if fora else m_regua, CG)
    n_a += fora and d > 0; n_b += fora and d < 0
print("GABARITO_OK", n_a, n_b, flush=True)

# ---------------- câmeras ----------------
TH = math.radians(-17.3)
cams_gab = {}
for asa in ("N", "S"):
    BC = np.array([b["c"] for b in G["blocos"] if b["end"].startswith("SQ" + asa)])
    gx0, gy0 = BC.min(0); gx1, gy1 = BC.max(0)
    gc = ((gx0 + gx1) / 2, (gy0 + gy1) / 2)
    cams_gab[asa] = camera(f"Câmera – Histórias: gabarito Asa {'Norte' if asa == 'N' else 'Sul'}",
                           (gc[0], gc[1], 6000), (gc[0], gc[1], 1000), orto=1.04 * max(gx1 - gx0, gy1 - gy0) + 350)
    print("GAB_BBOX", asa, gx0, gy0, gx1, gy1, flush=True)
PC = np.array([np.array(r).mean(0) for s in P if s["pop"] > 0 for r in s["rings"]])
pc = PC.mean(0); ext = (PC.max(0) - PC.min(0)).max()
cam_pop = camera("Câmera – Histórias: população", (pc[0] + 0.35 * ext, pc[1] - 0.75 * ext, 1050 + 0.55 * ext),
                 (pc[0], pc[1] + 0.05 * ext, 1000), lente=38)
d309 = next(x for x in json.load(open(f"{H}/scene/congresso.json")) if x["endereco"] == "SQS 309 BL C")
c309 = np.array(d309["ring"]).mean(0)
z309 = d309["z"]
cam_sol = camera("Câmera – Histórias: sol na 309 Sul", (c309[0] - 240, c309[1] - 280, z309 + 185),
                 (c309[0] + 10, c309[1] + 20, z309), lente=32)


ARV = [o for o in bpy.data.objects if any(k in o.name.lower() for k in ("árvore", "arvore", "copa", "ipê", "ipe ", "mata", "massa arb"))]
print("ARVORES", len(ARV), [o.name for o in ARV][:8], flush=True)


def mostra(pop=False, gab=False):
    for o in CP.objects: o.hide_render = not pop
    for o in CG.objects: o.hide_render = not gab
    for o in edif: o.hide_render = pop
    for o in ARV: o.hide_render = gab


sol_orig = (sol.rotation_euler.copy(), sol.data.energy, sol.data.angle)
# vista de dados: sol alto e suave
sol.rotation_euler = (math.radians(35), 0, math.radians(30)); sol.data.energy = 3.5
mostra(pop=True); render(cam_pop, "historia_populacao", 1920, 1080)
mostra(gab=True)
render(cams_gab["N"], "historia_gabarito_norte", 1500, 1500)
render(cams_gab["S"], "historia_gabarito_sul", 1500, 1500)

# ---------------- sol e sombra ----------------
LAT, LON, FUSO = -15.7939, -47.8828, -3


def posicao_sol(dia_ano, hora_local):
    g = 2 * math.pi / 365 * (dia_ano - 1 + (hora_local - 12) / 24)
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g)
                    - 0.040849 * math.sin(2 * g))
    t = hora_local * 60 + eqt + 4 * LON - 60 * FUSO
    ha = math.radians(t / 4 - 180)
    la = math.radians(LAT)
    cz = math.sin(la) * math.sin(decl) + math.cos(la) * math.cos(decl) * math.cos(ha)
    el = math.asin(cz)
    az = math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(decl) * math.cos(la)) + math.pi
    return el, az       # azimute a partir do norte, sentido horário


sol.data.energy = 6.0; sol.data.angle = math.radians(0.5)
mostra()
BG = [n for n in (cena.world.node_tree.nodes if cena.world and cena.world.use_nodes else []) if n.type == "BACKGROUND"]
bg_orig = [n.inputs["Strength"].default_value for n in BG]
for n in BG:
    n.inputs["Strength"].default_value *= 0.3
info = {}
for nome, dia in (("inverno", 172), ("verao", 355)):
    for hh in (9, 15):
        el, az = posicao_sol(dia, hh)
        s = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
        sol.rotation_euler = (-s).to_track_quat("-Z", "Y").to_euler()
        info[f"{nome}_{hh}h"] = {"elevacao": round(math.degrees(el), 1), "azimute": round(math.degrees(az) % 360, 1)}
        render(cam_sol, f"sol_309_{nome}_{hh}h", 1600, 900)
if not SO or any(x.startswith("sol_") for x in SO):
    json.dump(info, open(f"{H}/renders/pagina/sol_posicoes.json", "w"), indent=1)
print("SOL", info, flush=True)
sol.rotation_euler, sol.data.energy, sol.data.angle = sol_orig
for n, v in zip(BG, bg_orig):
    n.inputs["Strength"].default_value = v
mostra()
for o in CP.objects: o.hide_render = True; o.hide_viewport = True
for o in CG.objects: o.hide_render = True; o.hide_viewport = True
bpy.ops.wm.save_as_mainfile(filepath=f"{H}/Brasilia_PlanoPiloto_3D_historias.blend")
print("FIM_OK", flush=True)
