"""Alterna o modelo para 'Brasília em 1964' (foto aérea 1964 da IDE-DF + edificações estimadas como existentes) ou de volta ao 'realista'.
Uso: MODO = "1964" ou "realista"; exec deste arquivo."""
import bpy, os, json
import numpy as np
MODO = globals().get("MODO", "1964")
H = os.path.expanduser("~/Brasilia3D"); TX = f"{H}/textures"; M = bpy.data.materials
def S(socks, name, typ=None): return [x for x in socks if x.name == name and (typ is None or x.type == typ)][0]
def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c] + [1]
J = json.load(open(f"{TX}/foto1964_geral_2m.json"))
ids = set(json.load(open(f"{H}/scene/existia_1964.json"))["edif_ids"])
edifs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Edificações")]

# atributo por face + filtro (Geometry Nodes) que esconde o que não existia
gn = bpy.data.node_groups.get("Filtro 1964")
if not gn:
    gn = bpy.data.node_groups.new("Filtro 1964", "GeometryNodeTree")
    gn.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    gn.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = gn.nodes, gn.links; gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"; na.inputs["Name"].default_value = "existia_1964"
    cmp = N.new("FunctionNodeCompare"); cmp.data_type = "FLOAT"; cmp.operation = "LESS_THAN"; cmp.inputs[1].default_value = 0.5
    L.new(na.outputs["Attribute"], cmp.inputs[0])
    dg = N.new("GeometryNodeDeleteGeometry"); dg.domain = "FACE"
    L.new(gi.outputs[0], dg.inputs["Geometry"]); L.new(cmp.outputs["Result"], dg.inputs["Selection"]); L.new(dg.outputs[0], go.inputs[0])
for o in edifs:
    me = o.data; n = len(me.polygons)
    if "edif_id" not in me.attributes: continue
    if "existia_1964" not in me.attributes:
        e = np.zeros(n, np.int32); me.attributes["edif_id"].data.foreach_get("value", e)
        a = me.attributes.new("existia_1964", "FLOAT", "FACE"); a.data.foreach_set("value", np.isin(e, list(ids)).astype(np.float32))
    md = o.modifiers.get("Filtro 1964") or o.modifiers.new("Filtro 1964", "NODES"); md.node_group = gn
    md.show_viewport = md.show_render = (MODO == "1964")

