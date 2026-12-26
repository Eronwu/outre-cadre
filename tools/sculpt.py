# SPDX-License-Identifier: GPL-3.0-or-later
#
# This OutreCadre Blender script is free software. You can redistribute
# and/or modify it under version 3 of the GNU General Public License as
# published by the Free Software Foundation, or any later version.
# It is distributed without any warranty, including implied warranties
# of merchantability and fitness for a particular purpose.
# See ../docs/licenses/GPL-3.0.txt or https://www.gnu.org/licenses/.

"""Build Caterina, an original fictional sitter, with Blender 4.5 LTS.

Units are metres. X is camera-right, -Y faces the easel, Z is up.
The only portrait inputs for this actor are the two original Caterina studies.
"""
import math
import json
import bpy
import numpy as np
from PIL import Image

from studio import finish_mesh, ROOT, WORLD, PI, scene, sin, cos, smooth, material, seat, export, save

DEPTH = np.fromfile(ROOT/"tools/caterina-depth.bin", dtype="uint8").reshape(384, 256) / 255.
ALPHA = np.array(Image.open(WORLD/"caterina.webp").getchannel("A"))
POSES = json.loads((ROOT/"src/poses.json").read_text())
FRONT = material("Caterina_FirstLight", (.51, .34, .16), "caterina.webp")
BACK = material("Caterina_Veil", (.24, .14, .1), "caterina-rear.webp")
VELVET = material("Caterina_Velvet", (.13, .09, .08), "caterina-rear.webp")


def gauss(x, y, cx, cy, sx, sy):
    return math.exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)


def contour(y):
    span = 11 if 145 < y < 538 else 4
    rows = ALPHA[max(0, y-span):min(1536, y+span+1)]
    sides = [np.where(row > 174)[0] for row in rows]
    left, right = zip(*[(a[0], a[-1]) for a in sides if len(a)>5])
    return np.mean(left)+5, np.mean(right)-5


# Crown, temples, curls, neck, shoulders, sleeves, crossed hands and lap.
# Each ring has independent front/back radii. The reverse reference has its
# own painted silhouette, registered here by shoulder, waist and hairline.
sections = np.array([
    # py, front radius, rear radius, rear y, rear left, rear right
    [22, .021, .02, 10, 478, 551], [45,.047,.042,37,402,624],
    [90,.079,.079,82,357,661], [155,.099,.104,150,318,691],
    [218,.104,.118,213,287,725], [260,.1,.119,258,268,747],
    [326,.099,.118,318,257,743], [385,.094,.111,369,263,740],
    [432,.084,.107,424,253,749], [464,.062,.103,447,253,742],
    [505,.054,.098,478,266,740], [545,.052,.089,511,279,720],
    [575,.054,.086,532,301,697], [614,.069,.094,572,231,758],
    [660,.087,.106,615,169,841], [705,.107,.119,674,129,890],
    [780,.142,.123,750,96,915], [865,.157,.128,824,69,949],
    [948,.142,.127,903,80,945], [1030,.129,.123,980,84,931],
    [1100,.129,.123,1038,49,960], [1170,.151,.129,1106,57,947],
    [1230,.23,.131,1163,111,913], [1290,.278,.147,1225,143,881],
    [1340,.312,.149,1274,112,891], [1400,.346,.15,1330,66,921],
    [1490,.386,.156,1435,28,975], [1534,.404,.158,1498,14,1006]
])
# The eye sockets, cheeks, jaw, bridge and tip of the nose are independently
# sculpted. A single-view depth estimate alone flattens these regions.
def front_volume(x, y, radial, radius):
    d = DEPTH[min(383, int(y/4)), min(255, max(0, int(x/4)))]
    face = 1-smooth(456,610,y)
    relief = (d - .42) * .056
    relief += .012 * gauss(x,y,478,319,22,68)
    relief += .016 * gauss(x,y,478,341,29,23)
    relief += .004 * gauss(x,y,478,387,43,16)
    relief += .009 * gauss(x,y,481,431,45,30)
    relief -= .009 * gauss(x,y,479,488,89,25)
    for eye in (418, 539):
        relief -= .0055 * gauss(x,y,eye,260,43,21)
        relief += .003 * gauss(x,y,eye,231,46,17)
        relief += .006 * gauss(x,y,eye,310,50,37)
    # Separate the forearms, puff sleeves and crossed hands in depth.
    sleeve = (d-.43)*.104
    sleeve += .105 * gauss(x,y,181,1113,154,191)
    sleeve += .087 * gauss(x,y,820,1116,131,179)
    sleeve += .048 * gauss(x,y,475,1262,287,64)
    sleeve += .041 * gauss(x,y,679,1294,104,77)
    return radius*radial + (relief*face+sleeve*(1-face))*radial**.6


