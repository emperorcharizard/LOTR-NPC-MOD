"""Solves a two-handed hold pose for a long weapon (1.0.22, owner: the Easterling axe "should have a unique two handed
animation hold"; it shared the hammers' shoulder carry). Writes tools/anims/<code>.json and a preview PNG.

    python tools/preview/solvehold.py [halberdhold|elfswordhold]        (after python tools/build.py)

The pose (halberd guard): the shaft slants across the front of the body, head up beyond the right shoulder and a little
forward, blade facing forward; the right hand holds the wrap (the item's grip) in front of the right chest, the left
hand the shaft lower down in front of the belly. The arms' joint angles are searched (random restarts and shrinking
coordinate steps, no scipy) so that the right hand and the item hit the target line and blade direction, the left
hand lands on the shaft, and no arm or shaft point enters the torso or head. Forward is -X (checked: the game's spearhit
thrusts the right hand to x -0.56 at its impact frame), the right side -Z (the right hand hangs at z 0.22, the left at
0.78). A first try with forward +X put the halberd behind the back, the right arm bent backwards (owner caught it)."""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vsrender import boxes, render, T, S, RXYZ, D, corners  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEN = os.path.join(ROOT, "build", "gen", "assets", "lotrnpcs")
LRC = os.path.join(ROOT, "build", "lrc", "assets", "lrc")
# Each hold: the body, the item, its shaft axis (y, z on the model), the item's ends and grip (x), a probe toward its
# blade or edge (model offset from the axis), and the targets in blocks (body centre x 0.5, z 0.5, feet y 0):
# R the right hand at the grip, U up the shaft toward the head, the left hand LEFT_BELOW down the shaft from the
# right, BLADE the way the blade or edge faces (made perpendicular to U), and soft elbow targets.
# 1.0.52 solve: the right hand reaches 0.72 at most (elfswordhold 1.16), the blade 40 degrees up.
RB, UB, BB = (0.20, 0.63, 0.14), (-0.84, 0.54, 0.0), 0.22
HOLDS = {
    # Halberd guard (1.0.22): across the body, head up beyond the right shoulder, blade forward.
    "halberdhold": dict(body="seraph-faceless", item="eastaxe", axis=(0.75, 8.0), ends=(-9, 59), grip=21.0, probe=(44.0, 4.0 - 0.75, 0.0),
                        R=(0.16, 1.22, 0.33), U=(-0.20, 0.80, -0.60), below=0.42, blade=(-1.0, 0.0, 0.0),
                        elbow_r=(0.45, -0.32, 0.12), elbow_l=(0.45, -0.05, 0.86)),
    # Upright two-handed hold (1.0.32, elven longsword; owner's film stills): blade straight up before the right
    # shoulder, edge forward, right hand under the guard at the chest, left hand lower by the pommel, elbows out.
    "elfswordhold": dict(body="elf-faceless", item="elflongsword", axis=(0.0, 9.05), ends=(-1, 38), grip=15.0, probe=(30.0, 0.0, -3.0),
                         R=(0.16, 1.28, 0.30), U=(-0.06, 1.0, 0.0), below=0.50, blade=(-1.0, 0.0, 0.0),
                         elbow_r=(0.50, -0.28, 0.02), elbow_l=(0.48, 0.12, 0.95), natural_elbows=True),
    # Uruk-hai berserker sword (1.0.52, owner: the grip about half a block lower than elfswordhold's 1.16 on the
    # Uruk-hai body). Upright, its pommel (0.75 below the grip) would touch the ground, so the blade leans forward.
    "berserkerhold": dict(body="seraph-faceless", item="urukberserker", axis=(0.0, 9.05), ends=(0, 54), grip=15.0, probe=(35.0, 0.0, 3.0),
                          R=RB, U=UB, below=BB, blade=(-1.0, 0.0, 0.0),
                          elbow_r=(0.55, -0.25, 0.0), elbow_l=(0.50, 0.15, 0.90), natural_elbows=True, version="1.0.52"),
}
CODE = sys.argv[1] if len(sys.argv) > 1 else "halberdhold"
H = HOLDS[CODE]
ITEM = H["item"]
AXIS_Y, AXIS_Z = H["axis"]
R = np.array(H["R"], float)
U = np.array(H["U"], float)
U /= np.linalg.norm(U)
LEFT_BELOW = H["below"]
BLADE = np.array(H["blade"], float)
BLADE = BLADE - U * BLADE.dot(U)
BLADE /= np.linalg.norm(BLADE)
L = R - U * LEFT_BELOW
# Elbows (soft), y relative to the hand they lead to.
ELBOW_R = np.array(H["elbow_r"]) + np.array([0, R[1], 0])
ELBOW_L = np.array(H["elbow_l"]) + np.array([0, L[1], 0])


def load(p):
    return json.load(open(p, encoding="utf-8-sig"))


