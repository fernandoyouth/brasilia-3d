import bpy, os, math
from mathutils import Vector
H = os.path.expanduser("~/Brasilia3D")
g = {"__name__": "__fx__"}; exec(open(f"{H}/funcionais_blender.py").read(), g); print("RESULT", g["result"])
CC = bpy.data.collections["Câmeras e luz"]
def cam(nome, loc, alvo, lente):
    o = bpy.data.objects.get(nome)
    if o: bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new(nome); cd.lens = lente; cd.clip_end = 60000
    o = bpy.data.objects.new(nome, cd); CC.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
c1 = cam("Câmera – Imóveis funcionais (Asa Sul)", (1200, -4600, 2300), (-1700, -1700, 1100), 32)
c2 = cam("Câmera – Imóveis funcionais (Asa Norte)", (2600, 1500, 2100), (-200, 3600, 1080), 32)
sc = bpy.context.scene; sc.render.resolution_percentage = 45
for i, c in enumerate((c1, c2), 1):
    sc.camera = c; sc.render.filepath = f"{H}/renders/funcionais_{i}.png"; bpy.ops.render.render(write_still=True)
sc.render.resolution_percentage = 100; sc.camera = c1
bpy.ops.wm.save_as_mainfile(filepath=f"{H}/Brasilia_PlanoPiloto_3D_imoveis_funcionais.blend")
print("FIM_OK")
