"""Lists the installed Vintage Story mods that have a newer release on the mod database (mods.vintagestory.at) for
your game version. Reads each mod's modinfo.json from the Mods folder, asks the mod database's public API about its
mod id, and prints the newer ones with their download link. Nothing is downloaded or installed unless you pass
--download.

    python tools/modupdates.py                     # check %APPDATA%/VintagestoryData/Mods for game 1.22.7
    python tools/modupdates.py --all               # also list the mods that are up to date or not on the database
    python tools/modupdates.py --game 1.22.8       # another game version
    python tools/modupdates.py --download DIR      # save the newer files into DIR (you install them yourself)

Only releases tagged for the game version count. Mods without a modinfo.json (some code-only mods) are listed as
unknown with --all.
"""
import argparse
import json
import os
import re
import sys
import urllib.request
import zipfile

API = "https://mods.vintagestory.at/api/mod/"
AGENT = {"User-Agent": "mod-update-check"}


def loose_json(text):
    """modinfo.json files often have comments and trailing commas."""
    text = text.lstrip("﻿")
    text = re.sub(r"(?m)^\s*//.*$", "", text)
    text = re.sub(r",(\s*[}\]])", r"\1", text)
    return json.loads(text)


def modinfo(path):
    """(modid, version) of a mod zip or folder, or None."""
    try:
        if os.path.isdir(path):
            with open(os.path.join(path, "modinfo.json"), encoding="utf-8") as f:
                info = loose_json(f.read())
        elif path.lower().endswith(".zip"):
            with zipfile.ZipFile(path) as z:
                name = next((n for n in z.namelist() if n.lower() == "modinfo.json"), None)
                if name is None:
                    return None
                info = loose_json(z.read(name).decode("utf-8"))
        else:
            return None
    except (OSError, ValueError, zipfile.BadZipFile, StopIteration):
        return None
    lower = {k.lower(): v for k, v in info.items()}
    modid = lower.get("modid") or re.sub(r"[^a-z0-9]", "", str(lower.get("name", "")).lower())
    return (modid, str(lower.get("version", "0")))


def version_key(v):
    """Orders "1.2.3" after "1.2.3-rc.4" and "1.2.10" after "1.2.9"."""
    main, _, pre = str(v).lstrip("vV").partition("-")
    nums = [int(x) if x.isdigit() else 0 for x in re.split(r"[.]", main)]
    nums += [0] * (4 - len(nums))
    pre_key = (1,) if not pre else (0,) + tuple(int(x) if x.isdigit() else 0 for x in re.findall(r"\d+", pre))
    return tuple(nums[:4]) + pre_key


def latest_release(modid, game):
    """The newest release of a mod tagged for the game version: (version, filename, url), or None."""
    req = urllib.request.Request(API + modid, headers=AGENT)
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    if str(data.get("statuscode")) != "200":
        return None
    # Authors often tag only the game versions they tried (1.22.0 to 1.22.5, say); any stable tag of the same
    # major.minor counts, as such releases run on later patch versions too.
    series = ".".join(game.split(".")[:2]) + "."
    releases = [r for r in data.get("mod", {}).get("releases", [])
                if any(t == game or (t.startswith(series) and "-" not in t) for t in (r.get("tags") or []))]
    if not releases:
        return None
    best = max(releases, key=lambda r: version_key(r.get("modversion", "0")))
    return best.get("modversion"), best.get("filename"), best.get("mainfile")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--mods", default=os.path.join(os.environ.get("APPDATA", ""), "VintagestoryData", "Mods"))
    ap.add_argument("--game", default="1.22.7")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--download", metavar="DIR")
    args = ap.parse_args()

    newer, rest, seen = [], [], {}
    for entry in sorted(os.listdir(args.mods)):
        info = modinfo(os.path.join(args.mods, entry))
        if info is None:
            rest.append((entry, "?", "unknown (no modinfo.json)"))
            continue
        modid, have = info
        seen.setdefault(modid, []).append(entry)
        try:
            found = latest_release(modid, args.game)
        except OSError as e:
            rest.append((entry, have, f"could not ask the database ({e.__class__.__name__})"))
            continue
        if found is None:
            rest.append((entry, have, f"no release for {args.game} on the database"))
        elif version_key(found[0]) > version_key(have):
            newer.append((entry, modid, have, *found))
        else:
            rest.append((entry, have, "up to date"))

    for modid, entries in seen.items():
        if len(entries) > 1:
            print(f"Installed more than once (keep one): {modid}: {', '.join(entries)}")
    print(f"Mods with a newer release for game {args.game}: {len(newer)}")
    for entry, modid, have, ver, filename, url in newer:
        print(f"  {modid}: {have} -> {ver}   ({entry})\n      {url}")
    if args.all:
        print("\nOthers:")
        for entry, have, note in rest:
            print(f"  {entry} ({have}): {note}")
    if args.download and newer:
        os.makedirs(args.download, exist_ok=True)
        for entry, modid, have, ver, filename, url in newer:
            target = os.path.join(args.download, filename)
            req = urllib.request.Request(url, headers=AGENT)
            with urllib.request.urlopen(req, timeout=60) as r, open(target, "wb") as f:
                f.write(r.read())
            print(f"saved {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
