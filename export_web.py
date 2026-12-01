"""Exporta um GLB leve para o mapa 3D navegável na web (three.js).
Base: Brasilia_PlanoPiloto_3D_imoveis_funcionais.blend. Não salva o .blend."""
import bpy, os, json
H = os.path.expanduser("~/Brasilia3D")
OUT = f"{H}/renders/pagina/web/brasilia.glb"
os.makedirs(os.path.dirname(OUT), exist_ok=True)


def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


def simples(nome, cor, rough=0.85, metal=0.0, alpha=1.0):
    m = bpy.data.materials.get("WEB " + nome) or bpy.data.materials.new("WEB " + nome)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(b.outputs[0], o.inputs[0])
    b.inputs["Base Color"].default_value = cor if isinstance(cor, (list, tuple)) and len(cor) == 4 else hexc(cor)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    return m


ESC = {"Monumental": "#e3c27a", "Residencial": "#a7c99a", "Gregária": "#e59b7d", "Bucólica": "#9fc3d9", "Outros setores": "#d3ccbe"}
FIXO = {"Concreto branco Niemeyer": ("#f7f5ef", 0.6), "Vidro escuro": ("#34414c", 0.2), "Bronze": ("#8a6a3a", 0.5),
        "Vitral da Catedral": ("#4f7fb3", 0.3), "Água – Lago Paranoá": ("#78aac0", 0.25), "Maquete – vias": ("#f4efe3", 0.9),
        "Relevo – cobertura": ("#e4dccb", 0.95)}

# 1) limpa o que não vai para a web
keep_cols = {"Marcos de Niemeyer", "Água", "Vias", "Relevo", "Escala Bucólica", "Escala Gregária", "Escala Monumental",
             "Escala Residencial", "Outros setores"}
fun_cols = set()
for o in list(bpy.data.objects):
    cols = {c.name for c in o.users_collection}
    is_fun = o.type == "MESH" and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith("Funcional")
    if is_fun:
        fun_cols |= cols
        continue
    if not (cols & keep_cols) or o.type not in ("MESH", "CURVE"):
        bpy.data.objects.remove(o, do_unlink=True)
print("FUN_COLS", fun_cols, flush=True)

# 2) curvas viram malha
bpy.ops.object.select_all(action="DESELECT")
for o in [o for o in bpy.data.objects if o.type == "CURVE"]:
    o.select_set(True); bpy.context.view_layer.objects.active = o
if bpy.context.selected_objects:
    bpy.ops.object.convert(target="MESH")

# 3) materiais simples
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    if o.name.startswith("Edificações – "):
        esc = o.name.split("Edificações – ")[1].replace("Escala ", "")
        o.data.materials.clear(); o.data.materials.append(simples("Escala " + esc, ESC.get(esc, "#d3ccbe")))
        continue
    for i, m in enumerate(o.data.materials):
        if not m:
            continue
        if m.name in FIXO:
            c, r = FIXO[m.name]; o.data.materials[i] = simples(m.name, c, r)
        elif m.name.startswith("Funcional"):
            o.data.materials[i] = simples(m.name, list(m.diffuse_color), 0.5)
        else:
            o.data.materials[i] = simples(m.name, list(m.diffuse_color))

# 4) imóveis funcionais: uma malha por órgão
grupos = {}
for o in bpy.data.objects:
    if o.type == "MESH" and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith("WEB Funcional"):
        grupos.setdefault(o.data.materials[0].name.replace("WEB Funcional – ", ""), []).append(o)
for org, objs in grupos.items():
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = f"Funcionais – {org}"
print("FUNCIONAIS", {k: len(v) for k, v in grupos.items()}, flush=True)

# 5) relevo mais leve
rel = bpy.data.objects["Relevo"]
dm = rel.modifiers.new("web", "DECIMATE"); dm.ratio = 0.09
cor = bpy.data.objects.get("Córregos")
if cor:
    d2 = cor.modifiers.new("web", "DECIMATE"); d2.ratio = 0.3

# 5b) centro e altura de cada edif_id (para casar com a tabela de prédios pela posição)
cent = {}
for o in bpy.data.objects:
    if o.type != "MESH" or not o.name.startswith("Edificações – ") or "edif_id" not in o.data.attributes: continue
    me = o.data; fa = [0] * len(me.polygons); me.attributes["edif_id"].data.foreach_get("value", fa)
    for poly, i in zip(me.polygons, fa):
        c = poly.center
        a = cent.setdefault(i, [0.0, 0.0, 0, -1e9, 1e9])
        a[0] += c.x; a[1] += c.y; a[2] += 1; a[3] = max(a[3], max(me.vertices[v].co.z for v in poly.vertices)); a[4] = min(a[4], min(me.vertices[v].co.z for v in poly.vertices))
json.dump({str(i): [round(a[0] / a[2], 1), round(a[1] / a[2], 1), round(a[3] - a[4], 1)] for i, a in cent.items()},
          open(os.path.join(os.path.dirname(OUT), "ids_blender.json"), "w"))
print("IDS", len(cent), flush=True)

# 6) base de cada prédio (cota do chão da ilha de faces) num atributo "_base", e altura em "_alt",
#    para a página desenhar andares, janelas e pilotis no shader
import bmesh
for o in bpy.data.objects:
    if o.type != "MESH" or not (o.name.startswith("Edificações – ") or o.name.startswith("Funcionais – ")):
        continue
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    base = [0.0] * len(bm.verts); alt = [0.0] * len(bm.verts)
    visto = set()
    for v0 in bm.verts:
        if v0.index in visto:
            continue
        pilha, ilha = [v0], []
        visto.add(v0.index)
        while pilha:
            v = pilha.pop(); ilha.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in visto:
                    visto.add(w.index); pilha.append(w)
        zs = [v.co.z for v in ilha]; zb, zt = min(zs), max(zs)
        for v in ilha:
            base[v.index] = zb; alt[v.index] = zt - zb
    bm.free()
    # id do prédio (índice em meta.json / predios.json) por vértice, a partir do atributo de face edif_id
    ids = [-1.0] * len(me.vertices)
    if "edif_id" in me.attributes:
        fa = [0] * len(me.polygons); me.attributes["edif_id"].data.foreach_get("value", fa)
        for poly, i in zip(me.polygons, fa):
            for vi in poly.vertices:
                ids[vi] = float(i)
    for nome, vals in (("_base", base), ("_alt", alt), ("_id", ids)):
        if nome in me.attributes:
            me.attributes.remove(me.attributes[nome])
        a = me.attributes.new(nome, "FLOAT", "POINT")
        a.data.foreach_set("value", vals)
    print("BASE", o.name, len(me.vertices), flush=True)

bpy.ops.object.select_all(action="DESELECT")
n = 0
for o in bpy.data.objects:
    if o.type == "MESH":
        o.hide_set(False); o.hide_render = False
        o.select_set(True); n += 1
print("EXPORTANDO", n, "objetos", flush=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_apply=True,
                          export_yup=True, export_draco_mesh_compression_enable=True,
                          export_draco_mesh_compression_level=7, export_draco_position_quantization=16,
                          export_draco_normal_quantization=8, export_draco_generic_quantization=16, export_normals=True, export_texcoords=False,
                          export_cameras=False, export_attributes=True, export_lights=False, export_extras=False, export_animations=False)
print("GLB_OK", os.path.getsize(OUT) / 1e6, "MB", flush=True)