# materiais 1964: foto em sépia no relevo e no horizonte
def foto64(name, mirror=False, haze=False):
    m = M.get(name) or M.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    for nd in [nd for nd in N if nd.type not in ("OUTPUT_MATERIAL", "BSDF_PRINCIPLED")]: N.remove(nd)
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    mx = N.new("ShaderNodeMapRange"); mx.clamp = False; mx.inputs["From Min"].default_value = J["x0"]; mx.inputs["From Max"].default_value = J["x1"]
    my = N.new("ShaderNodeMapRange"); my.clamp = False; my.inputs["From Min"].default_value = J["y0"]; my.inputs["From Max"].default_value = J["y1"]
    L.new(sp.outputs["X"], mx.inputs["Value"]); L.new(sp.outputs["Y"], my.inputs["Value"])
    cb = N.new("ShaderNodeCombineXYZ"); L.new(mx.outputs["Result"], cb.inputs[0]); L.new(my.outputs["Result"], cb.inputs[1])
    ti = N.new("ShaderNodeTexImage"); ti.image = bpy.data.images.get("foto1964_geral_2m.jpg") or bpy.data.images.load(f"{TX}/foto1964_geral_2m.jpg")
    ti.extension = "MIRROR" if mirror else "EXTEND"; ti.interpolation = "Cubic"; L.new(cb.outputs[0], ti.inputs["Vector"])
    bw = N.new("ShaderNodeRGBToBW"); L.new(ti.outputs["Color"], bw.inputs[0])
    st = N.new("ShaderNodeMapRange"); st.inputs["From Min"].default_value = 0.42; st.inputs["From Max"].default_value = 0.97
    L.new(bw.outputs[0], st.inputs["Value"])
    cr = N.new("ShaderNodeValToRGB"); L.new(st.outputs["Result"], cr.inputs[0])
    cr.color_ramp.elements[0].color = hexc("#1e1912"); cr.color_ramp.elements[1].color = hexc("#f4e9d2")
    e = cr.color_ramp.elements.new(0.5); e.color = hexc("#8f7c5e")
    col = cr.outputs["Color"]
    if haze:
        cx, cy = (J["x0"] + J["x1"]) / 2, (J["y0"] + J["y1"]) / 2
        def mth(op, a, b):
            n = N.new("ShaderNodeMath"); n.operation = op
            for i, x in enumerate((a, b)):
                if x is None: continue
                if isinstance(x, (int, float)): n.inputs[i].default_value = x
                else: L.new(x, n.inputs[i])
            return n.outputs[0]
        d = mth("SQRT", mth("ADD", mth("POWER", mth("SUBTRACT", sp.outputs["X"], cx), 2.0), mth("POWER", mth("SUBTRACT", sp.outputs["Y"], cy), 2.0)), None)
        f = N.new("ShaderNodeMapRange"); L.new(d, f.inputs["Value"]); f.inputs["From Min"].default_value = 9500; f.inputs["From Max"].default_value = 32000
        f.inputs["To Min"].default_value = 0.05; f.inputs["To Max"].default_value = 0.85
        hz = N.new("ShaderNodeRGB"); hz.outputs[0].default_value = hexc("#d9ccb4")
        mx2 = N.new("ShaderNodeMix"); mx2.data_type = "RGBA"; L.new(f.outputs["Result"], S(mx2.inputs, "Factor", "VALUE"))
        L.new(col, S(mx2.inputs, "A", "RGBA")); L.new(hz.outputs[0], S(mx2.inputs, "B", "RGBA")); col = S(mx2.outputs, "Result", "RGBA")
    L.new(col, N["Principled BSDF"].inputs["Base Color"]); N["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    return m
m_rel64 = foto64("Relevo – foto 1964"); m_hor64 = foto64("Horizonte – foto 1964", mirror=True, haze=True)
rel = bpy.data.objects["Relevo"]; sk = bpy.data.objects.get("Horizonte (saia do relevo)")
if "mat_realista" not in rel: rel["mat_realista"] = rel.data.materials[0].name
if sk and "mat_realista" not in sk: sk["mat_realista"] = sk.data.materials[0].name
rel.data.materials[0] = m_rel64 if MODO == "1964" else M[rel["mat_realista"]]
if sk: sk.data.materials[0] = m_hor64 if MODO == "1964" else M[sk["mat_realista"]]

# prédios: concreto novo e claro em 1964
mb = M.get("Maquete – concreto claro") or M.new("Maquete – concreto claro")
if not mb.use_nodes:
    mb.use_nodes = True; mb.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = hexc("#efece5")
for o in edifs:
    if MODO == "1964": o.data.materials[0] = mb
    elif o.get("mat_realista") and o["mat_realista"] in M: o.data.materials[0] = M[o["mat_realista"]]

# o que não existia em 1964
DEPOIS = ("Teatro Nacional", "Torre de TV", "Museu Nacional", "Ponte JK", "Memorial JK", "Palácio Itamaraty",
          "Catedral – vitral", "Catedral – espelho", "Catedral – campanário", "Catedral – evangelista", "Árvores")
for o in bpy.data.objects:
    if any(o.name.startswith(p) for p in DEPOIS): o.hide_render = (MODO == "1964")
for cn in ("Imóveis funcionais", "Imóveis do Congresso (dados publicados)", "Espaços culturais", "Plano de Lúcio Costa (1957)"):
    c = bpy.data.collections.get(cn)
    if c: c.hide_render = True
bpy.context.scene["modo_maquete"] = MODO
print("MODO_OK", MODO, flush=True)
