"""Held weapon check (2026-11-30, owner: "do a check for all held weapon positions for all units"): renders every
weapon and shield an NPC type can hold, on the body shape its race uses, the way the game places it (the item's
tpHandTransform, or tpOffHandTransform for the left hand, on the body's RightHand/LeftHand attachment point), in the
NPC's idle stance and at its attack, side and front. One sheet per body shape; each row names the item and the units
that carry it. The hand's attachment point is circled in red.

    python tools/preview/weaponcheck.py <out folder>     (after python tools/build.py; needs json5: pip install --user json5)

Reads build/gen (our NPC types and weapon items), build/lrc (LRC's bodies, with our animations patched in) and the
game's own items under %APPDATA%/Vintagestory/assets.

Known limit (checked in game 2026-11-30 with /recruits weaponlineup): vanilla axes and clubs (game:axe-*, game:club-*)
render detached from the hand here, but sit in the hand in game, so this script's handling of their transforms is off;
our own items, vanilla blades, spears, bows and shields match the game. Trust the in-game lineup over this sheet.
"""
import fnmatch
import itertools
import json
import os
import re
import sys
from collections import defaultdict

import json5
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vsrender import boxes, anim_pose, render, T, S, RXYZ, D  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEN = os.path.join(ROOT, "build", "gen", "assets", "lotrnpcs")
LRC = os.path.join(ROOT, "build", "lrc", "assets", "lrc")
GAME = os.path.join(os.environ["APPDATA"], "Vintagestory", "assets")
TILE_W, TILE_H = 260, 300


def load(path):
    return json5.load(open(path, encoding="utf-8-sig"))


def model_shapes():
    """Model code (lrc:freepeople, lotrnpcs:uruk) -> body shape name (seraph-faceless, ...)."""
    out = {}
    for domain, folder in (("lrc", os.path.join(LRC, "config", "customplayermodels")), ("lotrnpcs", os.path.join(GEN, "config", "customplayermodels"))):
        for name in os.listdir(folder):
            for key, m in load(os.path.join(folder, name)).items():
                out[f"{domain}:{key}"] = m["ShapePath"].split("/")[-1]
    return out


def body(shape_name):
    """LRC's body with our animations added (patches/lrc-body-animations.json, as the game does)."""
    b = load(os.path.join(LRC, "shapes", "entity", "humanoid", shape_name + ".json"))
    for op in load(os.path.join(GEN, "patches", "lrc-body-animations.json")):
        if op.get("file", "").endswith(f"/{shape_name}.json") and op.get("op") == "add" and op.get("path") == "/animations/-":
            b["animations"].append(op["value"])
    return b


def by_type(item, key, code):
    """item[key], or the first item[key + 'ByType'] entry whose pattern matches code (the game's order)."""
    if key in item:
        return item[key]
    for pattern, value in (item.get(key + "ByType") or {}).items():
        pattern = pattern.split(":")[-1]
        # "@..." keys are regular expressions over the whole code, others * wildcards.
        if (re.fullmatch(pattern[1:], code) if pattern.startswith("@") else fnmatch.fnmatchcase(code, pattern)):
            return value
    return None


def fill(text, states):
    for k, v in states.items():
        text = text.replace("{" + k + "}", v)
    return text


VANILLA_ITEMS = None


def vanilla_item(code):
    """game:blade-falx-iron -> (shape json path, tpHandTransform, tpOffHandTransform)."""
    global VANILLA_ITEMS
    if VANILLA_ITEMS is None:
        VANILLA_ITEMS = []
        for root, _, files in os.walk(os.path.join(GAME, "survival", "itemtypes")):
            for f in files:
                if f.endswith(".json"):
                    try:
                        VANILLA_ITEMS.append(load(os.path.join(root, f)))
                    except Exception:
                        pass
    short = code.split(":", 1)[1]
    for item in VANILLA_ITEMS:
        groups = [g for g in item.get("variantgroups") or [] if "states" in g]
        for combo in itertools.product(*[g["states"] for g in groups]):
            if "-".join([item["code"], *combo]) == short:
                states = {g["code"]: s for g, s in zip(groups, combo)}
                shape = by_type(item, "shape", short)
                base = fill(shape["base"], states)
                path = os.path.join(GAME, "survival", "shapes", *base.split(":")[-1].split("/")) + ".json"
                return path, by_type(item, "tpHandTransform", short), by_type(item, "tpOffHandTransform", short)
    raise KeyError(code)


def own_item(code):
    item = load(os.path.join(GEN, "itemtypes", code.split(":", 1)[1] + ".json"))
    base = item["shape"]["base"].split(":", 1)[1]
    return os.path.join(GEN, "shapes", *base.split("/")) + ".json", item.get("tpHandTransform"), item.get("tpOffHandTransform")


