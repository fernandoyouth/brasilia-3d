import bpy, os, json
from mathutils import Vector
H = os.path.expanduser("~/Brasilia3D")
g = {"__name__": "__cg__"}; exec(open(f"{H}/congresso_blender.py").read(), g); print("RESULT", g["result"])
data = json.load(open(f"{H}/scene/congresso.json"))
alvo = next(d for d in data if d["endereco"] == "SQS 309 BL C")
ax, ay, az = alvo["c"][0], alvo["c"][1], alvo["z"]
CC = bpy.data.collections["Câmeras e luz"]
nome = "Câmera – Imóveis do Congresso (SQS 309/311)"
o = bpy.data.objects.get(nome)
if o: bpy.data.objects.remove(o, do_unlink=True)
cd = bpy.data.cameras.new(nome); cd.lens = 35; cd.clip_end = 60000
o = bpy.data.objects.new(nome, cd); CC.objects.link(o); o.location = (ax + 650, ay - 700, az + 520)
o.rotation_euler = (Vector((ax - 150, ay + 80, az)) - o.location).to_track_quat("-Z", "Y").to_euler()
sc = bpy.context.scene; sc.render.resolution_percentage = 45
for i, c in enumerate((o, bpy.data.objects["Câmera – Imóveis funcionais (Asa Norte)"]), 1):
    sc.camera = c; sc.render.filepath = f"{H}/renders/congresso_{i}.png"; bpy.ops.render.render(write_still=True)
sc.render.resolution_percentage = 100
bpy.ops.wm.save_mainfile(); print("FIM_OK")
