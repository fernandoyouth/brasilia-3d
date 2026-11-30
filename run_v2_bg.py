import bpy, os, json
from mathutils import Vector
H = os.path.expanduser("~/Brasilia3D")
exec(open(f"{H}/realismo_v2.py").read(), {"__name__": "__v2__"})
d = next(x for x in json.load(open(f"{H}/scene/congresso.json")) if x["endereco"] == "SQS 309 BL C")
ax, ay, az = d["c"][0], d["c"][1], d["z"]
CC = bpy.data.collections["Câmeras e luz"]; nome = "Câmera – Superquadra 309 Sul (perto)"
o = bpy.data.objects.get(nome)
if o: bpy.data.objects.remove(o, do_unlink=True)
cd = bpy.data.cameras.new(nome); cd.lens = 28; cd.clip_end = 80000
o = bpy.data.objects.new(nome, cd); CC.objects.link(o); o.location = (ax + 170, ay - 140, az + 38)
o.rotation_euler = (Vector((ax - 40, ay + 60, az + 12)) - o.location).to_track_quat("-Z", "Y").to_euler()
sc = bpy.context.scene; sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for dv in prefs.devices: dv.use = True
    sc.cycles.device = "GPU"
except Exception as e: print("GPU fallback", e)
sc.cycles.samples = 40; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 900, 75
for i, nm in enumerate([nome, "Câmera – Praça dos Três Poderes", "Câmera – Vista aérea das asas"], 1):
    sc.camera = bpy.data.objects[nm]; sc.render.filepath = f"{H}/renders/v2_{i}.png"
    bpy.ops.render.render(write_still=True); print("RENDER_OK", nm, flush=True)
sc.render.resolution_percentage = 100; sc.camera = bpy.data.objects["Câmera – Vista aérea das asas"]
bpy.ops.wm.save_mainfile(); print("FIM_OK")
