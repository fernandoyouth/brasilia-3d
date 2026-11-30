"""Marcos de Niemeyer/Lúcio Costa modelados proceduralmente sobre a cena do Plano Piloto.
Substitui as caixas do cadastro (por edif_id) por modelos. Coordenadas locais: origem 190600/8251400 (EPSG 31983)."""
import bpy, bmesh, math, os, numpy as np
from mathutils import Matrix, Vector
S = os.path.expanduser("~/Brasilia3D/scene")
TH = math.radians(-17.3)                         # azimute do Eixo Monumental
U = Vector((math.cos(TH), math.sin(TH), 0)); V = Vector((-math.sin(TH), math.cos(TH), 0))
t = np.load(f"{S}/terrain.npz"); Z = t["Z"]; X0, Y0, RES = float(t["x0"]), float(t["y0"]), float(t["res"])
def zg(x, y):
    j = min(max((x - X0) / RES, 0), Z.shape[1] - 1.001); i = min(max((y - Y0) / RES, 0), Z.shape[0] - 1.001)
    i0, j0 = int(i), int(j); di, dj = i - i0, j - j0
    return float(Z[i0, j0]*(1-di)*(1-dj) + Z[i0+1, j0]*di*(1-dj) + Z[i0, j0+1]*(1-di)*dj + Z[i0+1, j0+1]*di*dj)
def P(base, du=0, dv=0): return Vector(base) + U*du + V*dv

# ---------- coleção e limpeza de rodada anterior ----------
C = bpy.data.collections.get("Marcos de Niemeyer")
if C:
    for o in list(C.objects): bpy.data.objects.remove(o, do_unlink=True)
else:
    C = bpy.data.collections.new("Marcos de Niemeyer"); bpy.context.scene.collection.children.link(C)

# ---------- remover caixas do cadastro substituídas ----------
REPLACE = {25149, 26270, 9485, 9304, 25871, 25060, 25084, 25185, 15057}
removed = 0
for ob in bpy.data.objects:
    if not ob.name.startswith("Edificações") or "edif_id" not in ob.data.attributes: continue
    bm = bmesh.new(); bm.from_mesh(ob.data); lay = bm.faces.layers.int.get("edif_id")
    kill = [f for f in bm.faces if f[lay] in REPLACE]
    if kill:
        removed += len(kill); bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(ob.data); ob.data.update()
    bm.free()

# ---------- materiais ----------
def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c] + [1]
def M(name, col, rough=0.5, metal=0.0, trans=0.0, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexc(col); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k in ("Transmission Weight", "Transmission"):
        if k in b.inputs: b.inputs[k].default_value = trans; break
    b.inputs["Alpha"].default_value = alpha
    if alpha < 1:
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
    m.diffuse_color = hexc(col); return m
CONC = M("Concreto branco Niemeyer", "#f1eee6", 0.45)
CONC2 = M("Concreto aparente", "#cfcac0", 0.7)
VID = M("Vidro escuro", "#1d2a33", 0.05, metal=0.6)
VIDC = M("Vitral da Catedral", "#6fa7b8", 0.05, trans=0.85, alpha=0.55)
ACO = M("Aço", "#a9adb1", 0.35, metal=1.0)
ACO_TORRE = M("Aço da Torre", "#c7c9cb", 0.4, metal=0.8)
AGUA = bpy.data.materials.get("Água – Lago Paranoá") or M("Espelho d'água", "#3f6f88", 0.05)
BRONZE = M("Bronze", "#6e5634", 0.35, metal=1.0)

# ---------- utilitários de malha ----------
def obj(name, bm, mats, loc=(0, 0, 0), rot=TH):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = (0, 0, rot); C.objects.link(o)
    for p in me.polygons: p.use_smooth = False
    return o
def box(bm, c, s, mi=0):
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((s[0], s[1], s[2], 1)))
    for f in {f for v in r["verts"] for f in v.link_faces}: f.material_index = mi
