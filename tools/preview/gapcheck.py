"""Gap check of a held weapon as the game loads it (1.0.53): textured 3D views from eight angles at the held size, and a
sweep over many angles that counts see-through pixels.
usage: python gapcheck.py <assets/lotrnpcs dir> <item code> <out.png> [<label>]
Reads the built itemtype (rotation, scale), shape and texture. Orthographic z-buffer; transparent texels are see-through,
as in game. Two counts per view:
  holes  background pixels closed in by the model (a hole or slit with material all round);
  slits  background pixels between material at most ~0.03 blocks apart (also finds slits open at one end; the inner
         corners of the outline add a few).
'inside' counts pixels showing the inner side of a face: 0 means the game's face culling can't open a gap either."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vsrender import D, RXYZ, S, load, local

BG = (236, 236, 242)
# corner order: texture top-left, top-right, bottom-right, bottom-left (seen from outside)
FACE = {"north": ((1, 1, 0), (0, 1, 0), (0, 0, 0), (1, 0, 0)), "south": ((0, 1, 1), (1, 1, 1), (1, 0, 1), (0, 0, 1)),
        "east": ((1, 1, 1), (1, 1, 0), (1, 0, 0), (1, 0, 1)), "west": ((0, 1, 0), (0, 1, 1), (0, 0, 1), (0, 0, 0)),
        "up": ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)), "down": ((0, 0, 1), (1, 0, 1), (1, 0, 0), (0, 0, 0))}
VIEWS = [("flat side A", 0, 0), ("flat side B", 180, 0), ("front (from the tip)", 90, 0), ("back (from the pommel)", -90, 0),
         ("edge-on from above", 0, 90), ("edge-on from below", 0, -90), ("three-quarter 1", 35, 25), ("three-quarter 2", 215, -30)]


def faces(shape, root):
    out = []
    def walk(els, parent):
        for e in els:
            m = parent @ local(e, {})
            s = np.array([(e["to"][i] - e["from"][i]) / 16 for i in range(3)])
            for name, f in (e.get("faces") or {}).items():
                if f.get("enabled", True) and f.get("texture"):
                    assert not f.get("rotation"), "face rotation not handled"
                    out.append((np.array([(m @ np.append(np.array(c) * s, 1))[:3] for c in FACE[name]]), f["uv"]))
            walk(e.get("children") or [], m)
    walk(shape["elements"], root)
    return out


def view(fs, tex, sc, yaw, pitch, k, xr=None):
    """-> image, hit mask, pixels showing a face's inner side. k = pixels per block; xr crops to that x range (blocks)."""
    y, p = yaw * D, pitch * D
    f = np.array([-np.sin(y) * np.cos(p), -np.sin(p), -np.cos(y) * np.cos(p)])
    r = np.array([np.cos(y), 0, -np.sin(y)]); u = np.cross(r, f)
    if xr:   # a clip box: whole faces are kept, pixels outside the range dropped below
        pts = np.array([[min(max(q[0], xr[0]), xr[1]), q[1], q[2]] for c, _ in fs if c[:, 0].max() > xr[0] and c[:, 0].min() < xr[1] for q in c])
    else:
        pts = np.concatenate([c for c, _ in fs])
    lo = np.array([(pts @ r).min(), (-(pts @ u)).min()]) * k - 10
    hi = np.array([(pts @ r).max(), (-(pts @ u)).max()]) * k + 10
    W, H = (int(v) + 1 for v in hi - lo)
    zb = np.full((H, W), np.inf); img = np.zeros((H, W, 3), np.uint8); img[:] = BG; inner = np.zeros((H, W), bool)
    for c, (u1, v1, u2, v2) in fs:
        s = np.stack([c @ r * k - lo[0], -(c @ u) * k - lo[1]], 1); z = c @ f
        a, b = s[1] - s[0], s[3] - s[0]; det = a[0] * b[1] - a[1] * b[0]
        if abs(det) < 1e-6: continue
        x0, y0 = np.maximum(np.floor(s.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(s.max(0)).astype(int) + 1, (W, H))
        if x0 >= x1 or y0 >= y1: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; dx, dy = xx + .5 - s[0][0], yy + .5 - s[0][1]
        i, j = (dx * b[1] - dy * b[0]) / det, (a[0] * dy - a[1] * dx) / det
        e = 1e-6; ok = (i >= -e) & (i <= 1 + e) & (j >= -e) & (j <= 1 + e)
        zz = z[0] + i * (z[1] - z[0]) + j * (z[3] - z[0]); ok &= zz < zb[y0:y1, x0:x1]
        if xr:
            wx = c[0][0] + i * (c[1][0] - c[0][0]) + j * (c[3][0] - c[0][0]); ok &= (wx >= xr[0]) & (wx <= xr[1])
        t = tex[np.clip(((v1 + j * (v2 - v1)) * sc).astype(int), 0, tex.shape[0] - 1), np.clip(((u1 + i * (u2 - u1)) * sc).astype(int), 0, tex.shape[1] - 1)]
        ok &= t[..., 3] > 12
        n = np.cross(c[3] - c[0], c[1] - c[0]); n /= np.linalg.norm(n)   # outward
        zb[y0:y1, x0:x1][ok] = zz[ok]; inner[y0:y1, x0:x1][ok] = n @ f > 0
        # lightened: the swords are near black and seams must be visible in the sheet
        img[y0:y1, x0:x1][ok] = np.clip((t[..., :3] * 1.6 + 20) * (.6 + .4 * abs(n @ f)), 0, 255)[ok]
    return Image.fromarray(img), np.isfinite(zb), int(inner.sum())


def holes(hit):
    """mask of background closed in by the model: what a fill from the border can't reach (whole runs at a time)"""
    free = np.pad(~hit, 1, constant_values=True); reach = np.zeros_like(free); reach[0] = True
    def runs(a):   # an id per horizontal run of equal cells
        step = np.ones(a.shape, bool); step[:, 1:] = a[:, 1:] != a[:, :-1]
        return np.cumsum(step.ravel()).reshape(a.shape) - 1
    rows, cols = runs(free), runs(free.T)
    n = -1
    while n != (n := int(reach.sum())):
        reach = (np.bincount(rows.ravel(), reach.ravel()) > 0)[rows] & free
        reach = ((np.bincount(cols.ravel(), reach.T.ravel()) > 0)[cols]).T & free
    return (free & ~reach)[1:-1, 1:-1]


def slits(hit, k):
    n = max(3, int(k * .03) // 2 * 2 + 1)
    im = Image.fromarray((np.pad(hit, n) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(n)).filter(ImageFilter.MinFilter(n))
    return (np.array(im)[n:-n, n:-n] > 0) & ~hit


def main():
    gen, code, out = sys.argv[1:4]; label = sys.argv[4] if len(sys.argv) > 4 else code
    tf = load(f"{gen}/itemtypes/orcweapon-{code}.json")["tpHandTransform"]
    shape = load(f"{gen}/shapes/item/orcweapon/{code}.json")
    tex = np.array(Image.open(f"{gen}/textures/item/orcweapon/atlas/{code}.png").convert("RGBA"))
    sc = tex.shape[1] / shape["textureWidth"]; ro = tf["rotation"]
    fs = faces(shape, S(*[tf["scale"]] * 3) @ RXYZ(*(ro.get(a, 0) * D for a in "xyz")))
    P = np.concatenate([c for c, _ in fs]); lo, hi = P[:, 0].min(), P[:, 0].max()
    print(f"{label}: {len(fs) // 6} boxes, held size {np.round(P.max(0) - P.min(0), 3)} blocks, see-through texels {(tex[..., 3] < 255).sum()}")
    parts = [("whole", 400, None), ("tip end", 900, (hi - .45, hi + .01)), ("hilt", 900, (lo - .01, lo + .55 if hi - lo < 2 else lo + .85))]
    cells = []
    for part, k, xr in parts:
        for name, yaw, pitch in VIEWS:
            im, hit, inner = view(fs, tex, sc, yaw, pitch, k, xr)
            h, s = holes(hit), slits(hit, k)
            a = np.array(im); a[h] = (255, 0, 0); im = Image.fromarray(a)
            note = f"holes {h.sum()}, slits {s.sum()}" + ("" if xr else f", inside {inner}")
            print(f"  {part:8} {name:28} {note}"); cells.append((f"{part}: {name}  ({note})", im))
    # Opposite directions have the same outline, so half the sphere covers every angle.
    sweep = [(int(holes(view(fs, tex, sc, yaw + 1.3, pitch * .99, 400)[1]).sum()), (yaw, pitch)) for yaw in range(0, 180, 15) for pitch in range(-90, 91, 15)]
    total, hit_views, worst = len(sweep), sum(h > 0 for h, _ in sweep), max(sweep)
    print(f"  sweep: {total} angles, {hit_views} with holes (worst {worst[0]} px at yaw,pitch {worst[1]})")
    cols, x, y, rowh, W = [], 0, 20, 0, 1900
    for title, im in cells:   # flow layout
        w = max(im.width, 330)
        if x + w > W: x, y, rowh = 0, y + rowh, 0
        cols.append((x, y, title, im)); x += w + 8; rowh = max(rowh, im.height + 20)
    sheet = Image.new("RGB", (W, y + rowh), "white"); d = ImageDraw.Draw(sheet)
    d.text((4, 4), f"{label}: built shape at held scale, textures lightened, holes would be red. Sweep: {hit_views} of {total} angles with holes", fill=(180, 0, 0))
    for x, y, title, im in cols:
        d.text((x + 4, y + 4), title, fill=(0, 0, 0)); sheet.paste(im, (x, y + 18))
    sheet.save(out, optimize=True); print("  wrote", out)


if __name__ == "__main__":
    main()
