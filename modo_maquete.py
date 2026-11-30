"""Alterna a cena entre 'escalas' (cores de Lúcio Costa) e 'branca' (maquete de concreto claro).
Uso no Blender:  MODO = "branca"  (ou "escalas"), depois exec deste arquivo."""
import bpy
MODO = globals().get("MODO", "branca")

def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c] + [1]

def mat_branco():
    m = bpy.data.materials.get("Maquete – concreto claro")
    if m: return m
    m = bpy.data.materials.new("Maquete – concreto claro"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.6
    # leve variação por prédio (edif_id) para os volumes não se fundirem
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "edif_id"; at.attribute_type = "GEOMETRY"
    wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "1D"
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.0; mr.inputs["To Max"].default_value = 1.0
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = hexc("#e9e5dc"); cr.color_ramp.elements[1].color = hexc("#f7f5f0")
    nt.links.new(at.outputs["Fac"], wn.inputs["W"]); nt.links.new(wn.outputs["Value"], cr.inputs[0])
    nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    m.diffuse_color = hexc("#efece5"); return m

def mat_vias():
    m = bpy.data.materials.get("Maquete – vias")
    if m: return m
    m = bpy.data.materials.new("Maquete – vias"); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = hexc("#cdc8bd")
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    m.diffuse_color = hexc("#cdc8bd"); return m

alvos = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith("Edificações") or o.name in ("Vias locais", "Eixos e rodovias"))]
for o in alvos:
    me = o.data
    if "mat_original" not in o:                       # guarda o material das escalas uma única vez
        o["mat_original"] = me.materials[0].name if me.materials else ""
    if MODO == "branca":
        novo = mat_vias() if o.name in ("Vias locais", "Eixos e rodovias") else mat_branco()
    else:
        novo = bpy.data.materials.get(o["mat_original"])
    if novo:
        if me.materials: me.materials[0] = novo
        else: me.materials.append(novo)

# relevo: na maquete branca a área urbana fica em tom de papel, mantendo lago, parques e mata
rel = bpy.data.materials.get("Relevo – cobertura")
if rel:
    cr = next(n for n in rel.node_tree.nodes if n.type == "VALTORGB")
    e = cr.color_ramp.elements
    if MODO == "branca":
        e[0].color = hexc("#cfc8b0"); e[1].color = hexc("#e4dfd2")
    else:
        e[0].color = hexc("#a9a47c"); e[1].color = hexc("#d6d0bf")
bpy.context.scene["modo_maquete"] = MODO
result = {"modo": MODO, "objetos": len(alvos)}