def revolve(bm, prof, seg=48, c=(0, 0, 0), cap_top=True, cap_bot=False, mi=0, a0=0.0, a1=2*math.pi):
    full = abs(a1 - a0 - 2*math.pi) < 1e-6; n = seg if full else seg + 1
    rings = []
    for (r, z) in prof:
        ring = []
        for k in range(n):
            a = a0 + (a1 - a0) * k / seg
            ring.append(bm.verts.new((c[0] + r*math.cos(a), c[1] + r*math.sin(a), c[2] + z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(seg):
            k2 = (k + 1) % n if full else k + 1
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i+1][k2], rings[i+1][k])); f.material_index = mi
    if cap_top and full and prof[-1][0] > 0.01: bm.faces.new(rings[-1]).material_index = mi
    if cap_bot and full and prof[0][0] > 0.01: bm.faces.new(rings[0][::-1]).material_index = mi
def prism(bm, pts, th, mat4, mi=0):
    """perfil 2D (a, z) extrudado com espessura th no eixo y local, transformado por mat4."""
    A = [bm.verts.new(mat4 @ Vector((a, -th/2, z))) for a, z in pts]
    B = [bm.verts.new(mat4 @ Vector((a, th/2, z))) for a, z in pts]
    bm.faces.new(A[::-1]).material_index = mi; bm.faces.new(B).material_index = mi
    n = len(pts)
    for k in range(n):
        bm.faces.new((A[k], A[(k+1) % n], B[(k+1) % n], B[k])).material_index = mi
def frustum(bm, c, b, tp, h, mi=0):
    (bx, by), (tx, ty) = b, tp
    vb = [bm.verts.new((c[0]+sx*bx/2, c[1]+sy*by/2, c[2])) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
    vt = [bm.verts.new((c[0]+sx*tx/2, c[1]+sy*ty/2, c[2]+h)) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
    bm.faces.new(vb[::-1]).material_index = mi; bm.faces.new(vt).material_index = mi
    for k in range(4): bm.faces.new((vb[k], vb[(k+1)%4], vt[(k+1)%4], vt[k])).material_index = mi
def curve_obj(name, paths, radius, mat, loc=(0, 0, 0), rot=0.0, radii=None, res=4):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = radius; cu.bevel_resolution = res
    cu.use_fill_caps = True
    for pi, path in enumerate(paths):
        sp = cu.splines.new("POLY"); sp.points.add(len(path) - 1)
        for k, p in enumerate(path):
            sp.points[k].co = (p[0], p[1], p[2], 1)
            if radii: sp.points[k].radius = radii[pi][k] if isinstance(radii[pi], (list, tuple)) else radii[pi]
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu); o.location = loc; o.rotation_euler = (0, 0, rot); C.objects.link(o); return o

# ============ CONGRESSO NACIONAL ============
CN = Vector((2571, -263, 0))
zw = zg(*P(CN, -90)[:2]); ze = zg(*P(CN, 110)[:2]); zR = max(zw + 0.5, ze + 9)
bm = bmesh.new()
box(bm, (0, 0, (ze + zR)/2 - ze), (85, 215, zR - ze), 0)                     # plataforma (marquise)
box(bm, (-1, 0, (ze + zR)/2 - ze - 0.5), (80, 205, zR - ze - 1.6), 1)          # fachada de vidro recuada
box(bm, (-62, 0, zR - ze - 0.6), (50, 24, 1.2), 0)                             # rampa de acesso pela Esplanada
hR = zR - ze
revolve(bm, [(20, 0), (19.4, 3), (17, 6.5), (12.5, 9.5), (6.5, 11.4), (0.01, 12)], 56, (0, 52, hR), mi=0)       # cúpula do Senado
revolve(bm, [(10, 0), (14, 1.6), (20, 4.2), (26, 8), (30, 11.4), (31.5, 12.6)], 64, (0, -52, hR), mi=0)          # cuba da Câmara
for s in (1, -1):
    box(bm, (64, s*17.5, 50), (11, 24, 100), 0)                                  # torres (28 pav.)
    for k in range(27): box(bm, (64 - 5.6, s*17.5, 3.5 + k*3.6), (0.4, 23.2, 1.2), 1)  # faixas de vidro
    for k in range(27): box(bm, (64 + 5.6, s*17.5, 3.5 + k*3.6), (0.4, 23.2, 1.2), 1)
box(bm, (64, 0, 44), (11, 12, 12), 0)                                            # passarela do "H"
o = obj("Congresso Nacional", bm, [CONC, VID], (CN.x, CN.y, ze))
bm = bmesh.new(); box(bm, (64, 0, 0.15), (70, 230, 0.3)); obj("Congresso – espelho d'água", bm, AGUA, (CN.x, CN.y, ze))

# ============ CATEDRAL ============
CA = Vector((1323, -135, 0)); zc = zg(CA.x, CA.y)
prof = [(29.5, 0), (24, 4), (17, 9), (11.5, 15), (8, 21), (6.6, 26), (7.4, 31), (9.8, 35.5), (12.6, 39), (14.2, 41)]
paths, radii = [], []
for k in range(16):
    a = 2*math.pi*k/16
    paths.append([(r*math.cos(a), r*math.sin(a), z) for r, z in prof])
    radii.append([2.6, 2.1, 1.6, 1.2, 1.0, 0.95, 1.0, 1.05, 0.85, 0.5])
curve_obj("Catedral – 16 pilares", paths, 1.0, CONC, (CA.x, CA.y, zc))
bm = bmesh.new()
revolve(bm, [(28.2, 0.5), (22.8, 4), (15.9, 9), (10.5, 15), (7.0, 21), (5.6, 26), (6.3, 31), (8.4, 35)], 64, mi=0)
obj("Catedral – vitral", bm, VIDC, (CA.x, CA.y, zc), 0)
bm = bmesh.new(); revolve(bm, [(31, 0.2), (46, 0.2)], 64, cap_top=False); obj("Catedral – espelho d'água", bm, AGUA, (CA.x, CA.y, zc), 0)
bm = bmesh.new(); box(bm, (0, -52, 10), (1.2, 4, 20)); box(bm, (0, -52, 21), (3.5, 6, 2)); obj("Catedral – campanário", bm, CONC, (CA.x, CA.y, zc))
for k in range(4):                                                               # os quatro evangelistas
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.7, radius2=0.5, depth=4.5, matrix=Matrix.Translation((0, 0, 2.25)))
    obj(f"Catedral – evangelista {k+1}", bm, BRONZE, tuple(P(CA, -40, -9 + 6*k)) [:2] + (zg(*P(CA, -40, -9 + 6*k)[:2]),), 0)

