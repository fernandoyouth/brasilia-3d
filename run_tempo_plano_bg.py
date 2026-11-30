import bpy, os, math
from mathutils import Vector
H = os.path.expanduser("~/Brasilia3D")
def run(path, **kw): g = {"__name__": "__x__"}; g.update(kw); exec(open(path).read(), g)
run(f"{H}/plano_blender.py")
TH = math.radians(-17.3); U = Vector((math.cos(TH), math.sin(TH), 0)); V = Vector((-math.sin(TH), math.cos(TH), 0)); CN = Vector((2571, -263, 0))
CC = bpy.data.collections["Câmeras e luz"]
def cam(nome, loc, alvo, lente):
    o = bpy.data.objects.get(nome)
    if o: bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new(nome); cd.lens = lente; cd.clip_end = 80000
    o = bpy.data.objects.new(nome, cd); CC.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
l = CN + U*(-3300) + V*(-1100); a = CN + U*(-700)
cam("Câmera – Esplanada (alto)", (l.x, l.y, 1820), (a.x, a.y, 1080), 35)
l2 = CN + U*(-1500) + V*(-9000); a2 = CN + U*(-3800) + V*(500)
cam("Câmera – Plano de Lúcio Costa (alto)", (l2.x, l2.y, 7200), (a2.x, a2.y, 1080), 30)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.texture_limit_render = "4096"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 720, 100
def render(cam_name, out):
    sc.camera = bpy.data.objects[cam_name]; sc.render.filepath = f"{H}/renders/{out}.png"
    bpy.ops.render.render(write_still=True); print("RENDER_OK", out, flush=True)
run(f"{H}/modo_1964.py", MODO="1964")
render("Câmera – Esplanada (alto)", "tempo_1964_esplanada")
render("Câmera – Vista aérea das asas", "tempo_1964_aerea")
run(f"{H}/modo_1964.py", MODO="realista")
bpy.data.collections["Plano de Lúcio Costa (1957)"].hide_render = False
ex = sc.view_settings.exposure; sc.view_settings.exposure = ex - 0.6
render("Câmera – Plano de Lúcio Costa (alto)", "plano_lucio_costa")
sc.view_settings.exposure = ex; bpy.data.collections["Plano de Lúcio Costa (1957)"].hide_render = True
sc.camera = bpy.data.objects["Câmera – Vista aérea das asas"]
bpy.ops.wm.save_mainfile(); print("FIM_OK", flush=True)