body = load(os.path.join(LRC, "shapes", "entity", "humanoid", H["body"] + ".json"))
item = load(os.path.join(GEN, "itemtypes", f"orcweapon-{ITEM}.json"))
tf = item["tpHandTransform"]
shape = load(os.path.join(GEN, "shapes", "item", "orcweapon", f"{ITEM}.json"))
SC = tf["scale"]


def pose_of(v):
    names = ["UpperArmR", "LowerArmR", "ItemAnchor", "UpperArmL", "LowerArmL"]
    return {n: {"degX": v[3 * i], "degY": v[3 * i + 1], "degZ": v[3 * i + 2]} for i, n in enumerate(names)}


def fk(v):
    out, aps = [], {}
    boxes(body["elements"], np.eye(4), pose_of(v), out, aps, lambda e, t: e["name"])
    return out, aps


def elbow(out, name):
    """World point of the lower arm's rotation origin (the elbow)."""
    m, size, _ = next(b for b in out if b[2] == name)
    e = find(body["elements"], name)
    f = e["from"]
    o = e.get("rotationOrigin") or [0, 0, 0]
    return (m @ np.array([(o[0] - f[0]) / 16, (o[1] - f[1]) / 16, (o[2] - f[2]) / 16, 1]))[:3]


def find(es, n):
    for e in es:
        if e["name"] == n:
            return e
        r = find(e.get("children") or [], n)
        if r:
            return r


def ap_point(aps, code):
    m, ap = aps[code]
    return (m @ np.array([float(ap["posX"]) / 16, float(ap["posY"]) / 16, float(ap["posZ"]) / 16, 1]))[:3]


def item_matrix(aps):
    """As EntityShapeRenderer.RenderItem places an item on RightHand (heldpreview.py item_boxes)."""
    apm, ap = aps["RightHand"]
    tr, rot = tf["translation"], tf["rotation"]
    return (apm @ S(SC, SC, SC) @ T(float(ap["posX"]) / 16 + tr["x"], float(ap["posY"]) / 16 + tr["y"], float(ap["posZ"]) / 16 + tr["z"])
            @ RXYZ((float(ap["rotationX"]) + rot.get("x", 0)) * D, (float(ap["rotationY"]) + rot.get("y", 0)) * D, (float(ap["rotationZ"]) + rot.get("z", 0)) * D))


def item_point(im, x, y=None, z=None):
    y = AXIS_Y if y is None else y
    z = AXIS_Z if z is None else z
    return (im @ np.array([x / 16, y / 16, z / 16, 1]))[:3]


# Torso, head, thigh and shin (1.0.29) boxes at rest (the hold moves only the arms), slightly grown: nothing may enter them.
rest, _ = fk(np.zeros(15))
SOLID = []
for m, size, name in rest:
    if name in ("UpperTorso", "LowerTorso", "Head", "Neck", "UpperFootL", "UpperFootR", "LowerFootL", "LowerFootR"):
        pts = np.array(corners(m, size))
        SOLID.append((pts.min(0) - 0.03, pts.max(0) + 0.03))


def inside(p):
    return sum(float(np.prod(np.clip(np.minimum(p - lo, hi - p), 0, None)) ** (1 / 3)) for lo, hi in SOLID)


def elbow_limits(v, i):
    """1.0.33 (owner: the elf's "left arm is inverted"): the solver bent a forearm backwards (rotationZ +60, a 42 degree
    sideways turn). The game's own animations bend the elbow with rotationZ between 0 and about -150 and turn the
    forearm little (holdbothhands: LowerArmL x 30, y -16, z -60). Squared degrees outside that, for the lower arm at
    v[i:i+3]."""
    x, y, z = v[i], v[i + 1], v[i + 2]
    over = max(0.0, z) + max(0.0, -150 - z) + max(0.0, abs(x) - 50) + max(0.0, abs(y) - 30)
    return over * over


def cost_right(v):
    out, aps = fk(v)
    im = item_matrix(aps)
    hand = ap_point(aps, "RightHand")
    grip = item_point(im, H["grip"])
    axis = item_point(im, H["ends"][1]) - grip
    axis /= np.linalg.norm(axis)
    px, dy, dz = H["probe"]
    blade = item_point(im, px, AXIS_Y + dy, AXIS_Z + dz) - item_point(im, px)
    blade /= np.linalg.norm(blade)
    c = 400 * np.sum((hand - R) ** 2) + 400 * np.sum((grip - R) ** 2) + 20 * (1 - axis.dot(U)) + 6 * (1 - blade.dot(BLADE))
    for x in np.linspace(H["ends"][0], H["ends"][1], 36):
        c += 60 * inside(item_point(im, x))
    for m, size, name in out:
        if name in ("UpperArmR", "LowerArmR"):
            c += 60 * sum(inside(p) for p in corners(m, size))
    c += 30 * np.sum((elbow(out, "LowerArmR") - ELBOW_R) ** 2)
    if H.get("natural_elbows"):
        c += 0.05 * elbow_limits(v, 3)
    c += 2e-5 * np.sum(np.array(v[0:9]) ** 2)
    return c