# ============ MUSEU NACIONAL (cúpula) ============
MU = Vector((1044, -34, 0)); zm = zg(MU.x, MU.y)
bm = bmesh.new()
revolve(bm, [(38*math.cos(math.radians(a)), 26.5*math.sin(math.radians(a)) ) for a in range(0, 91, 6)] , 72, cap_top=False)
obj("Museu Nacional – cúpula", bm, CONC, (MU.x, MU.y, zm), 0)
bm = bmesh.new(); vs = []
N = 40
for k in range(N + 1):
    a = math.radians(-70 + 120*k/N); z = 0.4 + 9.5*k/N
    vs.append([bm.verts.new((r*math.cos(a), r*math.sin(a), z + dz)) for r in (41.5, 45.5) for dz in (0, -0.6)])
for k in range(N):
    a, b = vs[k], vs[k+1]
    for i, j in ((0, 1), (2, 3), (0, 2), (1, 3)):
        bm.faces.new((a[i], b[i], b[j], a[j]))
obj("Museu Nacional – rampa", bm, CONC, (MU.x, MU.y, zm), TH + math.pi)

# ============ TEATRO NACIONAL (pirâmide truncada com relevos de Athos Bulcão) ============
TE = Vector((799, 562, 0)); zt = zg(TE.x, TE.y)
bm = bmesh.new(); frustum(bm, (0, 0, 0), (150, 96), (118, 26), 27.4)
import random; random.seed(3)
for side in (1, -1):
    for _ in range(260):
        u = random.uniform(-62, 62); f = random.uniform(0.06, 0.92); s = random.choice((1.4, 2.0, 2.8, 3.6))
        v = side*(48 - (48 - 13)*f); z = 27.4*f
        if abs(u) > 75 - 16*f: continue
        box(bm, (u, v + side*s*0.25, z + s*0.3), (s, s, s), 0)
