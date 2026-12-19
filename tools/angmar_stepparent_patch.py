"""Writes tools/patches/<domain>-stepparent.json: JSON patches that quiet the step parent warnings of a To Rule Them All
armor mod's shapes. The patches apply only when that mod is installed.

0.0.114, Angmar: drops the empty "stepParentName" from parts of the armor shapes. The game looks for a parent named ""
for each such part, logs "Step parented shape ... requires step parent element with name , ... Will not be visible", and
leaves the part where it is (so it shows anyway): about 900 warnings a session (client log 2026-11-11).

1.0.49, Rhun: removes the top-level elements of the armor shapes that have no step parent at all (the transparent
#seraph reference body "root"/"LowerTorso" and empty arm/anchor markers left from the editor). The game skips each one
with "did not define a step parent element ... Will not be visible" (Shape.StepParentShape); the helmet piece itself
(stepParentName "Head") attaches either way.

    python tools/angmar_stepparent_patch.py <mod zip>    e.g. %APPDATA%/VintagestoryData/Mods/angmar0.2.0.zip
"""
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jsonfmt import dumps  # noqa: E402

PATCHES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patches")


def lenient(text):
    text = re.sub(r'(?m)(?<!:)//.*$', "", text)
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", text))


def empty_parents(elements, path):
    for i, e in enumerate(elements or []):
        here = f"{path}/{i}"
        if e.get("stepParentName") == "":
            yield here + "/stepParentName"
        yield from empty_parents(e.get("children"), here + "/children")


def parentless(elements):
    """Top-level elements without a step parent, last first so each removal leaves the earlier indexes valid."""
    for i in reversed(range(len(elements or []))):
        if "stepParentName" not in elements[i]:
            yield f"/elements/{i}"


def main():
    patches = []
    with zipfile.ZipFile(sys.argv[1]) as z:
        modid = re.search(r'"modid"\s*:\s*"([^"]+)"', z.read("modinfo.json").decode("utf-8-sig"), re.I).group(1)
        domain = None
        for name in sorted(z.namelist()):
            m = re.match(r"assets/([^/]+)/shapes/(.+\.json)$", name)
            if not m:
                continue
            domain = m.group(1)
            shape = lenient(z.read(name).decode("utf-8-sig"))
            ops = [("remove", p) for p in empty_parents(shape.get("elements"), "/elements")]
            if "/armor/" in m.group(2):
                ops += [("remove", p) for p in parentless(shape.get("elements"))]
            for op, p in ops:
                patches.append({"op": op, "path": p, "file": f"{domain}:shapes/{m.group(2)}", "dependsOn": [{"modid": modid}]})
    assert patches, "no step parent problems found"
    out = os.path.join(PATCHES, f"{domain}-stepparent.json")
    os.makedirs(PATCHES, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(dumps(patches))
    print(len(patches), "patches in", len({p["file"] for p in patches}), "shapes ->", out)


if __name__ == "__main__":
    main()
