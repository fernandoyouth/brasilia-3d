import bpy, os, sys
H = os.path.expanduser("~/Brasilia3D")
g = {"__name__": "__re__"}; exec(open(f"{H}/realismo_blender.py").read(), g)
sc = bpy.context.scene
bpy.ops.wm.save_as_mainfile(filepath=f"{H}/Brasilia_PlanoPiloto_3D_realista.blend")
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for d in prefs.devices: d.use = True
    sc.cycles.device = "GPU"
except Exception as e: print("GPU fallback", e)
sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.cycles.use_adaptive_sampling = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 900, 100
CAMS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for i, nm in enumerate(CAMS, 1):
    sc.camera = bpy.data.objects[nm]; sc.render.filepath = f"{H}/renders/realista_{i}.png"
    bpy.ops.render.render(write_still=True); print("RENDER_OK", nm, flush=True)
bpy.ops.wm.save_mainfile(); print("FIM_OK")