obj("Teatro Nacional Cláudio Santoro", bm, CONC2, (TE.x, TE.y, zt))

# ============ TORRE DE TV ============
TV = Vector((-558, 694, 0)); ztv = zg(TV.x, TV.y)
bm = bmesh.new(); frustum(bm, (0, 0, 0), (30, 30), (14, 14), 25); box(bm, (0, 0, 25.75), (22, 22, 1.5))
o = obj("Torre de TV – base", bm, CONC2, (TV.x, TV.y, ztv), TH)
bm = bmesh.new(); levels = list(range(25, 191, 6)); rings = []
for z in levels:
    w = 14 - (14 - 2.4)*(z - 25)/(190 - 25)
    rings.append([bm.verts.new((sx*w/2, sy*w/2, z)) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))])
for i in range(len(rings)):
    for k in range(4): bm.edges.new((rings[i][k], rings[i][(k+1) % 4]))
    if i:
        for k in range(4):
            bm.edges.new((rings[i-1][k], rings[i][k]))
            bm.edges.new((rings[i-1][k], rings[i][(k+1) % 4])); bm.edges.new((rings[i-1][(k+1) % 4], rings[i][k]))
bm.verts.ensure_lookup_table()
segs = [[tuple(e.verts[0].co), tuple(e.verts[1].co)] for e in bm.edges]; bm.free()
curve_obj("Torre de TV – treliça", segs, 0.28, ACO_TORRE, (TV.x, TV.y, ztv), TH, res=1)
bm = bmesh.new()
revolve(bm, [(0.01, 72), (9.5, 72), (9.5, 76.5), (0.01, 76.5)], 32, cap_top=False)    # mirante a 75 m
bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.9, radius2=0.35, depth=34, matrix=Matrix.Translation((0, 0, 207)))
obj("Torre de TV – mirante e antena", bm, [ACO_TORRE], (TV.x, TV.y, ztv), 0)

# ============ PALÁCIOS COM COLUNATA ============
def fin_profile(H, sc=1.0):  # coluna do Planalto/STF vista de lado (perpendicular à fachada)
    return [(0.0, H), (3.6*sc, H), (3.0*sc, 0.72*H), (1.6*sc, 0.36*H), (0.55*sc, 0.0), (0.2*sc, 0.0), (0.55*sc, 0.3*H), (0.9*sc, 0.62*H), (0.6*sc, 0.9*H)]
def palacio_aletas(nome, cen, L, W, H, ncol, sc=1.0, rampa=False):
    zp = zg(cen.x, cen.y); bm = bmesh.new()
    box(bm, (0, 0, H - 0.8), (L + 8, W + 8, 1.6), 0)                              # laje de cobertura
    box(bm, (0, 0, 1.2), (L, W, 0.8), 0)                                          # piso elevado
    box(bm, (0, 0, H/2 + 0.6), (L - 6, W - 6, H - 2.8), 1)                        # caixa de vidro
    for side in (1, -1):
        for k in range(ncol):
            u = -L/2 + 2 + (L - 4)*k/(ncol - 1)
            m4 = Matrix.Translation((u, side*(W/2 + 4), 0)) @ Matrix.Rotation(math.radians(90 if side > 0 else -90), 4, "Z")
            prism(bm, fin_profile(H - 1.6, sc), 0.7, m4, 0)
    if rampa:
        for k in range(20):
            box(bm, (-L*0.18, -(W/2 + 4 + 3 + k*2.6), 1.2 + 0.25*(20 - k) - 0.2), (8, 2.7, 0.4), 0)
    return obj(nome, bm, [CONC, VID], (cen.x, cen.y, zp))
palacio_aletas("Palácio do Planalto", P(CN, 300, 150), 140, 48, 15.5, 13, 1.0, rampa=True)
palacio_aletas("Supremo Tribunal Federal", P(CN, 300, -150), 80, 36, 13.0, 8, 0.85)

