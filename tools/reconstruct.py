"""Bake the environment mesh. Run from the project root, not from the player."""
from pathlib import Path
import hashlib
import sys
import json
import cv2
import numpy as np
import torch

sys.path.insert(0, str(Path(".work/DA360").resolve()))
from networks import DA360

WEIGHTS = Path(".work/DA360_small.pth")
SOURCE = Path("public/world/valley.webp")
OUTPUT = SOURCE.parent
CHECKSUM = 'cba5dfeeb2199b4a7089a98ce08c7506c1e5ea12b22c3e4ad51cbdb15150dd74'


def infer():
    if hashlib.sha256(WEIGHTS.read_bytes()).hexdigest() != CHECKSUM:
        raise ValueError("Unexpected DA360 small checkpoint")
    state = torch.load(WEIGHTS, map_location='cpu', weights_only=True)
    h, w = state["height"], state["width"]
    model = DA360(h, w, dinov2_encoder=state["dinov2_encoder"])
    model.load_state_dict({k: state[k] for k in model.state_dict()}, strict=True)
    model.eval()
    rgb = cv2.cvtColor(cv2.imread(str(SOURCE)), cv2.COLOR_BGR2RGB)
    rgb = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_CUBIC)
    image = torch.tensor(rgb, dtype=torch.float32) / 255.
    image = (image - torch.tensor([.485, .456, .406])) / torch.tensor([.229, .224, .225])
    with torch.inference_mode():
        disp = model(image.permute(2, 0, 1)[None])['pred_disp'].squeeze().numpy()
    if not (np.isfinite(disp).all() and disp.min() > 0):
        raise ValueError('Invalid disparity')
    print('DA360 disparity', disp.shape, np.percentile(disp, [1, 25, 50, 75, 99]))
    return 1 / disp


# Adapted from WorldGen pano_unit_rays and convert_rgbd2mesh_panorama
# by Ziyang Xie, Apache-2.0. Local variant uses -Z, welded seam, quantized
# geometry and shared UV topology reconstructed by Three.js at load time.
def backproject(distance, w=512, h=256):
    d = cv2.resize(distance, (w, h), interpolation=cv2.INTER_AREA)
    d = cv2.GaussianBlur(d, (5, 5), 0.9)
    lo, hi = np.percentile(d, [1, 98])
    # A single view has no physical scale. Allocate the first 60m to the
    # explorable foreground. Compress distant sky to fit the far clip plane.
    relative = np.clip((np.log(d) - np.log(lo))/(np.log(hi)-np.log(lo)), 0, 1)
    meters = 62 + 310 * relative**1.6
    u = (torch.arange(w).float() + 0.5) / w
    v = (torch.arange(h).float() + 0.5) / h
    vv, uu = torch.meshgrid(v, u, indexing='ij')
    phi = uu * 2 * torch.pi - torch.pi
    theta = vv * torch.pi - torch.pi / 2
    x = torch.cos(theta) * torch.sin(phi)
    y = -torch.sin(theta)
    z = -torch.cos(theta) * torch.cos(phi)
    rays = torch.stack((x, y, z), dim=-1)
    vertices = torch.tensor(meters).reshape(-1, 1) * rays.reshape(-1, 3)
    xyz = np.rint(vertices.numpy() * 64).astype('<i2')
    return xyz, w, h


if __name__ == '__main__':
    torch.set_num_threads(4)
    xyz, w, h = backproject(infer())
    target = OUTPUT/'ridges.bin'
    target.write_bytes(xyz.tobytes())
    meta = dict(columns=w, rows=h, unitsPerMeter=64, model="hljiang/DA360 small",
                inputSHA256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                weightsSHA256=CHECKSUM, meshSHA256=hashlib.sha256(target.read_bytes()).hexdigest())
    (OUTPUT/'ridges.json').write_text(json.dumps(meta, indent=2)+'\n')
    print('Baked', w*h, 'vertices into', target)


def portrait_field(source="public/art/lisa.webp", target=OUTPUT/"portrait.bin"):
    # Depth Anything V2 Small on the actual panel, with the original ViT
    # head (no spherical padding). 8-bit near-to-far data for the portal.
    from depth_anything_v2.dpt import DepthAnythingV2
    checkpoint = Path('.work/depth_anything_v2_vits.pth')
    expected = '715fade13be8f229f8a70cc02066f656f2423a59effd0579197bbf57860e1378'
    if hashlib.sha256(checkpoint.read_bytes()).hexdigest() != expected:
        raise ValueError('Unexpected portrait checkpoint')
    net = DepthAnythingV2(encoder='vits', features=64, out_channels=[48, 96, 192, 384])
    net.load_state_dict(torch.load(checkpoint, map_location='cpu', weights_only=True))
    net.eval()
    rgb = cv2.cvtColor(cv2.imread(str(source)), cv2.COLOR_BGR2RGB)
    image = torch.tensor(cv2.resize(rgb, (518, 770), interpolation=cv2.INTER_CUBIC), dtype=torch.float32)/255.
    image = (image - torch.tensor([.485, .456, .406])) / torch.tensor([.229, .224, .225])
    with torch.inference_mode():
        disp = net(image.permute(2, 0, 1)[None]).squeeze().clamp_min(0).numpy()
    disp = cv2.resize(disp,(256,384),interpolation=cv2.INTER_AREA)
    lo, hi = np.percentile(disp,[.3,99.7])
    depth = np.rint(255*np.clip((disp-lo)/(hi-lo),0,1)).astype('uint8')
    print('Portrait depth distribution', np.percentile(depth, [1,10,30,50,70,90,99]))
    target.write_bytes(depth.tobytes())


if __name__ == '__main__':
    portrait_field()
    portrait_field(OUTPUT / "caterina.webp", Path("tools/caterina-depth.bin"))
