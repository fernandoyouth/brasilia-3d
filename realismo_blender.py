"""Modo realista do Plano Piloto (inspirado no BH3D): ortofoto 2021 no chão e telhados, fachadas procedurais por escala,
pilotis nas superquadras, árvores com copa irregular e ipês, lago reflexivo, céu HDRI. Rodar com Blender -b <arquivo> -P este.py"""
import bpy, bmesh, os, json, math, random
import numpy as np
from mathutils import Matrix, noise, Vector
H = os.path.expanduser("~/Brasilia3D"); TX = f"{H}/textures"
M = bpy.data.materials
def S(socks, name, typ=None): return [x for x in socks if x.name == name and (typ is None or x.type == typ)][0]
def hexc(h, a=1.0):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c] + [a]
def img(path, non_color=False):
    im = bpy.data.images.get(os.path.basename(path)) or bpy.data.images.load(path, check_existing=True)
    if non_color: im.colorspace_settings.name = "Non-Color"
    return im

# ---------------- ortofoto: nó de grupo que devolve a cor da foto na posição XY ----------------
OG = json.load(open(f"{TX}/orto2021_geral_2m.json")); OC = json.load(open(f"{TX}/orto2021_centro_06m.json"))
def orto_group():
    g = bpy.data.node_groups.get("Ortofoto 2021")
    if g: return g
    g = bpy.data.node_groups.new("Ortofoto 2021", "ShaderNodeTree")
    g.interface.new_socket("Cor", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, L = g.nodes, g.links; out = N.new("NodeGroupOutput")
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    def sample(J, fn):
        mx = N.new("ShaderNodeMapRange"); mx.inputs["From Min"].default_value = J["x0"]; mx.inputs["From Max"].default_value = J["x1"]
        my = N.new("ShaderNodeMapRange"); my.inputs["From Min"].default_value = J["y0"]; my.inputs["From Max"].default_value = J["y1"]
        for m in (mx, my): m.clamp = False
        L.new(sp.outputs["X"], mx.inputs["Value"]); L.new(sp.outputs["Y"], my.inputs["Value"])
        cb = N.new("ShaderNodeCombineXYZ"); L.new(mx.outputs["Result"], cb.inputs[0]); L.new(my.outputs["Result"], cb.inputs[1])
        t = N.new("ShaderNodeTexImage"); t.image = img(f"{TX}/{fn}"); t.extension = "EXTEND"; t.interpolation = "Cubic"
        L.new(cb.outputs[0], t.inputs["Vector"])
        # máscara "dentro do mosaico"
        a = N.new("ShaderNodeMath"); a.operation = "COMPARE"; a.inputs[1].default_value = 0.5; a.inputs[2].default_value = 0.499
        b = N.new("ShaderNodeMath"); b.operation = "COMPARE"; b.inputs[1].default_value = 0.5; b.inputs[2].default_value = 0.499
        L.new(mx.outputs["Result"], a.inputs[0]); L.new(my.outputs["Result"], b.inputs[0])
        m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; L.new(a.outputs[0], m.inputs[0]); L.new(b.outputs[0], m.inputs[1])
        return t, m
    tg, _ = sample(OG, "orto2021_geral_2m.jpg"); tc, mc = sample(OC, "orto2021_centro_06m.jpg")
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(mc.outputs[0], S(mix.inputs, "Factor", "VALUE")); L.new(tg.outputs["Color"], S(mix.inputs, "A", "RGBA")); L.new(tc.outputs["Color"], S(mix.inputs, "B", "RGBA"))
    # ajuste: tira um pouco do contraste das sombras gravadas na foto e satura levemente
    hsv = N.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 1.08; hsv.inputs["Value"].default_value = 1.0
    L.new(S(mix.outputs, "Result", "RGBA"), hsv.inputs["Color"])
    gam = N.new("ShaderNodeGamma"); gam.inputs["Gamma"].default_value = 0.88; L.new(hsv.outputs[0], gam.inputs[0])
    L.new(gam.outputs[0], out.inputs[0]); return g

# ---------------- relevo com ortofoto ----------------
OGRP = orto_group()
mt = M.get("Relevo – ortofoto") or M.new("Relevo – ortofoto"); mt.use_nodes = True; nt = mt.node_tree
for n in [n for n in nt.nodes if n.type != "OUTPUT_MATERIAL" and n.type != "BSDF_PRINCIPLED"]: nt.nodes.remove(n)
gn = nt.nodes.new("ShaderNodeGroup"); gn.node_tree = OGRP
bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = 0.9
nt.links.new(gn.outputs[0], bs.inputs["Base Color"])
rel = bpy.data.objects["Relevo"]; rel.data.materials.clear(); rel.data.materials.append(mt)

# ---------------- edifícios: atributos zbase / pilotis ----------------
ESC = {"Monumental": dict(w=1.25, h=3.4, m=0.34, glass="#1b2630", pil=0),
       "Residencial": dict(w=1.45, h=2.95, m=0.52, glass="#22272b", pil=1),
       "Gregária": dict(w=1.6, h=3.5, m=0.12, glass="#2a3d4c", pil=0),
       "Bucólica": dict(w=2.2, h=3.2, m=0.62, glass="#2a2d2f", pil=0),
       "Outros": dict(w=1.9, h=3.2, m=0.55, glass="#2a2d2f", pil=0)}
def kind(name):
    for k in ESC:
        if k.lower()[:5] in name.lower(): return k
    return "Outros"
def facade(kname):
    P = ESC[kname]; name = f"Fachada realista – {kname}"
    if name in M: return M[name]
    m = M.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; bs = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    sn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sn.inputs[0])
    # coordenada ao longo da parede: u = -x*Ny + y*Nx ; v = z - zbase
    a1 = N.new("ShaderNodeMath"); a1.operation = "MULTIPLY"; L.new(sp.outputs["X"], a1.inputs[0]); L.new(sn.outputs["Y"], a1.inputs[1])
    a2 = N.new("ShaderNodeMath"); a2.operation = "MULTIPLY"; L.new(sp.outputs["Y"], a2.inputs[0]); L.new(sn.outputs["X"], a2.inputs[1])
    u = N.new("ShaderNodeMath"); u.operation = "SUBTRACT"; L.new(a2.outputs[0], u.inputs[0]); L.new(a1.outputs[0], u.inputs[1])
    zb = N.new("ShaderNodeAttribute"); zb.attribute_name = "zbase"
    v = N.new("ShaderNodeMath"); v.operation = "SUBTRACT"; L.new(sp.outputs["Z"], v.inputs[0]); L.new(zb.outputs["Fac"], v.inputs[1])
    cb = N.new("ShaderNodeCombineXYZ"); L.new(u.outputs[0], cb.inputs[0]); L.new(v.outputs[0], cb.inputs[1])
    # cor do revestimento por prédio
    eid = N.new("ShaderNodeAttribute"); eid.attribute_name = "edif_id"
    wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "1D"; L.new(eid.outputs["Fac"], wn.inputs["W"])
    ramp = N.new("ShaderNodeValToRGB"); L.new(wn.outputs["Value"], ramp.inputs[0]); cr = ramp.color_ramp; cr.interpolation = "CONSTANT"
    pal = [(0.0, "#e9e6de"), (0.28, "#ddd6c6"), (0.46, "#cfcfcb"), (0.6, "#e6dcc2"), (0.72, "#c9b8a0"), (0.82, "#b9c6cc"), (0.9, "#d8cfb4"), (0.96, "#9a8a76")]
    cr.elements[0].color = hexc(pal[0][1]); cr.elements[1].position = pal[1][0]; cr.elements[1].color = hexc(pal[1][1])
    for pos, col in pal[2:]: e = cr.elements.new(pos); e.color = hexc(col)
    br = N.new("ShaderNodeTexBrick"); br.offset = 0.0; br.squash = 1.0; L.new(cb.outputs[0], br.inputs["Vector"])
    br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = P["w"]; br.inputs["Row Height"].default_value = P["h"]
    br.inputs["Mortar Size"].default_value = P["m"]; br.inputs["Mortar Smooth"].default_value = 0.05
    br.inputs["Color1"].default_value = hexc(P["glass"]); g2 = hexc(P["glass"]); br.inputs["Color2"].default_value = [min(1, c*1.6) for c in g2[:3]] + [1]
    L.new(ramp.outputs["Color"], br.inputs["Mortar"])
    wall = br.outputs["Color"]
    # pilotis: térreo escuro com pilares a cada 6 m (só superquadras)
    if P["pil"]:
        lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 3.3; L.new(v.outputs[0], lt.inputs[0])
        pl = N.new("ShaderNodeTexBrick"); pl.offset = 0.0; L.new(cb.outputs[0], pl.inputs["Vector"])
        pl.inputs["Brick Width"].default_value = 6.0; pl.inputs["Row Height"].default_value = 50.0; pl.inputs["Mortar Size"].default_value = 0.35
        pl.inputs["Color1"].default_value = hexc("#141515"); pl.inputs["Color2"].default_value = hexc("#1d1e1e"); L.new(ramp.outputs["Color"], pl.inputs["Mortar"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        L.new(lt.outputs[0], S(mx.inputs, "Factor", "VALUE")); L.new(wall, S(mx.inputs, "A", "RGBA")); L.new(pl.outputs["Color"], S(mx.inputs, "B", "RGBA"))
        wall = S(mx.outputs, "Result", "RGBA")
    # telhado = ortofoto
    roof = N.new("ShaderNodeMath"); roof.operation = "GREATER_THAN"; roof.inputs[1].default_value = 0.6; L.new(sn.outputs["Z"], roof.inputs[0])
    og = N.new("ShaderNodeGroup"); og.node_tree = OGRP
    fin = N.new("ShaderNodeMix"); fin.data_type = "RGBA"
    L.new(roof.outputs[0], S(fin.inputs, "Factor", "VALUE")); L.new(wall, S(fin.inputs, "A", "RGBA")); L.new(og.outputs[0], S(fin.inputs, "B", "RGBA"))
    L.new(S(fin.outputs, "Result", "RGBA"), bs.inputs["Base Color"])
    # vidro mais liso que o concreto
    rr = N.new("ShaderNodeMapRange"); L.new(br.outputs["Fac"], rr.inputs["Value"]); rr.inputs["To Min"].default_value = 0.18; rr.inputs["To Max"].default_value = 0.75
    L.new(rr.outputs["Result"], bs.inputs["Roughness"])
    m.diffuse_color = hexc("#e2ddd2"); return m

def add_zbase(ob):
    me = ob.data; n = len(me.polygons)
    if n == 0 or "edif_id" not in me.attributes: return
    ids = np.zeros(n, np.int32); me.attributes["edif_id"].data.foreach_get("value", ids)
    ls = np.zeros(n, np.int32); lt = np.zeros(n, np.int32); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt)
    vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
    co = np.zeros(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", co); z = co[2::3]
    fz = np.minimum.reduceat(z[vi], ls)
    u, inv = np.unique(ids, return_inverse=True); bmin = np.full(len(u), 1e9, np.float32); np.minimum.at(bmin, inv, fz)
    zb = (bmin[inv] + 1.0).astype(np.float32)        # base real (a malha desce 1 m abaixo do chão)
    a = me.attributes.get("zbase") or me.attributes.new("zbase", "FLOAT", "FACE"); a.data.foreach_set("value", zb)

edifs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Edificações")]
for o in edifs:
    add_zbase(o)
    if "mat_escala" not in o: o["mat_escala"] = o.data.materials[0].name if o.data.materials else ""
    o["mat_realista"] = facade(kind(o.name)).name

# ---------------- árvores: copa irregular, cores variadas, ipês ----------------
proto = bpy.data.objects.get("Árvore (protótipo)")
if proto:
    bm = bmesh.new(); rnd = random.Random(5)
    for k in range(4):
        r = rnd.uniform(1.6, 2.4); c = Vector((rnd.uniform(-1.4, 1.4), rnd.uniform(-1.4, 1.4), rnd.uniform(5.2, 7.2)))
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(c))
        for v in res["verts"]:
            v.co += (v.co - c).normalized() * noise.noise(v.co * 0.9) * 0.45
            v.co.z = c.z + (v.co.z - c.z) * 0.78
    for f in bm.faces: f.material_index = 0
    tr = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.32, radius2=0.2, depth=5.2, matrix=Matrix.Translation((0, 0, 2.6)))
    for f in {f for v in tr["verts"] for f in v.link_faces}: f.material_index = 1
    me = proto.data; bm.to_mesh(me); bm.free(); me.materials.clear()
    mc = M.get("Copa realista") or M.new("Copa realista"); mc.use_nodes = True; nt = mc.node_tree; N, L = nt.nodes, nt.links
    oi = N.new("ShaderNodeObjectInfo"); rp = N.new("ShaderNodeValToRGB"); L.new(oi.outputs["Random"], rp.inputs[0]); c2 = rp.color_ramp; c2.interpolation = "CONSTANT"
    c2.elements[0].color = hexc("#2f4a25"); c2.elements[1].position = 0.3; c2.elements[1].color = hexc("#3d5a2a")
    for pos, col in ((0.55, "#4b6a32"), (0.78, "#5a7438"), (0.93, "#6a7a3c"), (0.965, "#d9b62a"), (0.985, "#c96aa8")):
        e = c2.elements.new(pos); e.color = hexc(col)
    bsn = N["Principled BSDF"]; L.new(rp.outputs["Color"], bsn.inputs["Base Color"]); bsn.inputs["Roughness"].default_value = 0.85
    for k in ("Subsurface Weight",):
        if k in bsn.inputs: bsn.inputs[k].default_value = 0.08
    mc.diffuse_color = hexc("#3d5a2a")
    mb = M.get("Tronco") or M.new("Tronco"); mb.use_nodes = True; mb.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = hexc("#4a3a2c")
    me.materials.append(mc); me.materials.append(mb)