# Alvorada: colunas paralelas à fachada (a silhueta famosa)
AL = Vector((7039, 590, 0)); za = zg(AL.x, AL.y) + 0.5
bm = bmesh.new(); L, W, H = 119, 31, 10.0
box(bm, (0, 0, H - 0.6), (L + 6, W + 12, 1.2), 0); box(bm, (0, 0, 1.4), (L, W, 0.8), 0)
box(bm, (0, 0, H/2 + 0.6), (L - 4, W - 2, H - 2.6), 1)
n = 13; sp = (L + 2)/n
def alv(sp, H):
    h = sp/2; pts = [(-h, H - 1.2), (h, H - 1.2)]
    for f in (0.85, 0.65, 0.45, 0.28, 0.14, 0.05): pts.append((h*f**0.75*0.98, (H - 1.2)*f**1.35))
    pts.append((0.0, 0.0))
    for f in (0.05, 0.14, 0.28, 0.45, 0.65, 0.85): pts.append((-h*f**0.75*0.98, (H - 1.2)*f**1.35))
    return pts
for side in (1, -1):
    for k in range(n):
        u = -L/2 + sp/2 + k*sp
        prism(bm, alv(sp, H), 0.6, Matrix.Translation((u, side*(W/2 + 5.5), 0)), 0)
box(bm, (0, -(W/2 + 40), 0.15), (L + 30, 60, 0.3), 2)
obj("Palácio da Alvorada", bm, [CONC, VID, AGUA], (AL.x, AL.y, za), math.radians(-90))

# Itamaraty: arcada sobre espelho d'água
IT = Vector((2208, -402, 0)); zi = zg(IT.x, IT.y)
bm = bmesh.new(); Ls, Ht, Hs, bay = 84.0, 18.0, 11.5, 6.0
box(bm, (0, 0, Ht + 0.9), (Ls + 1, Ls + 1, 1.8), 0)
box(bm, (0, 0, Ht/2 + 1), (Ls - 10, Ls - 10, Ht - 1.2), 1)
def pier(hb):
    pts = [(0.55, 0.0)]
    for k in range(9):
        a = math.pi/2*k/8; pts.append((0.55 + (hb - 0.55)*(1 - math.cos(a)), Hs + (Ht - 1.0 - Hs)*math.sin(a)))
    pts += [(hb, Ht), (-hb, Ht)]
    for k in range(8, -1, -1):
        a = math.pi/2*k/8; pts.append((-0.55 - (hb - 0.55)*(1 - math.cos(a)), Hs + (Ht - 1.0 - Hs)*math.sin(a)))
    pts.append((-0.55, 0.0)); return pts
nb = int(Ls/bay)
for s in range(4):
    R = Matrix.Rotation(math.radians(90*s), 4, "Z")
    for k in range(nb + 1):
        u = -Ls/2 + k*bay
        prism(bm, pier(bay/2), 0.9, R @ Matrix.Translation((u, Ls/2, 0)), 0)
box(bm, (0, 0, 0.25), (Ls + 46, Ls + 46, 0.5), 2)
obj("Palácio Itamaraty", bm, [CONC, VID, AGUA], (IT.x, IT.y, zi))

# ============ MEMORIAL JK (pedestal com a estátua) ============
MJ = Vector((-2763, 1378, 0)); p = P(MJ, 48, 0); zj = zg(p.x, p.y)
bm = bmesh.new(); frustum(bm, (0, 0, 0), (6, 6), (3.2, 3.2), 28)
pts = [(6.5*math.cos(math.radians(a)), 6.5*math.sin(math.radians(a))) for a in range(-100, 101, 10)] + \
      [(4.2*math.cos(math.radians(a)), 4.2*math.sin(math.radians(a))) for a in range(100, -101, -10)]
prism(bm, [(x, 28 + 4 + y) for x, y in pts], 0.9, Matrix.Rotation(math.radians(-15), 4, "Y"), 0)
bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.6, radius2=0.45, depth=4.5, matrix=Matrix.Translation((0, 0, 30.3)))
obj("Memorial JK – pedestal e estátua", bm, CONC, (p.x, p.y, zj))