def item_boxes(shape, apm, ap, tf, color):
    """The item's boxes on an attachment point, as heldpreview.py (and the game's held-item renderer) place them."""
    o = tf.get("origin", {"x": 0, "y": 0, "z": 0}); o = (o.get("x", 0), o.get("y", 0), o.get("z", 0))
    tr = {"x": 0, "y": 0, "z": 0, **(tf.get("translation") or {})}; rot = tf.get("rotation") or {}
    sc = tf.get("scale", 1); sc = sc if isinstance(sc, (int, float)) else sc.get("x", 1)
    im = (apm @ T(*o) @ S(sc, sc, sc) @ T(float(ap["posX"]) / 16 + tr["x"], float(ap["posY"]) / 16 + tr["y"], float(ap["posZ"]) / 16 + tr["z"])
          @ RXYZ((float(ap["rotationX"]) + rot.get("x", 0)) * D, (float(ap["rotationY"]) + rot.get("y", 0)) * D, (float(ap["rotationZ"]) + rot.get("z", 0)) * D)
          @ T(-o[0], -o[1], -o[2]))
    res = []
    boxes(shape["elements"], im, {}, res, {}, lambda e, t: color)
    return res


def body_color(e, tex):
    n = e["name"]
    if "ArmR" in n or "HandR" in n: return (90, 150, 220)
    if "ArmL" in n or "HandL" in n: return (90, 200, 120)
    if "Head" in n: return (230, 200, 160)
    return (200, 190, 180)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out_dir, exist_ok=True)
    shapes_of = model_shapes()
    # (body shape, hand, item) -> {units}, and the attack animation each weapon uses on each unit.
    rows = defaultdict(set)
    attack = {}
    for f in sorted(os.listdir(os.path.join(GEN, "entities"))):
        if not f.endswith(".json"):
            continue
        e = load(os.path.join(GEN, "entities", f))
        if e.get("attributes", {}).get("inCreativeInventory") is False:
            continue
        cb = e["client"]["behaviors"]
        held = next((b for b in cb if b.get("code") == "lotrnpcs:heldweapon"), None)
        if not held:
            continue
        preset = next(b for b in cb if b.get("code") == "lotrnpcs:presetskinmodel")
        anims = {a["code"]: a.get("animation") for a in e["client"]["animations"]}
        unit = e["code"].removeprefix("test-")
        for model in set(preset.get("skinModels") or [preset["skinModel"]]):
            shape = shapes_of[model]
            for w in held.get("weapons", []):
                rows[(shape, "RightHand", w["item"])].add(unit)
                attack[(shape, w["item"])] = anims.get(w.get("attackAnimation"))
            for s in held.get("shields", []):
                rows[(shape, "LeftHand", s)].add(unit)

    for shape_name in sorted({k[0] for k in rows}):
        b = body(shape_name)
        by = {a["code"]: a for a in b["animations"]}
        keys = sorted(k for k in rows if k[0] == shape_name)
        sheet = Image.new("RGB", (TILE_W * 4, (TILE_H + 34) * len(keys)), (255, 255, 255))
        for r, key in enumerate(keys):
            _, hand, code = key
            shape_path, tp, off = (own_item if code.startswith("lotrnpcs:") else vanilla_item)(code)
            tf = (off or tp) if hand == "LeftHand" else tp
            item_shape = load(shape_path)
            anim = attack.get((shape_name, code)) if hand == "RightHand" else None
            poses = [("idle1", 0)] + ([(anim, None)] if anim and anim in by else [("walk", 8)])
            col = 0
            for pose, frame in poses:
                a = by.get(pose)
                fr = frame if frame is not None else (a.get("quantityframes", 30) * 0.45 if a else 0)
                bx, aps = [], {}
                boxes(b["elements"], np.eye(4), anim_pose(a, fr) if a else {}, bx, aps, body_color)
                apm, ap = aps[hand]
                bx += item_boxes(item_shape, apm, ap, tf or {}, (150, 110, 70) if hand == "RightHand" else (205, 175, 120))
                mark = (apm @ np.array([float(ap["posX"]) / 16, float(ap["posY"]) / 16, float(ap["posZ"]) / 16, 1]))[:3]
                for view in ("side", "front"):
                    tmp = os.path.join(out_dir, "_tile.png")
                    render(bx, view, tmp, scale=100, W=TILE_W, H=TILE_H, center=(0.5, 1.0, 0.5), marks=[mark], zbuffer=True)
                    im = Image.open(tmp).convert("RGB")
                    ImageDraw.Draw(im).text((6, TILE_H - 16), f"{pose}", fill=(0, 0, 0))
                    sheet.paste(im, (col * TILE_W, r * (TILE_H + 34) + 34))
                    col += 1
            units = sorted(rows[key])
            label = f"{code.split(':')[1]}  ({'left hand' if hand == 'LeftHand' else 'right hand'})  {len(units)} units: {', '.join(units)}"
            d = ImageDraw.Draw(sheet)
            d.text((6, r * (TILE_H + 34) + 4), label[:150], fill=(0, 0, 0))
            d.text((6, r * (TILE_H + 34) + 18), label[150:300], fill=(0, 0, 0))
            d.line([(0, r * (TILE_H + 34)), (sheet.width, r * (TILE_H + 34))], fill=(120, 120, 120))
        if os.path.exists(os.path.join(out_dir, "_tile.png")):
            os.remove(os.path.join(out_dir, "_tile.png"))
        path = os.path.join(out_dir, f"weapons-{shape_name}.png")
        sheet.save(path, optimize=True)
        print(path, len(keys), "items")


if __name__ == "__main__":
    main()
