# SPDX-License-Identifier: GPL-3.0-or-later
#
# This OutreCadre Blender script is free software. You can redistribute
# and/or modify it under version 3 of the GNU General Public License as
# published by the Free Software Foundation, or any later version.
# It is distributed without any warranty, including implied warranties
# of merchantability and fitness for a particular purpose.
# See ../docs/licenses/GPL-3.0.txt or https://www.gnu.org/licenses/.

"""Static portrait study. No animation rig or expression targets.
Project every front vertex from the original panel onto its own viewing
ray. The back surface and the garment below the frame are interpretations.
"""
import json
import math
import numpy as np
from studio import ROOT, WORLD, PI, sin, cos, smooth, material, seat, export, save, finish_mesh

traces = json.loads((ROOT/'tools/contours.json').read_text())
outline = np.array(traces["profile"])
back = np.array(traces["rearProfile"])
depth = np.fromfile(WORLD/'portrait.bin', dtype='uint8').reshape(384,256) / 255.
nf, nb = 92, 32
edges, vtx, params, ys = [], [], [], []
front = material('Panel_Front', (.25,.20,.08), '../art/lisa.webp')
reverse = material('Panel_Reverse', (.14,.07,.03), 'reverse.webp')
velvet = material('Panel_Velvet', (.11,.06,.04), 'reverse.webp')

for py in np.linspace(136,1430,174):
    t = (py-136)/1294
    left, right, radius = [np.interp(py,outline[:,0],col) for col in outline.T[1:]]
    bl, bh = [np.interp(t,back[:,0],col) for col in back.T[1:]]
    edges.append((left*1024/960,right*1024/960,95+t*1430,bl,bh))
    ys.append(py*1536/1431)
    for j in range(nf+nb):
        a = PI*j/nf if j <= nf else PI+PI*(j-nf)/nb
        curve = abs(sin(a))
        px = left+(right-left)*(.5-.5*cos(a))
        u,v = px/960,py/1431
        if j<=nf:
            d = depth[int(v*384),int(u*256)]
            weight = smooth(520,770,py)
            hands = smooth(960,1190,py)
            relief = (.157*weight+.185*(1-weight))*(d-.5)
            nose = .014*math.exp(-((px-420)/37)**2-((py-395)/50)**2)
            z = (radius+relief+.112*hands+nose)*curve
        else:
            z = -min(radius,.169)*curve
        scale = (1.63-z)/1.63 if j <= nf else 1.
        # WEBP image aspect and 0.943 metre virtual field at the chair.
        x = (u-.5)*.943*960/1431*scale
        h = 1.045+(.5-v)*.943*scale
        vtx.append((x,-z,h))
        params.append((px,py,curve))

model = finish_mesh("Panel", vtx, params, edges, ys, nf, nb, (front,reverse,velvet))
seat()
export("portrait")
save("La-Joconde", model, "Leonardo da Vinci, Mona Lisa. Static depth reconstruction. Back and seat imagined.")
