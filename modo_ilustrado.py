"""Modo 'ilustrado' (aquarela + nanquim) que alterna com o 'realista'. Uso: MODO = "ilustrado" ou "realista"; exec deste arquivo.
Prédios em tons pastel por escala, chão de papel sobre a ortofoto clareada, vias em branco-papel, árvores e lago em manchas,
contornos a nanquim desenhados no material (Bevel), sem Freestyle, que estoura a memória com a cena inteira."""
import bpy, json
MODO = globals().get("MODO", "ilustrado")
M = bpy.data.materials
cena = bpy.context.scene
camada = bpy.context.view_layer


def S(socks, name, typ=None):
    return [x for x in socks if x.name == name and (typ is None or x.type == typ)][0]


def hexc(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


def novo(name):
    m = M.get(name)
    if m:
        M.remove(m)
    m = M.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links


def fosco(N):
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 1.0
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.0
    return b


def aquarela(name, base, var=0.08, escurece_topo=0.0, tinta=False):
    m, N, L = novo(name)
    b = fosco(N)
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.035
    nz.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB")
    L.new(nz.outputs["Fac"], cr.inputs[0])
    c0 = hexc(base)
    cr.color_ramp.elements[0].color = [x * (1 - var) for x in c0[:3]] + [1]
    cr.color_ramp.elements[1].color = [min(1, x * (1 + var)) for x in c0[:3]] + [1]
    col = cr.outputs["Color"]
    if escurece_topo:
        geo = N.new("ShaderNodeNewGeometry")
        sn = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Normal"], sn.inputs[0])
        t = N.new("ShaderNodeMath"); t.operation = "GREATER_THAN"; t.inputs[1].default_value = 0.6
        L.new(sn.outputs["Z"], t.inputs[0])
        f = N.new("ShaderNodeMath"); f.operation = "MULTIPLY"; f.inputs[1].default_value = escurece_topo
        L.new(t.outputs[0], f.inputs[0])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
        L.new(f.outputs[0], S(mx.inputs, "Factor", "VALUE"))
        L.new(col, S(mx.inputs, "A", "RGBA"))
        S(mx.inputs, "B", "RGBA").default_value = hexc("#b9b2a4")
        col = S(mx.outputs, "Result", "RGBA")
    if tinta:
        col = com_tinta(N, L, col)
    L.new(col, b.inputs["Base Color"])
    m.diffuse_color = hexc(base)
    return m


def com_tinta(N, L, col, raio=0.9, ini=0.004, fim=0.03):
    """Linha de nanquim nas quinas: compara a normal 'chanfrada' (Bevel) com a normal real."""
    bv = N.new("ShaderNodeBevel"); bv.samples = 6; bv.inputs["Radius"].default_value = raio
    geo = N.new("ShaderNodeNewGeometry")
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L.new(bv.outputs["Normal"], dot.inputs[0]); L.new(geo.outputs["Normal"], dot.inputs[1])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L.new(dot.outputs["Value"], inv.inputs[1])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = ini; mr.inputs["From Max"].default_value = fim
    L.new(inv.outputs[0], mr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    L.new(mr.outputs["Result"], S(mx.inputs, "Factor", "VALUE")); L.new(col, S(mx.inputs, "A", "RGBA"))
    S(mx.inputs, "B", "RGBA").default_value = hexc("#3a2f26")
    return S(mx.outputs, "Result", "RGBA")


def guardar(o):
    if "mats_realista" not in o and getattr(o.data, "materials", None) is not None:
        o["mats_realista"] = json.dumps([m.name if m else "" for m in o.data.materials])


def restaurar(o):
    if "mats_realista" in o:
        for i, nm in enumerate(json.loads(o["mats_realista"])):
            if i < len(o.data.materials) and nm in M:
                o.data.materials[i] = M[nm]


def trocar(o, mats):
    guardar(o)
    for i, m in enumerate(mats):
        if i < len(o.data.materials):
            o.data.materials[i] = m


def sol():
    return next(o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN")


if MODO == "ilustrado":
    PAPEL = "#f1e9d8"
    TONS = {"Monumental": "#dfe3ea", "Residencial": "#d9e4cf", "Gregária": "#efd6c3", "Bucólica": "#cfe0d5", "Outros": "#e8e1d2"}
    mesc = {k: aquarela(f"Ilustrado – {k}", v, 0.06, 0.18, tinta=True) for k, v in TONS.items()}

    def kind(n):
        for k in TONS:
            if k.lower()[:5] in n.lower():
                return k
        return "Outros"

    # chão: ortofoto desbotada sobre papel, com grão
    mr, N, L = novo("Ilustrado – papel e ortofoto")
    b = fosco(N)
    og = N.new("ShaderNodeGroup"); og.node_tree = bpy.data.node_groups["Ortofoto 2021"]
    hsv = N.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 0.45
    L.new(og.outputs[0], hsv.inputs["Color"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; S(mx.inputs, "Factor", "VALUE").default_value = 0.58
    L.new(hsv.outputs[0], S(mx.inputs, "A", "RGBA")); S(mx.inputs, "B", "RGBA").default_value = hexc(PAPEL)
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.004; nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    gr = N.new("ShaderNodeMix"); gr.data_type = "RGBA"; gr.blend_type = "MULTIPLY"
    S(gr.inputs, "Factor", "VALUE").default_value = 0.12
    L.new(S(mx.outputs, "Result", "RGBA"), S(gr.inputs, "A", "RGBA")); L.new(nz.outputs["Color"], S(gr.inputs, "B", "RGBA"))
    L.new(S(gr.outputs, "Result", "RGBA"), b.inputs["Base Color"])
    mh = aquarela("Ilustrado – papel distante", PAPEL, 0.04)
    mv = aquarela("Ilustrado – via", "#fbf8f1", 0.01)
    ma = aquarela("Ilustrado – água", "#a9cbd5", 0.05)
    mcopa, N, L = novo("Ilustrado – copa")
    b = fosco(N)
    oi = N.new("ShaderNodeObjectInfo"); rp = N.new("ShaderNodeValToRGB")
    L.new(oi.outputs["Random"], rp.inputs[0])
    c = rp.color_ramp; c.interpolation = "CONSTANT"
    c.elements[0].color = hexc("#9dbb88"); c.elements[1].position = 0.35; c.elements[1].color = hexc("#b3cc98")
    for pos, cc in ((0.7, "#8fb07f"), (0.965, "#f0d77a"), (0.985, "#e4b3cf")):
        e = c.elements.new(pos); e.color = hexc(cc)
    L.new(rp.outputs["Color"], b.inputs["Base Color"])
    mtr = aquarela("Ilustrado – tronco", "#8a7663", 0.02)
    mconc = aquarela("Ilustrado – concreto Niemeyer", "#f7f3ea", 0.03, 0.0, tinta=True)
    MARCO = {"Concreto branco Niemeyer": mconc,
             "Concreto aparente": aquarela("Ilustrado – concreto aparente", "#e6dfd1", 0.04, 0.0, tinta=True),
             "Vidro escuro": aquarela("Ilustrado – vidro", "#a9bccb", 0.03, 0.0, tinta=True),
             "Vitral da Catedral": aquarela("Ilustrado – vitral", "#bcd8de", 0.03),
             "Aço": aquarela("Ilustrado – aço", "#8f9192", 0.02), "Aço da Torre": aquarela("Ilustrado – aço da torre", "#7c7f82", 0.02),
             "Bronze": aquarela("Ilustrado – bronze", "#8a7553", 0.02),
             "Água – Lago Paranoá": ma, "Espelho d'água": ma}

    for o in bpy.data.objects:
        if o.type not in ("MESH", "CURVE", "FONT"):
            continue
        n = o.name
        if n.startswith("Edificações"):
            trocar(o, [mesc[kind(n)]])
        elif n == "Relevo":
            trocar(o, [mr])
        elif n.startswith("Horizonte"):
            trocar(o, [mh])
        elif n in ("Vias locais", "Eixos e rodovias"):
            trocar(o, [mv])
            if "hide_render_realista" not in o:
                o["hide_render_realista"] = o.hide_render
            o.hide_render = False
        elif n in ("Lago Paranoá", "Córregos") or "espelho d'água" in n:
            trocar(o, [ma] * max(1, len(o.data.materials)))
        elif n == "Árvore (protótipo)":
            trocar(o, [mcopa, mtr])
        elif any(c.name == "Marcos de Niemeyer" for c in o.users_collection):
            guardar(o)
            orig = json.loads(o["mats_realista"])
            trocar(o, [MARCO.get(nm, mconc) for nm in orig])

    w = bpy.data.worlds.get("Papel") or bpy.data.worlds.new("Papel")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = hexc(PAPEL)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.15
    if "world_realista" not in cena:
        cena["world_realista"] = cena.world.name
    cena.world = w
    s = sol()
    if "sol_realista" not in s:
        s["sol_realista"] = s.data.energy
    s.data.energy = 2.2
    if "cor_realista" not in cena:
        cena["cor_realista"] = json.dumps([cena.view_settings.view_transform, cena.view_settings.look, cena.view_settings.exposure])
    cena.view_settings.view_transform = "Standard"
    cena.view_settings.look = "None"
    cena.view_settings.exposure = 0.0

    cena.render.use_freestyle = False
else:
    for o in bpy.data.objects:
        if o.type in ("MESH", "CURVE", "FONT"):
            restaurar(o)
            if "hide_render_realista" in o:
                o.hide_render = bool(o["hide_render_realista"])
    if "world_realista" in cena and cena["world_realista"] in bpy.data.worlds:
        cena.world = bpy.data.worlds[cena["world_realista"]]
    s = sol()
    if "sol_realista" in s:
        s.data.energy = s["sol_realista"]
    if "cor_realista" in cena:
        vt, lk, ex = json.loads(cena["cor_realista"])
        cena.view_settings.view_transform = vt
        try:
            cena.view_settings.look = lk
        except Exception:
            pass
        cena.view_settings.exposure = ex
    cena.render.use_freestyle = False
    tr = bpy.data.collections.get("Traço (nanquim)")
    if tr:
        for o in list(tr.objects):
            tr.objects.unlink(o)
cena["modo_visual"] = MODO
print("ILUSTRADO_OK", MODO, flush=True)