def make_actor():
    # Extra edge loops around the eyes and lips for the expression keys.
    ys = sorted(set([*range(22, 546, 7), *range(216, 292, 4), *range(352, 409, 4),
                     *range(548, 1532, 12), 1534]))
    nf, nb = 92, 32
    count = nf + nb
    vtx, params = [], []
    edges = []
    for y in ys:
        lower, upper = contour(y)
        fr, br, by, bl, bh = [np.interp(y,sections[:,0],col) for col in sections.T[1:]]
        edges.append((lower, upper, by, bl, bh))
        for j in range(count):
            front = j <= nf
            angle = PI*j/nf if front else PI + PI*(j-nf)/nb
            radial = abs(sin(angle))
            f = .5-.5*cos(angle)
            x = lower + (upper-lower)*f
            offset = .008 + .055*smooth(1040,1320,y) + .038*smooth(1350,1530,y)
            offset -= .025*smooth(600,810,y)*(1-smooth(1160,1270,y))*(2*f-1)
            z = offset + (front_volume(x,y,radial,fr) if front else -br*radial)
            # Project the front along the rays of the easel camera. The back
            # is an independent surface with real volume, sharing the seam.
            perspective = 1 - (z if front else offset)/1.63
            horiz = (x-487)*.00055*perspective
            high = 1.045 + (.41-y*.00055)*perspective
            if not front:
                high -= .105*radial*smooth(1240,1534,y)
            vtx.append((horiz,-z,high))
            params.append((x,y,radial if front else 0))
    obj = finish_mesh("Caterina",vtx,params,edges,ys,nf,nb,(FRONT,BACK,VELVET))

    obj.shape_key_add(name='Basis')
    smile = obj.shape_key_add(name='Smile')
    brow = obj.shape_key_add(name='Attention')
    for i,(x,y,radial) in enumerate(params):
        if not radial or y > 500: continue
        side = 1 if x > 480 else -1
        corner = 524 if side == 1 else 436
        eye = 539 if side == 1 else 418
        influence = gauss(x,y,corner,381,25,21)
        cheek = gauss(x,y,eye,324,50,46)
        lower_lid = gauss(x,y,eye,275,33,11)
        smile.data[i].co.x += side*(.00182*influence+.00057*cheek)
        smile.data[i].co.y -= .0019*cheek - .0011*influence
        smile.data[i].co.z += (.0032*influence+.00188*cheek+.00073*lower_lid) * (1 if side==1 else .87)
        brow.data[i].co.z += .0041 * gauss(x,y,eye,224,45,24)
        brow.data[i].co.y -= .0016 * gauss(x,y,eye,225,39,18)
    return obj, params, smile, brow


def rig_actor(obj, params):
    data = bpy.data.armatures.new("Seated rig")
    rig = bpy.data.objects.new("At the easel", data)
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    last = None
    for name,base,top,offset in [
        ('Root',.012,.616,0.), ('Spine',.616,1.104,0.),
        ('Neck',1.104,1.206,.007), ('Head',1.206,1.425,.012),
    ]:
        bone = data.edit_bones.new(name)
        bone.head = (-.008,-offset,base)
        bone.tail = (-.008,-offset,top)
        bone.parent = last
        last = bone
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.parent = rig
    obj.modifiers.new(name="Posture",type='ARMATURE').object = rig
    groups = [obj.vertex_groups.new(name=n) for n in ('Root','Spine','Neck','Head')]
    for i,(x,y,_) in enumerate(params):
        torso = 1-smooth(840,1250,y)
        neck = 1-smooth(457,719,y)
        head = 1-smooth(426,604,y)
        for group, weight in zip(groups, (1-torso,torso-neck,neck-head,head)):
            if weight > 1e-6:
                group.add([i],weight,'REPLACE')
    return rig


def animate(rig,smile,brow):
    # The same key poses are played by the browser. Values are angular
    # measurements in degrees, followed by the two expression weights.
    for second, yaw, nod, tilt, grin, look in POSES:
        frame = round(second*24)+1
        for name,factor in [('Neck',.32),('Head',.68)]:
            bone = rig.pose.bones[name]
            bone.rotation_mode = 'YXZ'
            bone.rotation_euler = tuple(math.radians(angle*factor) for angle in (nod,yaw,tilt))
            bone.keyframe_insert(data_path='rotation_euler',frame=frame)
        for key,value in [(smile,grin), (brow,look)]:
            key.value = value
            key.keyframe_insert(data_path='value',frame=frame)
    spine = rig.pose.bones['Spine']
    spine.rotation_mode = 'YXZ'
    for i in range(81):
        spine.rotation_euler.x = .005 * sin(2*PI*i/20)
        spine.keyframe_insert(data_path='rotation_euler',frame=1+i*6)
    scene.frame_set(1)


if __name__ == '__main__':
    actor, params, smile, brow = make_actor()
    rig = rig_actor(actor, params)
    seat()
    # The web loader reuses the source WebPs, so the .glb only needs UVs
    # and material slots. No images, scripts or external paths are embedded.
    export("caterina", rigged=True)
    animate(rig,smile,brow)
    save('Caterina', actor, 'Original fictional character. Painted studies and sculpt for Passage 711.')
