"""Coleção 'Plano de Lúcio Costa (1957)': cruz dos eixos, triângulo dos Três Poderes e contornos das quatro escalas como linhas de luz, com rótulos."""
import bpy, json, os, math
H = os.path.expanduser("~/Brasilia3D"); P = json.load(open(f"{H}/scene/plano.json"))
def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c] + [1]
def luz(name, col, forca):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in [n for n in nt.nodes if n.type != "OUTPUT_MATERIAL"]: nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")  # luz; em.inputs["Color"].default_value = hexc(col); em.inputs["Strength"].default_value = forca
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"]); m.diffuse_color = hexc(col); return m
C = bpy.data.collections.get("Plano de Lúcio Costa (1957)")
if C:
    for o in list(C.objects): bpy.data.objects.remove(o, do_unlink=True)
else:
    C = bpy.data.collections.new("Plano de Lúcio Costa (1957)"); bpy.context.scene.collection.children.link(C)
def linha(nome, paths, raio, mat, cyclic=False):
    cu = bpy.data.curves.new(nome, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = raio; cu.bevel_resolution = 2
    for pts in paths:
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1); sp.use_cyclic_u = cyclic
        for k, p in enumerate(pts): sp.points[k].co = (p[0], p[1], p[2], 1)
    cu.materials.append(mat); o = bpy.data.objects.new(nome, cu); C.objects.link(o); return o
def rotulo(nome, texto, pos, tam, mat, rot=0.0):
    cu = bpy.data.curves.new(nome, "FONT"); cu.body = texto; cu.size = tam; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.extrude = tam * 0.02; cu.materials.append(mat)
    o = bpy.data.objects.new(nome, cu); o.location = pos; o.rotation_euler = (0, 0, rot); C.objects.link(o); return o
TH = math.radians(-17.3)
eixo = luz("Plano – eixos", "#fff4d6", 14.0)
linha("Eixo Monumental", [P["eixo_monumental"]], 7.0, eixo)
linha("Eixo Rodoviário-Residencial", [P["eixo_rodoviario"]], 7.0, eixo)
linha("Triângulo dos Três Poderes", [P["triangulo"]], 3.5, luz("Plano – triângulo", "#ffd36b", 18.0))
CORES = {"Monumental": "#e9f1ff", "Residencial": "#6fe08a", "Gregária": "#ff9b4a", "Bucólica": "#2fd1a0"}
for nome, d in P["escalas"].items():
    m = luz(f"Plano – escala {nome}", CORES[nome], 9.0)
    linha(f"Escala {nome} (contorno)", d["aneis"], 3.2, m, cyclic=True)
    rotulo(f"Rótulo – Escala {nome}", f"Escala {nome.lower()}", (d["rotulo"][0], d["rotulo"][1], d["rotulo"][2] + 160), 330, m, TH)
lb = luz("Plano – rótulos", "#ffffff", 6.0)
rotulo("Rótulo – Eixo Monumental", "Eixo Monumental", (P["rotulo_monumental_eixo"][0], P["rotulo_monumental_eixo"][1] + 650, P["rotulo_monumental_eixo"][2] + 120), 260, lb, TH)
rotulo("Rótulo – Eixo Rodoviário", "Eixo Rodoviário", (P["rotulo_rodoviario"][0] - 500, P["rotulo_rodoviario"][1], P["rotulo_rodoviario"][2] + 120), 260, lb, TH + math.radians(70))
print("PLANO_OK", len(C.objects), flush=True)
