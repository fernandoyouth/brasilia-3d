import bpy, os, json, sys
from mathutils import Vector
H = os.path.expanduser("~/Brasilia3D")
if not any(m.name.startswith("Fachada realista v2") for m in bpy.data.materials):
    exec(open(f"{H}/realismo_v2.py").read(), {"__name__": "__v2__"})
print("V2_PRESENTE", any(m.name.startswith("Fachada realista v2") for m in bpy.data.materials), flush=True)
nome = "Câmera – Superquadra 309 Sul (perto)"
if not bpy.data.objects.get(nome):
    d = next(x for x in json.load(open(f"{H}/scene/congresso.json")) if x["endereco"] == "SQS 309 BL C")
    ax, ay, az = d["c"][0], d["c"][1], d["z"]
    cd = bpy.data.cameras.new(nome); cd.lens = 28; cd.clip_end = 80000
    o = bpy.data.objects.new(nome, cd); bpy.data.collections["Câmeras e luz"].objects.link(o); o.location = (ax + 170, ay - 140, az + 38)
    o.rotation_euler = (Vector((ax - 40, ay + 60, az + 12)) - o.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.wm.save_mainfile(); print("SALVO", flush=True)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.cycles.texture_limit_render = "2048"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, 100
for i, nm in enumerate([nome, "Câmera – Vista aérea das asas"], 1):
    sc.camera = bpy.data.objects[nm]; sc.render.filepath = f"{H}/renders/v2_{i}.png"
    bpy.ops.render.render(write_still=True); print("RENDER_OK", nm, flush=True)
print("FIM_OK", flush=True)
