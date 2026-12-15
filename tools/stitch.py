"""Stitch pitched Roblox Studio captures into one tall rectilinear frame.

Each tile is a capture taken from the same camera position, rotated only in
pitch (about the camera's right axis) by `pitches` degrees, with vertical FOV
`tile_vfov`. Output is a virtual pinhole camera with vertical FOV `out_vfov`.

python stitch.py out.png --tile-vfov 30 --out-vfov 70 --size 1080x1920 \
       --tile top.jpg:22 --tile mid.jpg:0 --tile bot.jpg:-22
"""
import argparse
import math

import numpy as np
from PIL import Image


def stitch(tiles, tile_vfov, out_vfov, size):
    W, H = size
    tv = math.tan(math.radians(out_vfov) / 2)
    th = tv * W / H
    xs = (np.arange(W) + 0.5) / W * 2 - 1
    ys = 1 - (np.arange(H) + 0.5) / H * 2
    X, Y = np.meshgrid(xs * th, ys * tv)           # ray = f + X r + Y u  (camera space: x right, y up, z fwd)
    Z = np.ones_like(X)

    acc = np.zeros((H, W, 3), np.float64)
    wsum = np.zeros((H, W), np.float64)
    for img, pitch in tiles:
        arr = np.asarray(img.convert("RGB"), np.float64)
        h, w = arr.shape[:2]
        ttv = math.tan(math.radians(tile_vfov) / 2)
        tth = ttv * w / h
        p = math.radians(pitch)
        # rotate ray into tile frame (tile pitched up by p): inverse rotation about x
        yt = Y * math.cos(p) - Z * math.sin(p)
        zt = Y * math.sin(p) + Z * math.cos(p)
        xt = X
        valid = zt > 1e-6
        u = np.where(valid, xt / zt / tth, 9)
        v = np.where(valid, yt / zt / ttv, 9)
        inside = (np.abs(u) <= 1) & (np.abs(v) <= 1)
        # feather weight: strongest at tile centre (vertical)
        wgt = np.clip(1 - np.abs(v), 0, 1) ** 2 * inside
        px = (u + 1) / 2 * (w - 1)
        py = (1 - v) / 2 * (h - 1)
        # bilinear sample
        x0 = np.clip(np.floor(px).astype(int), 0, w - 2); y0 = np.clip(np.floor(py).astype(int), 0, h - 2)
        fx = np.clip(px - x0, 0, 1)[..., None]; fy = np.clip(py - y0, 0, 1)[..., None]
        c = (arr[y0, x0] * (1 - fx) * (1 - fy) + arr[y0, x0 + 1] * fx * (1 - fy)
             + arr[y0 + 1, x0] * (1 - fx) * fy + arr[y0 + 1, x0 + 1] * fx * fy)
        acc += c * wgt[..., None]
        wsum += wgt
    out = acc / np.maximum(wsum, 1e-9)[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--tile", action="append", required=True, help="path:pitchDeg")
    ap.add_argument("--tile-vfov", type=float, default=30)
    ap.add_argument("--out-vfov", type=float, default=70)
    ap.add_argument("--size", default="1080x1920")
    a = ap.parse_args()
    tiles = []
    for t in a.tile:
        path, pitch = t.rsplit(":", 1)
        tiles.append((Image.open(path), float(pitch)))
    W, H = map(int, a.size.split("x"))
    stitch(tiles, a.tile_vfov, a.out_vfov, (W, H)).save(a.out, quality=95)


if __name__ == "__main__":
    main()