# ============ PONTE JK ============
lake_z = 1000.0
vr = []
for nm in ("Eixos e rodovias", "Vias locais"):
    ob = bpy.data.objects.get(nm)
    if not ob: continue
    co = np.zeros(len(ob.data.vertices)*3, np.float32); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    sel = (np.hypot(co[:, 0] - 6317, co[:, 1] + 2710) < 900) & (co[:, 2] < lake_z)
    vr.append(co[sel])
vr = np.vstack(vr) if vr else np.zeros((0, 3))
ponte_info = {"pts": int(len(vr))}
# a ponte não está nas vias do cadastro: travessia calculada pela menor largura do lago (≈1.030 m a 130°)
if True:
    ang = math.radians(130.0); Lb = 1200.0; cm = np.array([6275.0, -2879.0]); zd = lake_z + 12
    bm = bmesh.new(); box(bm, (0, 0, 0), (Lb, 24, 1.8), 0)
    for k in range(-int(Lb/2/60), int(Lb/2/60) + 1):
        if abs(k*60) < Lb/2 - 20: box(bm, (k*60, 0, -(zd - lake_z + 2)/2), (5, 10, zd - lake_z + 2), 0)
    obj("Ponte JK – tabuleiro", bm, CONC, (cm[0], cm[1], zd), ang)
    arcs, cab = [], []
    for i, sc in enumerate((-240, 0, 240)):
        pts = []
        for k in range(41):
            f = k/40; x = sc - 120 + 240*f; y = -14 + 28*f; z = 61*math.sin(math.pi*f)
            pts.append((x, y, z))
        arcs.append(pts)
        for k in range(3, 38, 2):
            x, y, z = pts[k]
            for side in (12.5, -12.5): cab.append([(x, y, z), (x, side, 0.9)])
    curve_obj("Ponte JK – arcos", arcs, 1.8, ACO, (cm[0], cm[1], zd), ang, res=3)
    curve_obj("Ponte JK – estais", cab, 0.09, ACO, (cm[0], cm[1], zd), ang, res=1)
    ponte_info.update({"comprimento": round(Lb), "angulo": round(math.degrees(ang), 1), "centro": [round(float(cm[0])), round(float(cm[1]))]})

# ---------- câmeras extras ----------
CC = bpy.data.collections.get("Câmeras e luz") or C
def cam(nome, loc, alvo, lente=35):
    o = bpy.data.objects.get(nome)
    if o: bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new(nome); cd.lens = lente; cd.clip_start = 0.5; cd.clip_end = 60000
    o = bpy.data.objects.new(nome, cd); CC.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
p = P(CA, -95, -55); cam("Câmera – Catedral", (p.x, p.y, zc + 14), (CA.x, CA.y, zc + 20), 30)
p = P(CN, 520, -40); cam("Câmera – Praça dos Três Poderes", (p.x, p.y, ze + 22), (CN.x, CN.y, ze + 40), 28)
p = P(CN, -330, 120); cam("Câmera – Congresso ao entardecer", (p.x, p.y, zw + 35), (CN.x + 40, CN.y, ze + 45), 45)
p = P(TV, 260, -170); cam("Câmera – Torre de TV", (p.x, p.y, ztv + 20), (TV.x, TV.y, ztv + 110), 24)
if "centro" in ponte_info:
    cx, cy = ponte_info["centro"]; a = math.radians(ponte_info["angulo"])
    cam("Câmera – Ponte JK", (cx - 620*math.sin(a) + 200*math.cos(a), cy + 620*math.cos(a) + 200*math.sin(a), lake_z + 40), (cx, cy, lake_z + 30), 30)
cc = bpy.data.collections.get("Espaços culturais")
if cc: cc.hide_render = True
bpy.ops.wm.save_mainfile()
result = {"faces_removidas": removed, "objetos": len(C.objects), "ponte": ponte_info, "z_congresso": [round(ze,1), round(zw,1), round(zR,1)]}
