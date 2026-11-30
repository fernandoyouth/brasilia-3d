import bpy, os, sys
H = os.path.expanduser("~/Brasilia3D")
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def run(path, **kw):
    g = {"__name__": "__x__"}
    g.update(kw)
    exec(open(path).read(), g)


cena = bpy.context.scene
cena.render.engine = "CYCLES"
cena.cycles.device = "CPU"
cena.cycles.samples = 12
cena.cycles.use_denoising = True
cena.cycles.texture_limit_render = "2048"
cena.cycles.tile_size = 256
cena.render.threads_mode = "FIXED"
cena.render.threads = 4
cena.render.resolution_x, cena.render.resolution_y, cena.render.resolution_percentage = 960, 540, 100
if "realista" not in args: run(f"{H}/modo_ilustrado.py", MODO="ilustrado")
if "sem_vias" in args:
    for nm in ("Vias locais", "Eixos e rodovias"):
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
if "sem_arvores" in args:
    o = bpy.data.objects.get("Árvores")
    if o:
        o.hide_render = True
cena.camera = bpy.data.objects["Câmera – Esplanada (alto)"]
cena.render.filepath = f"{H}/renders/ilustrado_teste.png"
bpy.ops.render.render(write_still=True)
print("RENDER_OK teste", args, flush=True)