def cost_left(v, im):
    out, aps = fk(v)
    hand = ap_point(aps, "LeftHand")
    # Nearest point on the shaft line to the hand.
    a, b = item_point(im, H["ends"][0]), item_point(im, H["ends"][1])
    t = np.clip((hand - a).dot(b - a) / (b - a).dot(b - a), 0, 1)
    on = a + t * (b - a)
    c = 400 * np.sum((hand - L) ** 2) + 400 * np.sum((hand - on) ** 2)
    for m, size, name in out:
        if name in ("UpperArmL", "LowerArmL"):
            c += 60 * sum(inside(p) for p in corners(m, size))
    c += 30 * np.sum((elbow(out, "LowerArmL") - ELBOW_L) ** 2)
    if H.get("natural_elbows"):
        c += 0.05 * elbow_limits(v, 12)
    c += 2e-5 * np.sum(np.array(v[9:15]) ** 2)
    return c


def search(cost, v0, idx, rng, restarts=24, start=60.0):
    best_v, best_c = None, float("inf")
    for r in range(restarts):
        v = np.array(v0, float)
        if r:
            v[idx] = rng.uniform(-120, 120, len(idx))
        c = cost(v)
        step = start
        while step > 0.05:
            improved = False
            for i in idx:
                for d in (step, -step):
                    w = v.copy()
                    w[i] = min(180, max(-180, w[i] + d))
                    cw = cost(w)
                    if cw < c:
                        v, c, improved = w, cw, True
            if not improved:
                step /= 2
        if c < best_c:
            best_v, best_c = v, c
    return best_v, best_c


def main():
    rng = np.random.default_rng(22)
    v = np.zeros(15)
    v, cr = search(cost_right, v, list(range(9)), rng)
    _, aps = fk(v)
    im = item_matrix(aps)
    v, cl = search(lambda w: cost_left(w, im), v, list(range(9, 15)), rng)
    out, aps = fk(v)
    hand_r, hand_l = ap_point(aps, "RightHand"), ap_point(aps, "LeftHand")
    a, b = item_point(im, H["ends"][0]), item_point(im, H["ends"][1])
    t = np.clip((hand_l - a).dot(b - a) / (b - a).dot(b - a), 0, 1)
    print(f"right cost {cr:.4f}, left cost {cl:.4f}")
    print("right hand off target (px)", np.round((hand_r - R) * 16, 2), " left hand off target (px)", np.round((hand_l - L) * 16, 2),
          " left hand off shaft (px)", round(float(np.linalg.norm(hand_l - (a + t * (b - a)))) * 16, 2))
    print("head end", np.round(b, 2), "butt end", np.round(a, 2))
    names = ["UpperArmR", "LowerArmR", "ItemAnchor", "UpperArmL", "LowerArmL"]
    elements = {n: {"rotationX": round(float(v[3 * i]), 2), "rotationY": round(float(v[3 * i + 1]), 2), "rotationZ": round(float(v[3 * i + 2]), 2)}
                for i, n in enumerate(names)}
    anim = {"name": f"{CODE} ({H.get('version', '1.0.22')}, solved by tools/preview/solvehold.py {CODE})", "code": CODE, "quantityframes": 30,
            "onActivityStopped": "EaseOut", "onAnimationEnd": "Repeat", "keyframes": [{"frame": 0, "elements": elements}]}
    with open(os.path.join(ROOT, "tools", "anims", CODE + ".json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(anim, f, indent=1)
        f.write("\n")
    # Preview: body, arms coloured, the item tan; side, front and top.
    col = {"ArmR": (90, 150, 220), "ArmL": (90, 200, 120), "Head": (230, 200, 160)}
    polys = [(m, size, next((c for k, c in col.items() if k in name), (200, 190, 180))) for m, size, name in out]
    ib = []
    boxes(shape["elements"], im, {}, ib, {}, lambda e, tex: (190, 150, 90))
    polys += ib
    from PIL import Image
    tiles = []
    for view in ("side", "back", "top"):  # "back" looks at the face (forward is -X)
        p = os.path.join(ROOT, "build", f"{CODE}-{view}.png")
        render(polys, view, p, scale=130, W=520, H=620, center=(0.5, 1.15, 0.5))
        tiles.append(Image.open(p))
    sheet = Image.new("RGB", (sum(t.width for t in tiles), max(t.height for t in tiles)), (255, 255, 255))
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0))
        x += t.width
    os.makedirs(os.path.join(ROOT, "previews"), exist_ok=True)
    sheet.save(os.path.join(ROOT, "previews", f"{CODE}-{H.get('version', '1.0.22')}.png"))
    print(json.dumps(elements))


if __name__ == "__main__":
    main()
