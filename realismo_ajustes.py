"""Ajustes do modo realista: copas suaves, vidro reflexivo, chão até o horizonte e névoa de distância."""
import bpy, bmesh, math, random, os
import numpy as np
from mathutils import Matrix, Vector, noise
H = os.path.expanduser("~/Brasilia3D"); M = bpy.data.materials
def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c] + [1]

# 1) copas: mais lóbulos, icosfera subdiv 3, sombreamento suave
proto = bpy.data.objects["Árvore (protótipo)"]; me = proto.data; mats = list(me.materials)
bm = bmesh.new(); rnd = random.Random(11)
for k in range(7):
    r = rnd.uniform(1.3, 2.2); c = Vector((rnd.uniform(-1.7, 1.7), rnd.uniform(-1.7, 1.7), rnd.uniform(5.0, 7.4)))
    res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r, matrix=Matrix.Translation(c))
    for v in res["verts"]:
        d = (v.co - c).normalized(); v.co += d * (noise.noise(v.co * 0.8) * 0.5 + noise.noise(v.co * 2.3) * 0.15)
        v.co.z = c.z + (v.co.z - c.z) * 0.8
    for f in {f for v in res["verts"] for f in v.link_faces}: f.material_index = 0; f.smooth = True
tr = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.3, radius2=0.18, depth=5.4, matrix=Matrix.Translation((0, 0, 2.7)))
for f in {f for v in tr["verts"] for f in v.link_faces}: f.material_index = 1; f.smooth = True
bm.to_mesh(me); bm.free()
me.materials.clear()
for m in mats: me.materials.append(m)

# 2) vidro das fachadas: azulado, mais claro, reflexivo; janelas um pouco menores
GL = {"Monumental": "#3e5566", "Residencial": "#46525a", "Gregária": "#4d6c82", "Bucólica": "#4a545a", "Outros": "#4a545a"}
for m in M:
    if not m.name.startswith("Fachada realista – "): continue
    k = m.name.split("– ")[1]; nt = m.node_tree
    for b in [n for n in nt.nodes if n.type == "TEX_BRICK"]:
        if b.inputs["Brick Width"].default_value > 5: continue       # pilotis
        b.inputs["Color1"].default_value = hexc(GL.get(k, "#4a545a"))
        c2 = hexc(GL.get(k, "#4a545a")); b.inputs["Color2"].default_value = [min(1, x * 1.45) for x in c2[:3]] + [1]
        b.inputs["Mortar Size"].default_value = {"Monumental": 0.46, "Residencial": 0.64, "Gregária": 0.24, "Bucólica": 0.72, "Outros": 0.67}.get(k, 0.6)
    rr = next((n for n in nt.nodes if n.type == "MAP_RANGE"), None)
    if rr: rr.inputs["To Min"].default_value = 0.06
    bs = nt.nodes["Principled BSDF"]
    if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.6
for nm, col in (("Vidro escuro", "#3a5262"),):
    m = M.get(nm)
    if m: m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = hexc(col); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.04

# 3) chão até o horizonte: "saia" que continua a borda do relevo para fora, sem degrau
t = np.load(f"{H}/scene/terrain.npz"); Z = t["Z"]; x0, y0, res = float(t["x0"]), float(t["y0"]), float(t["res"])
ny, nx = Z.shape; xs = x0 + np.arange(nx)*res; ys = y0 + np.arange(ny)*res
ring = [(xs[j], ys[0], Z[0, j]) for j in range(0, nx, 4)] + [(xs[-1], ys[i], Z[i, -1]) for i in range(0, ny, 4)] + \
       [(xs[j], ys[-1], Z[-1, j]) for j in range(nx-1, -1, -4)] + [(xs[0], ys[i], Z[i, 0]) for i in range(ny-1, -1, -4)]
cx, cy = (xs[0]+xs[-1])/2, (ys[0]+ys[-1])/2; zmed = float(np.median([r[2] for r in ring]))
for nm in ("Horizonte (chão distante)", "Horizonte (saia do relevo)"):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o, do_unlink=True)
bm = bmesh.new(); rings = []
for dist, mode in ((0, "z"), (1500, "z"), (6000, "mix"), (40000, "med")):
    rr = []
    for (x, y, z) in ring:
        dx, dy = x - cx, y - cy; L = (dx*dx + dy*dy) ** 0.5
        zz = z if mode == "z" else (0.5*z + 0.5*zmed if mode == "mix" else zmed)
        rr.append(bm.verts.new((x + dx/L*dist, y + dy/L*dist, zz - (0.3 if dist == 0 else 0))))
    rings.append(rr)
n = len(ring)
for a, b in zip(rings[:-1], rings[1:]):
    for k in range(n):
        f = bm.faces.new((a[k], a[(k+1) % n], b[(k+1) % n], b[k])); f.smooth = True
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    if f.normal.z < 0: f.normal_flip()
hm = bpy.data.meshes.new("Horizonte (saia do relevo)"); bm.to_mesh(hm); bm.free()
o = bpy.data.objects.new("Horizonte (saia do relevo)", hm); bpy.data.collections["Relevo"].objects.link(o)
m = M.get("Cerrado distante") or M.new("Cerrado distante"); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
for nd in [nd for nd in N if nd.type not in ("OUTPUT_MATERIAL", "BSDF_PRINCIPLED")]: N.remove(nd)
tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.0008; nz.inputs["Detail"].default_value = 8
L.new(tc.outputs["Object"], nz.inputs["Vector"])
cr = N.new("ShaderNodeValToRGB"); L.new(nz.outputs["Fac"], cr.inputs[0])
cr.color_ramp.elements[0].color = hexc("#5f6640"); cr.color_ramp.elements[1].color = hexc("#9b8058")
e = cr.color_ramp.elements.new(0.5); e.color = hexc("#79784a")
L.new(cr.outputs["Color"], N["Principled BSDF"].inputs["Base Color"]); N["Principled BSDF"].inputs["Roughness"].default_value = 0.95
hm.materials.append(m)
zh = zmed

# 4) sem volume no mundo (um volume infinito apaga a luz do sol); remove se existir
w = bpy.context.scene.world; nt = w.node_tree
for n in [n for n in nt.nodes if n.type == "PRINCIPLED_VOLUME"]: nt.nodes.remove(n)
for cam in [o for o in bpy.data.objects if o.type == "CAMERA"]: cam.data.clip_end = 80000
bpy.ops.wm.save_mainfile(); print("AJUSTES_OK", round(zh, 1))
