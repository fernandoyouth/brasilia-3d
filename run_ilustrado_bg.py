import bpy, os
H = os.path.expanduser("~/Brasilia3D")


def run(path, **kw):
    g = {"__name__": "__x__"}
    g.update(kw)
    exec(open(path).read(), g)


cena = bpy.context.scene
cena.render.engine = "CYCLES"
cena.cycles.device = "CPU"
cena.cycles.samples = 20
cena.cycles.use_denoising = True
cena.cycles.texture_limit_render = "4096"
cena.render.resolution_x, cena.render.resolution_y, cena.render.resolution_percentage = 1280, 720, 100
run(f"{H}/modo_ilustrado.py", MODO="ilustrado")
for nm, out in (("Câmera – Esplanada (alto)", "ilustrado_esplanada"),
                ("Câmera – Superquadra 309 Sul (perto)", "ilustrado_superquadra"),
                ("Câmera – Praça dos Três Poderes", "ilustrado_praca")):
    cena.camera = bpy.data.objects[nm]
    cena.render.filepath = f"{H}/renders/{out}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDER_OK", out, flush=True)
run(f"{H}/modo_ilustrado.py", MODO="realista")
cena.camera = bpy.data.objects["Câmera – Vista aérea das asas"]
bpy.ops.wm.save_mainfile()
print("FIM_OK", flush=True)
