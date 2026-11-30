"""Realismo v2: fachadas com profundidade (bump), vidro reflexivo, tipologias de superquadra (faixas, brises, cobogó)
e horizonte com ortofoto espelhada + névoa por distância."""
import bpy, os, json, math
H = os.path.expanduser("~/Brasilia3D"); TX = f"{H}/textures"; M = bpy.data.materials
def S(socks, name, typ=None): return [x for x in socks if x.name == name and (typ is None or x.type == typ)][0]
def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c] + [1]
OGRP = bpy.data.node_groups["Ortofoto 2021"]
ESC = {"Monumental": dict(w=1.25, h=3.4, m=0.46, glass="#3e5566", pil=0, tipos=0),
       "Residencial": dict(w=1.45, h=2.95, m=0.64, glass="#46525a", pil=1, tipos=1),
       "Gregária": dict(w=1.6, h=3.5, m=0.24, glass="#4d6c82", pil=0, tipos=0),
       "Bucólica": dict(w=2.2, h=3.2, m=0.72, glass="#4a545a", pil=0, tipos=0),
       "Outros": dict(w=1.9, h=3.2, m=0.67, glass="#4a545a", pil=0, tipos=0)}
def math_(N, L, op, a, b=None, v=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: L.new(x, n.inputs[i])
    return n.outputs[0]
def mix_rgb(N, L, f, a, b):
    m = N.new("ShaderNodeMix"); m.data_type = "RGBA"
    L.new(f, S(m.inputs, "Factor", "VALUE")) if not isinstance(f, (int, float)) else None
    L.new(a, S(m.inputs, "A", "RGBA")); L.new(b, S(m.inputs, "B", "RGBA")); return S(m.outputs, "Result", "RGBA")
def facade_v2(k):
    P = ESC[k]; name = f"Fachada realista v2 – {k}"
    if name in M: M.remove(M[name])
    m = M.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; bs = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    sn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sn.inputs[0])
    u = math_(N, L, "SUBTRACT", math_(N, L, "MULTIPLY", sp.outputs["Y"], sn.outputs["X"]), math_(N, L, "MULTIPLY", sp.outputs["X"], sn.outputs["Y"]))
    zb = N.new("ShaderNodeAttribute"); zb.attribute_name = "zbase"
    v = math_(N, L, "SUBTRACT", sp.outputs["Z"], zb.outputs["Fac"])
    cb = N.new("ShaderNodeCombineXYZ"); L.new(u, cb.inputs[0]); L.new(v, cb.inputs[1])
    eid = N.new("ShaderNodeAttribute"); eid.attribute_name = "edif_id"
    wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "1D"; L.new(eid.outputs["Fac"], wn.inputs["W"])
    ramp = N.new("ShaderNodeValToRGB"); L.new(wn.outputs["Value"], ramp.inputs[0]); cr = ramp.color_ramp; cr.interpolation = "CONSTANT"
    pal = [(0.0, "#ece9e1"), (0.28, "#ded7c7"), (0.46, "#d2d2ce"), (0.6, "#e8dec4"), (0.72, "#cbbaa2"), (0.82, "#bdcad0"), (0.9, "#dbd2b7"), (0.96, "#a08f7a")]
    cr.elements[0].color = hexc(pal[0][1]); cr.elements[1].position = pal[1][0]; cr.elements[1].color = hexc(pal[1][1])
    for pos, col in pal[2:]: e = cr.elements.new(pos); e.color = hexc(col)
    wallc = ramp.outputs["Color"]
    br = N.new("ShaderNodeTexBrick"); br.offset = 0.0; L.new(cb.outputs[0], br.inputs["Vector"])
    br.inputs["Brick Width"].default_value = P["w"]; br.inputs["Row Height"].default_value = P["h"]; br.inputs["Mortar Size"].default_value = P["m"]
    br.inputs["Mortar Smooth"].default_value = 0.04
    g = hexc(P["glass"]); br.inputs["Color1"].default_value = g; br.inputs["Color2"].default_value = [min(1, c*1.45) for c in g[:3]] + [1]
    L.new(wallc, br.inputs["Mortar"])
    col = br.outputs["Color"]; solid = br.outputs["Fac"]                    # solid=1 parede, 0 vidro
    above = math_(N, L, "GREATER_THAN", v, 3.3)
    if P["tipos"]:
        r = wn.outputs["Value"]
        # (a) faixas de laje a cada pavimento
        fl = math_(N, L, "LESS_THAN", math_(N, L, "MODULO", v, 2.95), 0.42)
        # (b) brises verticais a cada 0,7 m
        bz = math_(N, L, "LESS_THAN", math_(N, L, "FRACT", math_(N, L, "DIVIDE", u, 0.7)), 0.2)
        # (c) cobogó: grade de 0,4 m
        cbu = math_(N, L, "LESS_THAN", math_(N, L, "FRACT", math_(N, L, "DIVIDE", u, 0.4)), 0.28)
        cbv = math_(N, L, "LESS_THAN", math_(N, L, "FRACT", math_(N, L, "DIVIDE", v, 0.4)), 0.28)
        cob = math_(N, L, "SUBTRACT", 1.0, math_(N, L, "MULTIPLY", math_(N, L, "SUBTRACT", 1.0, cbu), math_(N, L, "SUBTRACT", 1.0, cbv)))
        ta = math_(N, L, "LESS_THAN", r, 0.4); tb = math_(N, L, "MULTIPLY", math_(N, L, "GREATER_THAN", r, 0.4), math_(N, L, "LESS_THAN", r, 0.72))
        tc = math_(N, L, "GREATER_THAN", r, 0.72)
        # cobogó só cobre parte da fachada (faixa da circulação): onde u mod 18 < 6
        cobzone = math_(N, L, "LESS_THAN", math_(N, L, "MODULO", math_(N, L, "ABSOLUTE", u), 18.0), 6.5)
        pat = math_(N, L, "ADD", math_(N, L, "ADD", math_(N, L, "MULTIPLY", ta, fl), math_(N, L, "MULTIPLY", tb, bz)),
                    math_(N, L, "MULTIPLY", math_(N, L, "MULTIPLY", tc, cobzone), cob))
        pat = math_(N, L, "MULTIPLY", math_(N, L, "MINIMUM", pat, 1.0), above)
        # faixa de laje em todos (leve), mesmo nos outros tipos
        pat = math_(N, L, "MAXIMUM", pat, math_(N, L, "MULTIPLY", math_(N, L, "MULTIPLY", fl, above), 0.6))
        col = mix_rgb(N, L, pat, col, wallc); solid = math_(N, L, "MAXIMUM", solid, pat)
    if P["pil"]:
        low = math_(N, L, "LESS_THAN", v, 3.3)
        pl = N.new("ShaderNodeTexBrick"); pl.offset = 0.0; L.new(cb.outputs[0], pl.inputs["Vector"])
        pl.inputs["Brick Width"].default_value = 6.0; pl.inputs["Row Height"].default_value = 50.0; pl.inputs["Mortar Size"].default_value = 0.4
        pl.inputs["Color1"].default_value = hexc("#121313"); pl.inputs["Color2"].default_value = hexc("#191a1a"); L.new(wallc, pl.inputs["Mortar"])
        col = mix_rgb(N, L, low, col, pl.outputs["Color"])
        solid = math_(N, L, "ADD", math_(N, L, "MULTIPLY", solid, math_(N, L, "SUBTRACT", 1.0, low)), math_(N, L, "MULTIPLY", pl.outputs["Fac"], low))
    roof = math_(N, L, "GREATER_THAN", sn.outputs["Z"], 0.6)
    og = N.new("ShaderNodeGroup"); og.node_tree = OGRP
    L.new(mix_rgb(N, L, roof, col, og.outputs[0]), bs.inputs["Base Color"])
    # profundidade: vidro recuado (bump) só nas paredes
    hgt = math_(N, L, "MULTIPLY", solid, math_(N, L, "SUBTRACT", 1.0, roof))
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.85; bp.inputs["Distance"].default_value = 0.25
    L.new(hgt, bp.inputs["Height"]); L.new(bp.outputs["Normal"], bs.inputs["Normal"])
    rr = N.new("ShaderNodeMapRange"); L.new(solid, rr.inputs["Value"]); rr.inputs["To Min"].default_value = 0.05; rr.inputs["To Max"].default_value = 0.78
    L.new(rr.outputs["Result"], bs.inputs["Roughness"])
    met = N.new("ShaderNodeMapRange"); L.new(solid, met.inputs["Value"]); met.inputs["To Min"].default_value = 0.45; met.inputs["To Max"].default_value = 0.0
    L.new(met.outputs["Result"], bs.inputs["Metallic"])
    m.diffuse_color = hexc("#e2ddd2"); return m

