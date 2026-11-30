import bpy, os, sys
H = os.path.expanduser("~/Brasilia3D")
exec(open(f"{H}/realismo_ajustes.py").read(), {"__name__": "__aj__"})
sc = bpy.context.scene; sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for d in prefs.devices: d.use = True
    sc.cycles.device = "GPU"
except Exception as e: print("GPU fallback", e)
sc.cycles.samples = 40; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 900, 75
for i, nm in enumerate(["Câmera – Praça dos Três Poderes", "Câmera – Vista aérea das asas"], 1):
    sc.camera = bpy.data.objects[nm]; sc.render.filepath = f"{H}/renders/ajuste_{i}.png"
    bpy.ops.render.render(write_still=True); print("RENDER_OK", nm, flush=True)
sc.render.resolution_percentage = 100; sc.camera = bpy.data.objects["Câmera – Vista aérea das asas"]
bpy.ops.wm.save_mainfile(); print("FIM_OK")