# ---------------- lago ----------------
ag = M.get("Água – Lago Paranoá")
if ag:
    nt = ag.node_tree; bs = nt.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = hexc("#244b58"); bs.inputs["Roughness"].default_value = 0.04
    if not any(n.type == "BUMP" for n in nt.nodes):
        tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.08
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])

# ---------------- céu HDRI + sol ----------------
w = bpy.context.scene.world; nt = w.node_tree
env = next((n for n in nt.nodes if n.type == "TEX_ENVIRONMENT"), None)
if not env:
    env = nt.nodes.new("ShaderNodeTexEnvironment"); mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    mp.inputs["Rotation"].default_value[2] = math.radians(110)
env.image = img(f"{TX}/kloofendal_48d_partly_cloudy_puresky_4k.hdr")
bg = nt.nodes["Background"]; nt.links.new(env.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.9
sun = next(o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN")
sun.data.energy = 3.6; sun.data.angle = math.radians(0.6); sun.data.color = (1.0, 0.95, 0.88)

# ---------------- alternância de modo ----------------
def aplicar_modo(modo):
    sc = bpy.context.scene
    for o in edifs:
        nm = o["mat_realista"] if modo == "realista" else o["mat_escala"]
        if bpy.data.materials.get(nm): o.data.materials[0] = bpy.data.materials[nm]
    rel.data.materials[0] = mt if modo == "realista" else bpy.data.materials["Relevo – cobertura"]
    for nm in ("Vias locais", "Eixos e rodovias", "Córregos"):
        o = bpy.data.objects.get(nm)
        if o: o.hide_render = (modo == "realista")
    for cn in ("Imóveis funcionais", "Imóveis do Congresso (dados publicados)", "Espaços culturais"):
        c = bpy.data.collections.get(cn)
        if c: c.hide_render = (modo == "realista")
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Base Contrast" if modo == "realista" else sc.view_settings.look
    sc.view_settings.exposure = -0.35 if modo == "realista" else sc.view_settings.exposure
    sc["modo_maquete"] = modo
aplicar_modo("realista")
print("REALISMO_OK", len(edifs))