def kind(name):
    for k in ESC:
        if k.lower()[:5] in name.lower(): return k
    return "Outros"
for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Edificações")]:
    mt = facade_v2(kind(o.name)) if f"Fachada realista v2 – {kind(o.name)}" not in M else M[f"Fachada realista v2 – {kind(o.name)}"]
    o["mat_realista"] = mt.name
    if bpy.context.scene.get("modo_maquete") == "realista": o.data.materials[0] = mt

# ---------------- horizonte: ortofoto espelhada + névoa por distância ----------------
OG = json.load(open(f"{TX}/orto2021_geral_2m.json"))
sk = bpy.data.objects.get("Horizonte (saia do relevo)")
if sk:
    m = M.get("Horizonte – ortofoto espelhada") or M.new("Horizonte – ortofoto espelhada"); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    for nd in [nd for nd in N if nd.type not in ("OUTPUT_MATERIAL", "BSDF_PRINCIPLED")]: N.remove(nd)
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    mx = N.new("ShaderNodeMapRange"); mx.clamp = False; mx.inputs["From Min"].default_value = OG["x0"]; mx.inputs["From Max"].default_value = OG["x1"]
    my = N.new("ShaderNodeMapRange"); my.clamp = False; my.inputs["From Min"].default_value = OG["y0"]; my.inputs["From Max"].default_value = OG["y1"]
    L.new(sp.outputs["X"], mx.inputs["Value"]); L.new(sp.outputs["Y"], my.inputs["Value"])
    c3 = N.new("ShaderNodeCombineXYZ"); L.new(mx.outputs["Result"], c3.inputs[0]); L.new(my.outputs["Result"], c3.inputs[1])
    ti = N.new("ShaderNodeTexImage"); ti.image = bpy.data.images.get("orto2021_geral_2m.jpg") or bpy.data.images.load(f"{TX}/orto2021_geral_2m.jpg")
    ti.extension = "MIRROR"; L.new(c3.outputs[0], ti.inputs["Vector"])
    cx = (OG["x0"] + OG["x1"]) / 2; cy = (OG["y0"] + OG["y1"]) / 2
    dx = math_(N, L, "SUBTRACT", sp.outputs["X"], cx); dy = math_(N, L, "SUBTRACT", sp.outputs["Y"], cy)
    d = math_(N, L, "SQRT", math_(N, L, "ADD", math_(N, L, "POWER", dx, 2.0), math_(N, L, "POWER", dy, 2.0)))
    f = N.new("ShaderNodeMapRange"); L.new(d, f.inputs["Value"]); f.inputs["From Min"].default_value = 9500; f.inputs["From Max"].default_value = 32000
    f.inputs["To Min"].default_value = 0.08; f.inputs["To Max"].default_value = 0.85; f.interpolation_type = "SMOOTHSTEP"
    haze = N.new("ShaderNodeRGB"); haze.outputs[0].default_value = hexc("#b4bec4")
    L.new(mix_rgb(N, L, f.outputs["Result"], ti.outputs["Color"], haze.outputs[0]), N["Principled BSDF"].inputs["Base Color"])
    N["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    sk.data.materials.clear(); sk.data.materials.append(m)
bpy.ops.wm.save_mainfile(); print("V2_OK")
