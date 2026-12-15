"""Horizontal-cross cubemap (4x3, like the SBS Cloudy Skyboxes) -> equirectangular panorama for Blender's Environment Texture.

python -I cubemap_to_equirect.py <in_dir> <out_dir> [width=2048]
"""
import glob
import os
import sys

import numpy as np
from PIL import Image


def convert(path, out, W=2048):
    cm = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)
    F = cm.shape[1] // 4                                  # face size
    cell = lambda c, r: cm[r * F:(r + 1) * F, c * F:(c + 1) * F]
    faces = {"+z": cell(1, 1), "+x": cell(2, 1), "-z": cell(3, 1), "-x": cell(0, 1), "+y": cell(1, 0), "-y": cell(1, 2)}
    H = W // 2
    lon = (np.arange(W) + 0.5) / W * 2 * np.pi - np.pi    # -pi..pi, centre = front (+z)
    lat = np.pi / 2 - (np.arange(H) + 0.5) / H * np.pi     # +pi/2 top
    lon, lat = np.meshgrid(lon, lat)
    x, y, z = np.sin(lon) * np.cos(lat), np.sin(lat), np.cos(lon) * np.cos(lat)
    ax, ay, az = np.abs(x), np.abs(y), np.abs(z)
    out_img = np.zeros((H, W, 3), np.float32)
    sel = [("+z", (az >= ax) & (az >= ay) & (z > 0), x / az, -y / az),
           ("-z", (az >= ax) & (az >= ay) & (z <= 0), -x / az, -y / az),
           ("+x", (ax > az) & (ax >= ay) & (x > 0), -z / ax, -y / ax),
           ("-x", (ax > az) & (ax >= ay) & (x <= 0), z / ax, -y / ax),
           ("+y", (ay > ax) & (ay > az) & (y > 0), x / ay, z / ay),
           ("-y", (ay > ax) & (ay > az) & (y <= 0), x / ay, -z / ay)]
    for key, m, u, v in sel:
        f = faces[key]
        px = np.clip(((u[m] + 1) / 2 * (F - 1)), 0, F - 1)
        py = np.clip(((v[m] + 1) / 2 * (F - 1)), 0, F - 1)
        x0, y0 = np.floor(px).astype(int), np.floor(py).astype(int)
        x1, y1 = np.minimum(x0 + 1, F - 1), np.minimum(y0 + 1, F - 1)
        fx, fy = (px - x0)[:, None], (py - y0)[:, None]
        out_img[m] = (f[y0, x0] * (1 - fx) * (1 - fy) + f[y0, x1] * fx * (1 - fy) + f[y1, x0] * (1 - fx) * fy + f[y1, x1] * fx * fy)
    Image.fromarray(np.clip(out_img, 0, 255).astype(np.uint8)).save(out)


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 2048
    os.makedirs(dst, exist_ok=True)
    for p in sorted(glob.glob(os.path.join(src, "*.png"))):
        num = "".join(ch for ch in os.path.basename(p).split("-")[0] if ch.isdigit())
        out = os.path.join(dst, f"sbs_sky_{int(num):02d}.png")
        convert(p, out, W)
        print("ok", out)
