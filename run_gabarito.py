import os
H=os.path.expanduser("~/Brasilia3D")
g={"__name__":"__x__","SO":["historia_gabarito_norte","historia_gabarito_sul"]}
exec(open(H+"/historias_blender.py").read(), g)
