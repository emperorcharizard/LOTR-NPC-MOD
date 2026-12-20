"""Generates the test NPC mod assets into the folder given as argv[1].

Run lrc_models.py into the same folder for the orc models and the patch with our animations on LOTR Races and
Classes' bodies (a required mod since 1.0.4).
"""
import copy
import json
import math
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jsonfmt import dumps, loads  # noqa: E402  (readable, patchable JSON with blank lines between big sections)

out = sys.argv[1]
A = os.path.join(out, "assets", "lotrnpcs")


def write(rel, data):
    path = os.path.join(A, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(dumps(data))


ANIMS = [
    {"code": "walk", "animation": "walk", "blendMode": "Average", "mulWithWalkSpeed": True, "animationSpeed": 1.1,
     "triggeredBy": {"onControls": ["Move"], "matchExact": True}},
    {"code": "idle", "animation": "idle1", "blendMode": "Average",
     "triggeredBy": {"onControls": ["Idle"], "matchExact": True, "defaultAnim": True}},
    {"code": "sprint", "animation": "sprint", "animationSpeed": 0.6, "mulWithWalkSpeed": True, "blendMode": "Average",
     "triggeredBy": {"onControls": ["Move", "SprintMode"], "matchExact": True}},
    {"code": "swim", "animation": "swim", "blendMode": "Average",
     "triggeredBy": {"onControls": ["Move", "Swim"], "matchExact": True}},
    {"code": "swimidle", "animation": "swimidle", "blendMode": "Average",
     "triggeredBy": {"onControls": ["Idle", "Swim"], "matchExact": True}},
    {"code": "land", "animation": "land", "blendMode": "Average", "triggeredBy": {"onControls": ["Fall"]}},
    {"code": "die", "animation": "die", "blendMode": "Average", "animationSpeed": 1.5,
     "triggeredBy": {"onControls": ["Dead"]}},
    {"code": "jump", "animation": "newjump", "blendMode": "Average",
     "triggeredBy": {"onControls": ["Idle", "Jump"], "matchExact": True}},
    {"code": "hurt", "animation": "hurt", "blendMode": "Average"},
    # 0.0.137: stepping back while facing an enemy (FactionMember.cs Face), weighted over the controls' walk.
    {"code": "lotrnpcs-walkback", "animation": "walkback", "blendMode": "Average", "weight": 10, "animationSpeed": 1.1},
    # 1.0.35: sitting by a campfire (Camp.cs), the game's floor sit.
    {"code": "lotrnpcs-campsit", "animation": "sitflooridle", "blendMode": "Average", "weight": 10},
    {"code": "hit", "animation": "hit", "blendMode": "Add",
     "elementWeight": {"UpperArmR": 4, "LowerArmR": 4, "UpperArmL": 4, "LowerArmL": 4},
     "elementBlendMode": {"UpperArmR": "AddAverage", "LowerArmR": "AddAverage", "UpperArmL": "AddAverage", "LowerArmL": "AddAverage"}},
]

# When a melee hit lands, in ms after the attack starts. The unarmed punch and the archers' shove strike at this moment.
DAMAGE_AT_MS = 400
# 0.0.99 (owner, 2026-11-08: "Review the animations and try to improve them"; chose "Swing sync + weapon wind-ups"):
# until 0.0.98 every weapon struck at DAMAGE_AT_MS, so the game's swings were sped up or slowed down to fit (axehit
# 1.9x, hammerhit 1.4x, knifestab and spearhit 0.8x). Now each swing strikes when it naturally would, close to its own
# speed: light thrusts first, heavy chops last. Only the first blow of a fight comes later; the time between blows
# (attack plus cooldown) is unchanged, so damage per second stays the same. A swing not listed keeps DAMAGE_AT_MS.
# 0.0.140 (owner, 2026-11-14, card "Same blow time for every weapon", after Gondor beat Mordor in 3 of 3 equal-stat
# 9 v 9s: same swing rate, but the orcs' axes/hammers/poleaxes struck about 100 ms later than Gondor's spears): every
# melee weapon strikes at DAMAGE_AT_MS again. Each swing keeps its own animation, played faster or slower so its impact
# frame lands at DAMAGE_AT_MS. The 0.0.99 wind-ups were knifestab/spearhit 350, falx 420, poleaxechop 500, hammerhit 550,
# axehit 600.
HIT_MS = {}


def hit_ms(w):
    return HIT_MS.get(w["attack"], DAMAGE_AT_MS)

AI_TASKS = [
    # Our melee task: always hits a player's chest under Combat Overhaul (user: no head shots).
    # 0.0.45 (user, 2026-11-03: "increase how often they attack by .25 s"): the cooldown after each swing is 250 ms
    # shorter, 1950 to 2350 ms (was 2200 to 2600), so one swing every 2.85 to 3.25 s (was 3.1 to 3.5 s). 0.0.108 (owner,
    # 2026-11-09: "increase attack frequency up a tick or two"): 0.25 s shorter again, 1700 to 2100 ms, one swing every 2.6 to 3.0 s.
    {"code": "lotrnpcs:meleeattack", "entityCodes": ["player"], "priority": 3, "slot": 1, "damage": 3, "damageTier": 1,
     "mincooldown": 1700, "maxcooldown": 2100, "attackDurationMs": 900, "damagePlayerAtMs": DAMAGE_AT_MS,
     "animation": "hit", "animationSpeed": 1},
    # Our seek task: vanilla seek, but targets are chosen by faction (FactionSeek.cs): non-friendly players for
    # aggressive factions, enemy factions' NPCs, monsters, and anyone who attacked the faction or its allies.
    # 0.0.94 (owner: "for units that are being damaged but cannot reach their attacker, have them flee and hide behind
    # cover"; recruits too): above seek, shooting and following (Hiding.cs).
    {"code": "lotrnpcs:hide", "priority": 2.8, "movespeed": 0.04, "searchRadius": 16, "stayMs": 10000,
     "animation": "sprint", "animationSpeed": 0.45},
    {"code": "lotrnpcs:seekentity", "entityCodes": ["player"], "priority": 2.5, "movespeed": 0.03, "seekingRange": 24, "searchWaitMs": 1000,
     "animation": "sprint", "animationSpeed": 0.45},
    # Recruits (0.0.37): follow the owner or go back to the spot they hold. Below seek, so fights come first.
    # Recruits never wander (EntityBehaviorHireable blocks it). 0.0.38 (user: "they move at a walking speed"): a
    # little faster than a walking player, and running a little faster than a sprinting one whenever more than 6
    # blocks behind, back to walking within 3.
    {"code": "lotrnpcs:followowner", "priority": 2.0, "walkSpeed": 0.027, "runSpeed": 0.055, "runAnimationSpeed": 0.75,
     "followDistance": 4, "holdDistance": 2},
    # 0.0.112: wild groups from a zone with patrol points walk them (ZonePatrol.cs); above wander, below everything else.
    {"code": "lotrnpcs:zonepatrol", "priority": 1.5, "movespeed": 0.02, "animation": "walk"},
    # 1.0.35: idle wild NPCs sit or stand around a firepit within 16 blocks (Camp.cs).
    # 1.0.40: a wild NPC beyond JoinFightRange of where most of its spawn group is walks back to them (Regroup.cs).
    {"code": "lotrnpcs:regroup", "priority": 1.3, "movespeed": 0.02, "animation": "walk"},
    {"code": "lotrnpcs:camp", "priority": 1.2, "movespeed": 0.015, "animation": "walk"},
    {"code": "wander", "priority": 1.0, "movespeed": 0.012, "animation": "walk", "wanderChance": 0.02},
    {"code": "lookaround", "priority": 0.5},
]

# Vanilla body as the base shape: Player Model Lib swaps in the race model at render time.
FA_BODY = "game:entity/humanoid/seraph-faceless"
# 0.0.77: NPCs use LOTR Races and Classes' body with our shape animations poleaxechop and poleaxehold added (a patch
# written by lrc_models.py since 1.0.4; a copy of the body until then). The server builds an NPC's animations from its
# type's base shape, never from the Player Model Lib race model, so with the game's body it refused both ("attempted
# to play an animation code which its shape does not have", owner's 0.0.76 server-debug.log) and the poleaxe and
# battleaxe hung at the side, one-handed.
NPC_BODY = "lrc:entity/humanoid/seraph-faceless"
FA_BASE_TEXTURE = "game:entity/humanoid/seraph-naked-hairless"


# Weapons (0.0.45, user, 2026-11-03): Mordor orcs carry one of the user's five test models, picked at random per orc
# and kept for life, with an attack animation to match. They're only for looks ("do not affect damage tier"): the
# client draws the weapon in the hand and the server never sees it (Weapons.cs).
# The user's models are kept unchanged in tools/weapons. Most of their textures name files that exist neither in vanilla
# nor in the installed faction mods. The user sent their own copies of those (0.0.46), kept unchanged in
# tools/weapons/textures at the path the models name: each is bundled as lotrnpcs:item/orcweapon/<that path>.
# WEAPON_TEXTURES swaps the rest for a vanilla texture of the same kind that other mods in the server's modpack use.
# Keys are compared in lowercase.
WEAPON_TEXTURES = {
    # The dagger's cord wraps and knot: the user's textures don't include "plain".
    "game:plain": "game:block/cloth/burlap/string",
}
# Textures the models name that are fine as they are.
WEAPON_TEXTURES_OK = {"game:block/metal/ingot/iron", "game:block/metal/tarnished/rusty-iron", "game:item/tool/handle",
                      "game:block/leather/plain", "game:block/cloth/burlap/string", "game:item/resource/hide/pelt"}
# How each weapon sits in the hand and swings. The models lie along +X like vanilla tools, centred on z = 8.
# grip: the point the hand closes on, in model units (x along the weapon, y across it).
# rotation: turns the weapon in the hand. Scimitar: tipped 20 degrees down, the way vanilla holds its falx. Axe and
# poleaxe: rolled over so the blade leads the swing (and faces forward in the poleaxe's guard pose). Dagger: rolled over
# too (0.0.46, user: "this sword is upside down" in game; 0.0.47's reverse grip was undone, user: "as of .46 the
# dagger is faced correctly").
# attack: the vanilla body animation swung with it, and impact the frame where the blow lands, so the animation speed
# can put that frame at DAMAGE_AT_MS. The poleaxe's poleaxechop (0.0.68) is our own two-handed chop, added to the body by
# lrc_models.py (bundle_lrc.py before 1.0.4) from tools/anims (it used vanilla's spear thrust until then). hold: an animation held between attacks (the poleaxe, about 2.3 blocks long in
# hand, is held slanted across the body in both clasped hands with vanilla's holdbothhands; 0.0.45's
# holdbothhandslarge spread the hands so the left one missed the shaft, user 2026-11-03 screenshot). Checked offline against vanilla's falx with the body's own skeleton.
WEAPON_SCALE = 0.6
# 0.0.65 (user, 2026-11-04: "These are all the Mordor orc replacement weapons and their textures."): the owner's new
# models, kept unchanged in tools/weapons under their own names, each painted with one texture of its own
# (tools/weapons/atlas, bundled as lotrnpcs:item/orcweapon/atlas/<weapon>). orc_dagger.json is the old dagger
# reshaped (same size and handle), so it keeps its grip and its roll; morc_knife_.json is new, a curved knife with a
# loop handle, held at the loop's middle and rolled over like the dagger. Grips are the middle of each model's
# handle wrap (checked offline with the body, previews/weapons-0.0.65.png). Was: scimitar (2.0, 0.75), axe
# (1.9, 0.75), hammer (1.1, 0.75), poleaxe (4.0, 0.75) on the 0.0.45 models.
# 0.0.76 (user, 2026-11-04: "have the right arm higher on the poleaxe while holding it"): between swings the poleaxe is
# held with poleaxehold (tools/anims, patched into LRC's bodies by lrc_models.py), the game's holdbothhands with the right arm re-solved so
# the right hand sits 0.25 blocks further up the shaft, same shaft line and angle (solved offline, error 0.03 px). The
# grip moves the same distance up the shaft (0.25 blocks / 0.6 scale = 6.67 px from 2.6), so the poleaxe itself stays
# where it was and the left hand, unchanged, now holds it below the right. In the chop the poleaxe slides 0.25 blocks
# down its own line, so both hands stay on the shaft. previews/poleaxe-hold-0.0.76.png.
POLEAXE_GRIP_X = round(2.6 + 0.25 * 16 / WEAPON_SCALE, 2)
# 0.0.96 (owner, 2026-11-07, screenshot of a dwarf with the warhammer standing far above its head: "Fix the way the
# poleaxes are held, this great hammer isnt held correctly"; chose "On the shoulder"): poleaxehold is now a shoulder
# carry. The right hand holds the shaft in front of the shoulder, elbow down by the ribs, and the shaft rests on top of
# the right shoulder, rising 28 degrees toward the back with the head behind. Solved offline for the human and dwarf
# bodies together (shaft within 0.4 px of the shoulder top on both, nothing through the head or torso;
# previews/shoulder-carry-0.0.96.png). Only the right arm and the item are held, so the left arm swings while walking.
# The poleaxe, the dwarven battleaxe and the warhammer use it; the chop starts from it. The captain's sword keeps the
# 0.0.76 two-handed guard, now named greatswordhold (owner flagged only the poleaxe-type weapons).
CARRY = {"holdElements": ["UpperArmR", "LowerArmR", "ItemAnchor"]}
WEAPONS = {
    "scimitar": {"model": "morc_scimitar.json", "atlas": "Morc Scimitar Texture.png", "name": "Orc scimitar",
                 "grip": (2.75, 0.75), "rotation": {"x": 180, "z": 20}, "attack": "falx", "impact": 12.5},
    "axe": {"model": "Morc Short Axe.json", "atlas": "Morc Short Axe Texture.png", "name": "Orc axe",
            "grip": (2.4, 0.75), "rotation": {"x": 180}, "attack": "axehit", "impact": 22.5},
    "hammer": {"model": "hammer_1.json", "atlas": "MORC Hammer 1 Texture.png", "name": "Orc hammer",
               "grip": (1.5, 0.75), "rotation": {}, "attack": "hammerhit", "impact": 17},
    "dagger": {"model": "orc_dagger.json", "atlas": "Orc Shortsword Texture.png", "name": "Orc dagger",
               "grip": (2.6, 0.95), "rotation": {"x": 180}, "attack": "knifestab", "impact": 10},
    "knife": {"model": "morc_knife_.json", "atlas": "Morc Knife.png", "name": "Orc knife",
              "grip": (2.5, 0.75), "rotation": {}, "attack": "knifestab", "impact": 10},
    "poleaxe": {"model": "poleaxe_1_reference.json", "atlas": "Poleaxe 1 Texture.png", "name": "Orc poleaxe",
                "grip": (POLEAXE_GRIP_X, 0.75), "rotation": {"x": 180}, "attack": "poleaxechop", "impact": 14, "hold": "poleaxehold",
                "twoHanded": True} | CARRY,
}
# The Misty Mountains orcs' weapons (0.0.75, user, 2026-11-04: yes to "give the Moria bow, sword and spear to the
# Misty Mountains orcs"; "moria = misty mountains"). The owner's models, packed against one texture each. Melee ranks
# pick one at random and keep their shield (neither takes both hands).
# Sword: lies along +X like the others, straight edge on -Y with the spurs on the back (+Y), so it needs no roll: the
# edge then leads the swing on the same side as the scimitar's (checked offline against the scimitar, which the owner
# confirmed in game in 0.0.66). Grip at the middle of the grip sleeve. Swung like the scimitar (falx).
# Spear: 60 px long (about 2.3 blocks in hand), head on +X. Held a little behind its middle (x -4) on the shaft's axis,
# level at the side, and thrust with the game's spearhit (impact frame 10, as the poleaxe had until 0.0.68). Between
# thrusts the right arm holds the game's spearidle pose (the arm at rest) so the walk's arm swing doesn't drive the butt
# into the ground (checked offline, walk frame 10). Only the right arm is held, so the shield arm moves as before.
# (1.0.47: held upright with elfswordhold instead, below.)
MM_WEAPONS = {
    "mmsword": {"model": "misty_mountain_orc_sword.json", "atlas": "Moria Orc Sword Texture.png", "name": "Orc sword",
                "grip": (3.6, 0.9), "rotation": {}, "attack": "falx", "impact": 12.5},
    # 1.0.22 (owner, 2026-12-02: the Misty Mountains spear "is small in comparison to all the others"): 1.2x, 2.7
    # blocks held (was 2.25; Haradrim 2.35, Rohirric 2.44, Numenorean 2.9). Same grip point on the model.
    # 1.0.47 (LOTR Art, owner approved: carried level at the hip, wanted sloped or upright): held upright between
    # thrusts with the elven longsword's elfswordhold on the right arm only (no new animation): shaft 87 degrees up
    # before the right chest, hand at 1.16. Grip 2.5 units nearer the butt (-4 -> -6.5) so the butt stays off the
    # ground in every walk and sprint frame (0.01 at the lowest; at -4 it went 0.09 into it). Nothing enters the body.
    "mmspear": {"model": "moria_spear.json", "atlas": "Moria Spear Texture.png", "name": "Orc spear",
                "grip": (-6.5, 0.75), "rotation": {}, "attack": "spearhit", "impact": 10, "hold": "elfswordhold",
                "holdElements": ["UpperArmR", "LowerArmR", "ItemAnchor"], "scale": round(WEAPON_SCALE * 1.2, 3)},
}
# 0.0.76 (user, 2026-11-04): the owner's Blockbench models, converted by tools/bbmodel_to_vs.py (originals in
# tools/weapons/source). grip is (x, y, z) on the haft's axis, measured on the converted model; rotation turns the model
# so it lies like the others (along +X, flat in X/Y, its edge or blade where the Mordor equivalent has it).
# Elven spear (elves): 87 px, so scaled to the Moria spear's length in hand (60 px at 0.6); its blade is wide in Z, so
# rolled 90 degrees into Y like the Moria spear's; held 43% up from the butt like the Moria spear; thrust.
# Dwarves: walking axe (blade toward -Z: rolled -90 so it ends where the Mordor axe's blade is after its own roll; held
# 10 px behind the head like the Mordor axe; chop), battleaxe (two-handed, double-bladed, rolled 90; the poleaxe's chop
# and hold; held at the handle wrap), dagger (along +X already, double-edged; at 1.25 blocks it slashes like the
# scimitar), boar spear (no texture in the file: painted with the game's wood and iron by bbmodel_to_vs --untextured
# until the owner sends its PNG; thrust like the Moria spear, held 43% up).
SPEAR_HOLD = {"hold": "spearidle", "holdElements": ["UpperArmR", "LowerArmR", "ItemAnchor"]}
ELF_WEAPONS = {
    # 0.0.94 (owner, 2026-11-06: "the whole spear becomes 60, dont change the size of the blade or hilt of the model"):
    # tools/weapons/source/elven_spear_60.bbmodel, the owner's original with the plain shaft cut 26.9 units at the butt
    # (texture cropped, butt cap moved up, the rest untouched), converted at build time ("source"), at the normal
    # weapon scale: 60 units, 2.25 blocks like the Moria spear. Grip 43% up from the butt on the shaft axis.
    "elfspear": {"source": "elven_spear_60.bbmodel", "name": "Elven spear", "grip": (1.15, 0.0, 11.39),
                 "rotation": {"x": 90}, "attack": "spearhit", "impact": 10} | SPEAR_HOLD,
}
DWARF_WEAPONS = {
    # 0.0.77 (owner: "the walking axe is also upside down"): rolled +90 instead of -90, the blade on the other side.
    "dwaxe": {"model": "dwarven_walking_axe.json", "atlas": "dwarven_walking_axe.png", "name": "Dwarven axe",
              "grip": (-3.0, 3.97, 7.37), "rotation": {"x": 90}, "attack": "axehit", "impact": 22.5,
              # 0.0.94 (owner: "the walking axe by 20%, as well as the two handed axe 20%. and the dwarf spear by 10%").
              "scale": round(WEAPON_SCALE * 1.2, 3)},
    "dwbattleaxe": {"model": "dwarven_battleaxe.json", "atlas": "dwarven_battleaxe.png", "name": "Dwarven battleaxe",
                    "grip": (-13.0, 1.05, 8.05), "rotation": {"x": 90}, "attack": "poleaxechop", "impact": 14,
                    "hold": "poleaxehold", "twoHanded": True, "scale": round(WEAPON_SCALE * 1.2, 3)} | CARRY,
    "dwdagger": {"model": "dwarven_dagger.json", "atlas": "dwarven_dagger.png", "name": "Dwarven dagger",
                 "grip": (-6.0, 2.5, 8.1), "rotation": {}, "attack": "falx", "impact": 12.5,
                 # 0.0.94 (owner: "the dwarven sword needs to drop down to dagger size"): the Mordor knife's length,
                 # 20.3 of its 33 units (0.76 blocks, was 1.24).
                 "scale": round(WEAPON_SCALE * 20.3 / 33.0, 3)},
    # 0.0.77 (owner: "Flip the boar spear 180 degrees so the blade points toward the ground instead of directly up as
    # it is now") turned it end over end (z 180); 0.0.79 (owner: "the dwarven boar spear is now held backwards since the
    # blade is behind the body instead of in front"): point forward again, the blade turned over instead (x 180, a half
    # turn about the shaft), so the side of the head that stood up now hangs toward the ground.
    "dwspear": {"model": "dwarven_boar_spear.json", "name": "Dwarven boar spear", "grip": (-8.6, 0.0, 8.0),
                "rotation": {"x": 180}, "attack": "spearhit", "impact": 10, "scale": round(WEAPON_SCALE * 1.1, 3)} | SPEAR_HOLD,
    # 0.0.95 (owner, 2026-11-07: dwarven_warhammer_iron_varient.bbmodel and dwarven-shorthammer_iron.bbmodel; chose to
    # replace the war pick stand-in, warhammer two-handed and shorthammer one-handed): tools/weapons/source, converted at
    # build time, at the normal weapon scale (no size given). Both lie along +X with the head wide in Z, the flat face
    # toward -Z like the walking axe's blade, so rolled x 90 like the dwarf axes (the roll the owner confirmed for the
    # walking axe in 0.0.77). Warhammer: 56.2 units (2.1 blocks), pommel at x -43; the battleaxe's two-handed hold and
    # chop, right hand at x -28 (27% up from the butt, as the battleaxe and poleaxe are held), so the left hand, 0.25
    # blocks lower, is on the shaft above the pommel wrap. Shorthammer: 31.6 units (1.2 blocks), held near the end of
    # the handle (x 4, just above the pommel), swung like the war pick it replaces.
    "dwwarhammer": {"source": "dwarven_warhammer_iron.bbmodel", "name": "Dwarven warhammer", "grip": (-28.0, 2.05, 8.05),
                    "rotation": {"x": 90}, "attack": "poleaxechop", "impact": 14, "hold": "poleaxehold", "twoHanded": True} | CARRY,
    "dwshorthammer": {"source": "dwarven_shorthammer_iron.bbmodel", "name": "Dwarven shorthammer", "grip": (4.0, 1.05, 8.05),
                      "rotation": {"x": 90}, "attack": "hammerhit", "impact": 17},
}
# 0.0.112 (owner, 2026-11-09: the steel warhammer and shorthammer, "let the steel variants only be used by captains"):
# the same geometry as the iron ones (checked: same boxes), so the same holds; captains carry these instead of iron.
DWARF_WEAPONS |= {
    "dwwarhammersteel": dict(DWARF_WEAPONS["dwwarhammer"], source="dwarven_warhammer_steel.bbmodel", name="Dwarven steel warhammer"),
    "dwshorthammersteel": dict(DWARF_WEAPONS["dwshorthammer"], source="dwarven_shorthammer_steel.bbmodel", name="Dwarven steel shorthammer"),
}
# 0.0.112 (owner, 2026-11-09, sent with the steel hammers): one-handed swords and spears for Gondor, Rohan, the Black
# Numenoreans and elves, and the Easterling axe, each replacing its faction's game stand-in (owner chose "replace
# stand-ins"). Measured on the converted models (offline render and boxes):
# - The swords (Gondor iron and steel, Rohan, Black Numenorean steel, Morgul blade) lie along +X with the blade and
#   crossguard flat in X/Z, so rolled x 90 into X/Y like the Haradrim swords; straight and double-edged. Held at the
#   middle of the handle (x 0 to 5, y and z centred on 0 and 8). 38 to 45 units (1.4 to 1.7 blocks), normal scale.
# - The elven longsword's handle runs from x 1 to 17 and its curved blade from 18 to 38, so it is two-handed, held like
#   the Captain's sword: right hand by the guard (x 14.5), the left 0.25 blocks lower on the handle. Its convex (edge)
#   side is +Z, so x 90 puts the edge on -Y, where the Haradrim swords' edges lead after their own roll.
# - The spears lie along +X with the head wide in Y already (no roll), held 43% up from the butt like the Moria spear:
#   Numenorean 58 units, Rohan 65 units.
# - The Easterling axe is 68 units (2.6 blocks) with a spear tip and a hook, its blade toward +Y already (no roll): a
#   halberd, so two-handed with the battleaxe's hold and chop, both hands on the red wrap (x 20.8 to 27.6).
_SWORD = {"rotation": {"x": 90}, "attack": "falx", "impact": 12.5}
NEW_WEAPONS = {
    "gdsword": {"source": "gondor_iron_sword.bbmodel", "name": "Gondorian sword", "grip": (2.5, 0.0, 8.0)} | _SWORD,
    "gdsteelsword": {"source": "gondor_steel_sword.bbmodel", "name": "Gondorian steel sword", "grip": (2.5, 0.0, 8.0)} | _SWORD,
    "rhsword": {"source": "rohan_sword.bbmodel", "name": "Rohirric sword", "grip": (2.5, 0.0, 8.0)} | _SWORD,
    "bnsteelsword": {"source": "black_numenorean_steel_sword.bbmodel", "name": "Black Numenorean steel sword", "grip": (2.5, 0.0, 8.0)} | _SWORD,
    "morgulblade": {"source": "morgul_blade.bbmodel", "name": "Morgul blade", "grip": (2.5, 0.0, 8.0)} | _SWORD,
    # 1.0.19 (owner, 2026-11-30: "upside down", "held in the middle of the weapon rather than the handle"): the handle
    # runs x -1 to 17.6 (guard 17.6-18.7, blade 18-38), so the grip moves from x 14.5 (by the guard, near the middle of
    # the whole sword) to the middle of the handle, and it is turned over (x 270, was 90): its edge is the other side.
    # 1.0.22 (owner, 2026-12-02, lineup screenshot: "elf longsword may need to be bigger and held correctly"; it
    # stood straight up from the right shoulder in greatswordhold, the left hand off the handle): scale 0.8 (2.0
    # blocks, was 1.5) and its own two-handed guard, elfswordhold (tools/preview/solvehold.py elfswordhold;
    # previews/elfswordhold-1.0.22.png): both hands on the handle before the belly, the right at the handle's middle
    # (x 9, as 1.0.19 set), the left a quarter block below, the blade forward and up with the edge down.
    # 1.0.32 (owner, 2026-12-09: "this longsword is held awkwardly", with film stills of elves holding it upright before
    # them): elfswordhold re-solved as that upright hold: the blade straight up before the right shoulder, edge
    # forward, the right hand just under the guard at the chest (grip x 15, was 9), the left half a block lower on
    # the handle by the pommel, elbows out.
    "elflongsword": {"source": "elven_longsword.bbmodel", "name": "Elven longsword", "grip": (15.0, 0.0, 9.05),
                     "rotation": {"x": 270}, "attack": "poleaxechop", "impact": 14, "hold": "elfswordhold", "twoHanded": True,
                     "scale": 0.8, "holdElements": ["UpperArmR", "LowerArmR", "ItemAnchor", "UpperArmL", "LowerArmL"]},
    # 1.0.17 (owner, 2026-11-30: "the black numenorean spear is much too small"): scale 0.8, the vanilla spears' own,
    # so 2.9 blocks held (was 2.17 at 0.6; vanilla iron spear 2.34, Rohirric 2.44, Haradrim 2.35).
    "bnspear": {"source": "numenorean_spear.bbmodel", "name": "Numenorean spear", "grip": (-6.8, 0.0, 8.0),
                "rotation": {}, "attack": "spearhit", "impact": 10, "scale": 0.8} | SPEAR_HOLD,
    # 1.0.22 (owner, 2026-12-02: the Rohan spear "can be held a bit lower down the shaft"): grip 4 units nearer the
    # butt (37% up from it, was 43%), so more of the spear stands above the hand.
    "rhspear": {"source": "rohan_spear.bbmodel", "name": "Rohirric spear", "grip": (-5.2, 0.75, 8.0),
                "rotation": {}, "attack": "spearhit", "impact": 10} | SPEAR_HOLD,
    # 1.0.19 (owner, 2026-11-30: "the easterling axe is upside down"): its blade is modelled on +Y like the orc
    # poleaxe's, so it is turned over the same way (x 180, was none), the blade below the shaft as the poleaxe's.
    # 1.0.22 (owner, 2026-12-02: "The easterling axe is held like a giant hammer ... it should have a unique two
    # handed animation hold"): its own halberd guard, halberdhold (tools/anims, solved by tools/preview/solvehold.py;
    # previews/halberdhold-1.0.22.png): the shaft slants across the front of the body, head up beyond the right
    # shoulder, blade forward, the right hand on the wrap by the chest and the left hand on the shaft at the belly.
    # Both arms and the item are held; it still chops with poleaxechop.
    # 1.0.29 (owner, 2026-12-09: "held too low and is clipping through the legs"): the right hand at the wrap's foot
    # (grip 21, was 27), so 0.23 blocks more of the axe stands above it; halberdhold re-solved with the hands higher
    # and the shins solid too. The wrap's red is the Rhun armor's (owner: "the same as the red of the easterling armor").
    "eastaxe": {"source": "easterling_axe.bbmodel", "name": "Easterling axe", "grip": (21.0, 0.75, 8.0),
                "rotation": {"x": 180}, "attack": "poleaxechop", "impact": 14, "hold": "halberdhold", "twoHanded": True, "unfight": True,
                "holdElements": ["UpperArmR", "LowerArmR", "ItemAnchor", "UpperArmL", "LowerArmL"]},
}
# 0.0.113 (owner, 2026-11-10: rohan_axe.bbmodel and "Easterling Scimitar.bbmodel", sent without notes; they fill the
# model checklist's "Rohan axe, one-handed" and "Easterlings saber" slots). Measured on the boxes:
# - Rohan axe: laid out like the orc axe (handle along +X, head at the far end, blade toward +Y, centred on z 8), so
#   the orc axe's roll, swing and hold; grip on the middle of the wrap (x -1 to 4.1). 41.5 units, 1.56 blocks at the
#   normal scale (the orc axe is 24 units, 0.91 blocks; the Rohirric sword 1.4-1.7).
# - Easterling scimitar: along +X, flat in X/Y (z 1.6 to 3.4), the tip curving up to +Y, so the cutting edge (its
#   "Sharp" boxes) is on the convex -Y side already, where the other swords' edges end up after their roll: no roll.
#   Grip in the middle of the handle (x 2 to 5.6, y 0.6 to 1.6, z 2.5). 24.7 units, 0.93 blocks. One-handed, swung
#   like the other swords, so it goes with the Easterling shield.
NEW_WEAPONS |= {
    "rhaxe": {"source": "rohan_axe.bbmodel", "name": "Rohirric axe", "grip": (1.5, 0.75, 8.0),
              "rotation": {"x": 180}, "attack": "axehit", "impact": 22.5},
    # 1.0.31 (owner, 2026-12-09, a Variag holding it: "whatever sword this is, is incredibly small"): scale 0.95,
    # 1.43 blocks (was 0.6, 0.90), like the orc scimitar (1.45) and the Gondor sword (1.42).
    "eastscimitar": {"source": "easterling_scimitar.bbmodel", "name": "Easterling scimitar", "grip": (3.8, 1.1, 2.5),
                     "rotation": {}, "attack": "falx", "impact": 12.5, "scale": 0.95},
}
# 1.0.51 (owner approved 2026-12-19, LOTR Art's pass 4 models, converted shape and texture in tools/weapons):
# - Uruk-hai sword: a one-handed cleaver laid out like the Easterling scimitar (along +X, flat in X/Y, "sharp" strip on
#   -Y), so no roll and the scimitar's swing; grip in the middle of the handle (x 1.55 to 5.6, y 0.55 to 1.65, z 2.5).
#   20.6 units, so scale 1.127 makes it the one-handed swords' 1.45 blocks (RESIZED, 1.0.33).
# - Berserker sword: two-handed, laid out like the elven longsword (wide in Z, "sharp" on +Z, handle x 3.5 to 16 on
#   y 0 / z 9.05, guard at 16), so its roll (x 270), grip under the guard, chop and upright hold (elfswordhold):
#   46.6 units, so 0.8 makes it the asked-for 2.33 blocks; the left hand, half a block lower, is at x 5 on the handle.
NEW_WEAPONS |= {
    "uruksword": {"model": "uruk_sword.json", "atlas": "uruk_sword.png", "name": "Uruk-hai sword", "grip": (3.6, 1.1, 2.5),
                  "rotation": {}, "attack": "falx", "impact": 12.5, "scale": 1.127},
    "urukberserker": {"model": "uruk_berserker_sword.json", "atlas": "uruk_berserker_sword.png", "name": "Uruk-hai berserker sword",
                      "grip": (15.0, 0.0, 9.05), "rotation": {"x": 270}, "attack": "poleaxechop", "impact": 14, "hold": "elfswordhold",
                      "twoHanded": True, "scale": 0.8, "holdElements": ["UpperArmR", "LowerArmR", "ItemAnchor", "UpperArmL", "LowerArmL"]},
}
# 1.0.52 (owner approved 2026-12-20, relayed by LOTR Lead):
# - Mordor orc hooked gaff (LOTR Art, the Weta "Arms of the Orcs 2" plaque; converted shape and texture in tools/weapons).
#   Laid out in the Moria spear's frame (along +X, butt at -X, shaft y 0.75 / z 8, head flat in X/Y), so the orc spear's
#   grip, scale, thrust and 1.0.47 upright hold (elfswordhold on the right arm). Recruits and warriors only; riders keep
#   the orc spear (footOnly).
# - Berserker sword: its own hold, berserkerhold (tools/preview/solvehold.py berserkerhold), the grip half a block lower.
NEW_WEAPONS |= {
    "mordorgaff": {"model": "mordor_orc_gaff.json", "atlas": "mordor_orc_gaff.png", "name": "Orc hooked gaff",
                   "grip": (-6.5, 0.75), "rotation": {}, "attack": "spearhit", "impact": 10, "hold": "elfswordhold",
                   "holdElements": ["UpperArmR", "LowerArmR", "ItemAnchor"], "scale": 0.662, "footOnly": True},
}
# The left hand can't reach the handle at the right hip (2.4 px off it in the solve), so only the right arm holds it at rest.
NEW_WEAPONS["urukberserker"] |= {"hold": "berserkerhold", "holdElements": ["UpperArmR", "LowerArmR", "ItemAnchor"]}
# 0.0.94 (owner, 2026-11-06: Haradrim_Spear.bbmodel "for haradrim only"; "replace the default option they have now for
# spear / pike"): kept as tools/weapons/source/haradrim_spear.bbmodel and converted at build time. It lies along +Z,
# blade at the far end and wide in X, so turned y 90 (along +X, blade forward) and x 90 (blade wide in Y, like the
# Moria spear's). 63 units, 2.36 blocks. Grip 43% up from the butt on the shaft axis, like the Moria spear.
HARADRIM_WEAPONS = {
    "hdspear": {"source": "haradrim_spear.bbmodel", "name": "Haradrim spear", "grip": (11.0, 1.0, 26.2),
                "rotation": {"x": 90, "y": 90}, "attack": "spearhit", "impact": 10} | SPEAR_HOLD,
    # 0.0.97 (owner, 2026-11-07: haradrim_sword.bbmodel and haradrim_curved_sword.bbmodel, sent without notes): both lie
    # along +X with the blade flat in X/Y. The sword's blade sweeps down to its tip with the silver edge strips on its
    # top (+Y), the convex side, like a scimitar; the curved sword bends up past the guard and hooks down at the tip,
    # convex side +Y too. So both are rolled x 180 like the Mordor scimitar, putting the edge where the scimitar's and
    # the Moria sword's lead the swing (my reading: the curved sword has no marked edge). Held at the middle of the grip
    # (sword x 0 to 6, curved sword x 0.2 to 3.5), normal weapon scale: sword 41 units (1.54 blocks), curved sword 34
    # units (1.28 blocks). One-handed, swung like the scimitar (falx), so they go with a shield.
    "hdsword": {"source": "haradrim_sword.bbmodel", "name": "Haradrim sword", "grip": (3.0, 0.75, 8.0),
                "rotation": {"x": 180}, "attack": "falx", "impact": 12.5},
    "hdcurvedsword": {"source": "haradrim_curved_sword.bbmodel", "name": "Haradrim curved sword", "grip": (1.85, 0.75, 8.0),
                      "rotation": {"x": 180}, "attack": "falx", "impact": 12.5},
}
# 0.0.95 (owner, 2026-11-06: anduril.bbmodel, "Gondorian captain sword option. Rename it in game to captains sword.",
# "Its a greatsword not a regular sword", "53\" total length"): tools/weapons/source/gondor_captain_sword.bbmodel, along
# +X with the blade and crossguard in X/Y (no roll). 70.3 units overall, so scale 0.306 makes it 1.35 blocks (53 inches
# at 1 block = 1 m). Two-handed with the battleaxe's hold and chop: right hand at the top of the handle (x 6.6, by the
# guard), so the left hand, 0.25 blocks (13 units) lower, holds the pommel (x -8.2 to -4.7): a hand-and-a-half grip.
GONDOR_WEAPONS = {
    "gdcaptsword": {"source": "gondor_captain_sword.bbmodel", "name": "Captain's sword", "grip": (6.6, 0.0, 8.0),
                    "rotation": {}, "attack": "poleaxechop", "impact": 14, "hold": "greatswordhold", "twoHanded": True,
                    # 0.0.96 (owner, 2026-11-07: "the gondorian anduril sword is also very small"; chose 1.5x): 0.459, 2.0
                    # blocks. The left hand, 0.25 blocks below the right, now holds the handle (x -2.1), above the pommel.
                    "scale": 0.459},
}
# The game's iron falx (0.0.76, user: "the other factions should just have an iron falx placeholder until I can get the
# actual model"), held with the game's own hand transform and swung like the scimitar. Code from the game's item list
# (wiki image Blade-falx-iron); a wrong code only leaves the hand empty, with a warning in the client log.
FALX = {"falx": {"item": "game:blade-falx-iron", "attack": "falx", "impact": 12.5}}
# 0.0.101 (owner, 2026-11-08: "with the removal of not only spears expansion, what base game equivalents can be given";
# then "build it that way"): the game's own weapons as stand-ins until the owner's models arrive, held with the game's
# hand transforms. Codes read from the server's Combat Overhaul fork 0.18.9 (assets/game/itemtypes/combatoverhaul),
# which redefines the game's weapons under the same codes. 1.0.43 (LOTR Art's looks review, owner approved 2026-12-19): no
# "ruined" (rusty) or flint items any more. Spears thrust and are held level
# like the owner's spears, swords slash like the falx, clubs and maces swing like the hammer, axes like the axe. The
# bardiche (a polearm) is swung one-handed like the axe, with no shield; the game's item has no two-handed hold of ours.
_GAME_SPEAR = {"attack": "spearhit", "impact": 10} | SPEAR_HOLD
_GAME_SWORD = {"attack": "falx", "impact": 12.5}
_GAME_CLUB = {"attack": "hammerhit", "impact": 17}
_GAME_AXE = {"attack": "axehit", "impact": 22.5}
GAME_WEAPONS = {
    "steelspear": {"item": "game:spear-generic-steel"} | _GAME_SPEAR,
    "ironspear": {"item": "game:spear-generic-iron"} | _GAME_SPEAR,
    "bbronzespear": {"item": "game:spear-generic-blackbronze"} | _GAME_SPEAR,
    "silverspear": {"item": "game:spear-generic-ornatesilver"} | _GAME_SPEAR,
    "scrapspear": {"item": "game:spear-scrap-scrap"} | _GAME_SPEAR,
    "steelfalx": {"item": "game:blade-falx-steel"} | _GAME_SWORD,
    "blackguard": {"item": "game:blade-blackguard-iron"} | _GAME_SWORD,
    "forlorn": {"item": "game:blade-forlorn-iron"} | _GAME_SWORD,
    "woodclub": {"item": "game:club-generic-wood"} | _GAME_CLUB,
    "scrapmace": {"item": "game:club-scrapmace-scrap"} | _GAME_CLUB,
}
# Every orc faction but Isengard may carry the Mordor dagger and axe (0.0.76, user: "the orc dagger and the orc axe
# should now be eligible accessories for all orc factions except isengard").
ORC_SHARED = {k: WEAPONS[k] for k in ("dagger", "axe")}
FALX_RACES = ["gondor", "rohan", "dale", "arnor", "haradrim", "easterling", "variag", "dunlending", "blacknumenorean",
              "tormentedelf", "wickeddwarf", "uruk"]
# Each armed race's weapons (Mordor since 0.0.45, Misty Mountains 0.0.75, everyone but the Shire 0.0.76).
# 0.0.96 (owner, 2026-11-07: "Let the gundabad orcs use the moria spear"): the Moria spear joins Gundabad's orc dagger
# and axe (held as the Misty Mountains orcs hold it; Gundabad carry no shield).
WEAPONS_OF = {"mordororc": WEAPONS, "goblin": {**MM_WEAPONS, **ORC_SHARED}, "angmarorc": ORC_SHARED,
              "gundabadorc": {**ORC_SHARED, "mmspear": MM_WEAPONS["mmspear"]},
              "elf": ELF_WEAPONS, "dwarf": DWARF_WEAPONS} | {r: FALX for r in FALX_RACES}
# 0.0.82 to 0.0.95 used items of the (Not Only) Spear Expansion mod (domain spearexpantion) as stand-ins: pike, halberd,
# war pick, flanged mace, common mace, khopesh, bartka, seax. 0.0.96 (owner, 2026-11-07: "remove the not only spears
# expansion dependancy, as it wont be implemented into the server"): all gone. Each faction now carries only the
# owner's models and the game's own falx; a rank left with nothing falls back to WEAPONS_OF (the falx for Men, Uruks,
# tormented elves). The weapons each faction still needs are in docs/model-checklist.md, with the owner's preferences
# from the 0.0.82 loadout list ("prefer spears" and the like), so they can be weighted again when the models come.
# NPCs already holding a Spear Expansion item pick again when they load (it is no longer in their list).
ALL_WEAPONS = {**WEAPONS, **MM_WEAPONS, **ELF_WEAPONS, **DWARF_WEAPONS, **HARADRIM_WEAPONS, **GONDOR_WEAPONS, **NEW_WEAPONS, **FALX, **GAME_WEAPONS}
# Weapons by rank, with weights (0.0.82, owner's list: "Prefer spears" and the like). "Prefer" = weight 3 against 1
# for the faction's other weapons (my default). Races and ranks not listed carry WEAPONS_OF's list, all weight 1.
PREFER = 3
_DWARF_RANKS = {"recruit": {"dwaxe": PREFER, "dwbattleaxe": PREFER, "dwwarhammer": PREFER, "dwshorthammer": PREFER, "dwdagger": 1, "dwspear": 1},
                "warrior": {"dwaxe": PREFER, "dwbattleaxe": PREFER, "dwwarhammer": PREFER, "dwshorthammer": PREFER, "dwdagger": 1, "dwspear": 1},
                # 0.0.112: captains carry the steel hammers instead of the iron ones (owner: steel for captains only).
                "captain": {"dwwarhammersteel": PREFER, "dwshorthammersteel": PREFER, "dwaxe": 1, "dwbattleaxe": 1, "dwdagger": 1, "dwspear": 1}}
# 0.0.101 game stand-ins by faction (owner: "build it that way"), every rank alike; PREFER marks the owner's 0.0.82
# preferences (Gondor, Arnor: spears). Replaced by the owner's models as they come (docs/model-checklist.md).
_RANKS = ("recruit", "warrior", "captain")
GAME_LOADOUTS = {
    # 0.0.112: the owner's models replace Gondor's falx, Rohan's spear and sword, the Black Numenorean spear and the
    # Easterlings' bardiche (NEW_WEAPONS).
    "gondor": {"steelspear": PREFER, "gdsword": 1},
    "arnor": {"steelspear": PREFER, "steelfalx": 1},
    "rohan": {"rhspear": 1, "rhsword": 1, "rhaxe": 1},
    "dale": {"ironspear": 1, "falx": 1},
    # 1.0.43 (LOTR Art, owner approved 2026-12-19): no ruined or flint items. Dunlendings keep the wood club and take the
    # iron spear; Black Numenorean recruits and warriors and the Uruk-hai lose the ruined mace and battle axe (none of
    # them was two-handed); the retired tormented elves keep their silver spear and take their race's falx.
    "dunlending": {"woodclub": 1, "ironspear": 1},
    "blacknumenorean": {"blackguard": 1, "bnspear": 1},
    # 0.0.113: the owner's scimitar replaces the game's Forlorn blade.
    "easterling": {"bbronzespear": 1, "eastscimitar": 1, "eastaxe": 1},
    # 1.0.30 (owner): the Variags carry the Easterlings' weapons.
    "variag": {"bbronzespear": 1, "eastscimitar": 1, "eastaxe": 1},
    "uruk": {"falx": 1, "ironspear": 1},
    "tormentedelf": {"silverspear": 1, "falx": 1},
    # 1.0.44 (owner approved 2026-12-19): Angmar had no two-handed weapon; the Mordor orc poleaxe (two-handed, our own
    # poleaxehold/poleaxechop, patched onto every LRC body, so the Men warriors and captains hold it too).
    "angmarorc": {"dagger": 1, "axe": 1, "scrapspear": 1, "scrapmace": 1, "poleaxe": 1},
    "gundabadorc": {"dagger": 1, "axe": 1, "mmspear": 1, "scrapmace": 1},
}
WEAPON_PREFS = {
    **{f: {r: dict(w) for r in _RANKS} for f, w in GAME_LOADOUTS.items()},
    # Gondor captains: the owner's captain's sword (0.0.95) and, 0.0.112, the steel sword (steel for captains only).
    # Recruits and warriors: the game's steel spear and the owner's iron sword.
    "gondor": {"recruit": dict(GAME_LOADOUTS["gondor"]), "warrior": dict(GAME_LOADOUTS["gondor"]),
               "captain": {"gdcaptsword": 1, "gdsteelsword": 1}},
    # Black Numenorean captains (0.0.112): the owner's steel sword and Morgul blade, and their spear; the game's
    # Blackguard blade stays with recruits and warriors (the ruined mace went in 1.0.43).
    "blacknumenorean": {"recruit": dict(GAME_LOADOUTS["blacknumenorean"]), "warrior": dict(GAME_LOADOUTS["blacknumenorean"]),
                        "captain": {"bnsteelsword": 1, "morgulblade": 1, "bnspear": 1}},
    # Haradrim (owner, 0.0.86: no falx): the owner's spear (0.0.94), sword and curved sword (0.0.97), evenly.
    "haradrim": {r: {"hdspear": 1, "hdsword": 1, "hdcurvedsword": 1} for r in ("recruit", "warrior", "captain")},
    # Uruk-hai (1.0.51): warriors and captains add the Uruk-hai sword; warriors may carry the two-handed berserker
    # sword (1 in 4, no shield). Recruits keep the falx and iron spear.
    "uruk": {"recruit": dict(GAME_LOADOUTS["uruk"]), "warrior": dict(GAME_LOADOUTS["uruk"], uruksword=1, urukberserker=1),
             "captain": dict(GAME_LOADOUTS["uruk"], uruksword=1)},
    # Mordor orcs (1.0.52): recruits and warriors add the hooked gaff; captains keep their six.
    "mordororc": {"recruit": dict.fromkeys(WEAPONS, 1) | {"mordorgaff": 1}, "warrior": dict.fromkeys(WEAPONS, 1) | {"mordorgaff": 1},
                  "captain": dict.fromkeys(WEAPONS, 1)},
    # Elves: the owner's elven spear and, 0.0.112, longsword (was the game's falx).
    "elf": {r: {"elfspear": 1, "elflongsword": 1} for r in ("recruit", "warrior", "captain")},
    # Dwarves: "Prefer axes and warhammers"; Lords "Prefer warhammers" (0.0.95: the owner's warhammer and shorthammer).
    "dwarf": _DWARF_RANKS,
    # Wicked dwarves: the dwarves' rules and models.
    "wickeddwarf": _DWARF_RANKS,
}
# The Mordor orcs' shield (0.0.55, user, 2026-11-03: "Take this shield model for the mordor orcs. its also a visual
# thing, and its a toggle-able accessory. properly rig it, it cant be used in conjunction with the poleaxe."). The
# user's model, unchanged in tools/weapons/orc_shield.json, a kite shield along +X (point at -X) with its face to +Z
# and a grip bar behind it. Held in the left hand at the grip bar's middle (3.7, 0.75, 6) like a weapon's handle, so
# the shield lies across the forearm and turns with it (user, 0.0.56: "The shield should rotate with their arm ... it
# is parallel with the arm instead of perpendicular"): with the arm hanging, top forward, point back, face out to the
# left, at the weapons' 0.6 scale. Solved and checked offline from four sides and
# in the swing and walk poses (tools/preview); the numbers come from that solve.
# 0.0.58 (user, 2026-11-03: "There is an issue with the shield clipping with the npc"): the 0.0.56 solve used the bare
# body, where the shield's back sat within a pixel of the forearm. 0.0.58 slid it 2.5 pixels out along its face,
# which left the grip bar 1.2 pixels off the hand (user, 0.0.58: "the mordor orc shield now floats off of the body").
# 0.0.59: slid 1.0 pixel instead, same rotation. The grip bar rests on the hand's surface, and the shield clears the
# bare arm and side in every idle, walk and sprint frame, with half a pixel of armor allowed for (checked offline,
# tools/preview/shieldmeasure.py; previews/shield-0.0.59.png). Was (0.2359, 0.0682, -0.3688), then (0.2314, 0.0591, -0.1086).
# 0.0.71: the owner's morc_shield.json and "Mordor Orc Shield Texture.png" (one packed texture, same geometry as the
# 0.0.55 orc_shield.json, so the same hold).
SHIELD = {"model": "morc_shield.json", "atlas": "Mordor Orc Shield Texture.png", "name": "Orc shield",
          "hand": {"translation": {"x": 0.2341, "y": 0.0646, "z": -0.2647}, "rotation": {"x": 2.0, "y": 179.0, "z": -177.9},
                   "origin": {"x": 0, "y": 0, "z": 0}, "scale": WEAPON_SCALE}}
# The Misty Mountains orcs' shield (0.0.71, the owner's misty_mountain_orc_shield.json). 0.0.72: the owner re-exported
# it against the packed "Moria Orc Shield Texture.png" (same geometry), so it draws from that one texture. Same hold as
# the Mordor shield, moved to this model's grip (3.25, 2.4, 6.3) instead of (3.7, 0.75, 6.0), with 0.0.59's 1 px offset.
MM_SHIELD = {"model": "misty_mountain_orc_shield.json", "atlas": "Moria Orc Shield Texture.png", "name": "Orc shield",
             "hand": {"translation": {"x": 0.2025, "y": 0.1673, "z": -0.2804}, "rotation": {"x": 2.0, "y": 179.0, "z": -177.9},
                      "origin": {"x": 0, "y": 0, "z": 0}, "scale": WEAPON_SCALE}}


def separate_coplanar(elements, step=0.04):
    """1.0.22 (owner, 2026-12-02: "the textures are constantly flashing on the head of the easterling axe"): parts of a
    model that overlap with a face in the same plane z-fight (the Easterling axe's blade pieces all span z -0.2 to 0.2).
    Each leaf part is grown by the smallest number of steps that no overlapping earlier part sharing one of its face
    planes has (on every side; parts turned about Z only in Z, which keeps their outline). Planes are compared as
    built, so two parts that clashed always end up at different sizes, and most parts stay as they are."""
    leaves = []

    def walk(es, ox, oy, oz):
        for e in es:
            if e.get("children"):
                f = e["from"]
                walk(e["children"], ox + f[0], oy + f[1], oz + f[2])
                continue
            if e.get("rotationX") or e.get("rotationY"):
                continue
            f, t = e["from"], e["to"]
            lo, hi = [f[0] + ox, f[1] + oy, f[2] + oz], [t[0] + ox, t[1] + oy, t[2] + oz]
            turned = bool(e.get("rotationZ"))
            if turned:
                # Outline in X/Y after the turn about the rotation origin (as a box around it).
                import math
                a = math.radians(e["rotationZ"])
                o = e.get("rotationOrigin") or [0, 0, 0]
                cx, cy = o[0] + ox, o[1] + oy
                pts = [(x, y) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])]
                xs = [cx + (x - cx) * math.cos(a) - (y - cy) * math.sin(a) for x, y in pts]
                ys = [cy + (x - cx) * math.sin(a) + (y - cy) * math.cos(a) for x, y in pts]
                lo[0], hi[0], lo[1], hi[1] = min(xs), max(xs), min(ys), max(ys)
            leaves.append((e, lo, hi, turned))

    walk(elements, 0, 0, 0)

    def clash(a, b):
        (_, alo, ahi, aturned), (_, blo, bhi, bturned) = a, b
        axes = (2,) if aturned or bturned else (0, 1, 2)
        for ax in axes:
            others = [i for i in range(3) if i != ax]
            overlap = all(min(ahi[i], bhi[i]) - max(alo[i], blo[i]) > 1e-3 for i in others)
            same = abs(alo[ax] - blo[ax]) < 1e-3 or abs(ahi[ax] - bhi[ax]) < 1e-3
            if overlap and same:
                return True
        return False

    levels = []
    for i, leaf in enumerate(leaves):
        taken = {levels[j] for j in range(i) if clash(leaves[j], leaf)}
        level = next(k for k in range(len(leaves) + 1) if k not in taken)
        levels.append(level)
        if level == 0:
            continue
        e, _, _, turned = leaf
        grow = level * step
        for ax in ((2,) if turned else (0, 1, 2)):
            e["from"][ax] = round(e["from"][ax] - grow, 4)
            e["to"][ax] = round(e["to"][ax] + grow, 4)
    return max(levels, default=0)


def place_grip(hand, old_grip, new_grip, rotation):
    """A held item's transform turned to rotation and moved so new_grip lands where old_grip did under hand."""
    def rot(v, r):
        rx, ry, rz = (math.radians(r.get(a, 0)) for a in "xyz")
        ry -= math.pi  # the hand attachment points' rotationY of -180
        x, y, z = v
        x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
        x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
        y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
        return x, y, z
    a = rot(tuple(v / 16 for v in old_grip), hand["rotation"])
    b = rot(tuple(v / 16 for v in new_grip), rotation)
    t = hand["translation"]
    return dict(hand, rotation={k: round(v, 2) for k, v in rotation.items()},
                translation={k: round(t[k] + a[i] - b[i], 4) for i, k in enumerate("xyz")})


# 0.0.76 shields (owner's Blockbench models): upright, face +Z, straps on the back, so turned -90 degrees about Z on
# top of the Mordor shield's hold (their long axis is Y where the Mordor shield's is X, point or bottom to -X) and moved
# so their handle lands where the Mordor grip bar does. Handles measured on the converted models: the kite shield's two
# upright straps (x 5.4 to 10.6), held between them on the centreline; the tower shield's handle bar; the iron shield's
# grip bar on its two posts.
MORDOR_GRIP = (3.7, 0.75, 6.0)
# Their straps sit closer to the shield than the Mordor grip post, so each is slid out along its face by SHIELD_OUT px
# to clear the forearm with half a pixel of armor, as the Mordor shield does (tools/preview/shieldmeasure.py).
SHIELD_OUT = 1.4
# 0.0.96 (owner, 2026-11-07, screenshot of a dwarf recruit: "move the dwarven shields a little bit closer to their
# models, same with the elven shields, and the gondor shields"): SHIELD_OUT kept every point clear of the forearm with
# half a pixel of sleeve, but on each of these a small part on the back (the tower shield's lower strap, the iron
# shield's grip posts, the curved shield's rim, the round shield's handle, the elven shield's bar posts) touched first,
# leaving the plate itself about a pixel off the arm. These are moved in by SHIELD_IN px (model units, x0.6 in the
# world): the plate then sits on the sleeve, and those back parts sink into the arm, hidden behind the shield.
# Measured with the race's own body (dwarf, elf, human). The curved Gondor shield's sides wrap toward the arm, so it
# moves less.
# 0.0.100 (owner, 2026-11-08: "make sure the positioning of all the weapons seems correct on your end, with no floating
# gaps"): measured every held item against the hand (bottom 3 px of the lower arm) on the human, dwarf and elf bodies.
# The Numenorean kite, Easterling and Gondorian shields' grips stopped 0.46 to 0.65 px short of the hand (the left hand
# visibly not touching the handle). Moved in like the others: kite and Easterling 1.0, Gondor 0.75 -> 1.75. Now every
# shield touches the hand; their backs sink at most 0.44 px into the forearm (Mordor's 0.38, Haradrim's 0.69, hidden
# behind the shield) and 0.31 into the upper arm (the dwarven tower shield's 0.25).
SHIELD_IN = {"dwtowershield": 1.0, "dwshield": 1.0, "elfshield": 0.5, "boromirshield": 1.0, "gondorshield": 1.75,
             "kiteshield": 1.0, "eastshield": 1.0}
_NEW_SHIELD_ROT = dict(SHIELD["hand"]["rotation"], z=SHIELD["hand"]["rotation"]["z"] - 90)
# 0.0.156 (owner, 2026-11-16: "whatever shield this is, has a messed up texture"): the kite shield's emblem is a mosaic of
# tiny elements whose down faces carry it; the game draws a down face's UV flipped top to bottom against Blockbench, which
# shreds the picture (big plain faces hide it). flipDown turns those UVs back.
# 0.0.160 (owner, 2026-11-17: "the kite shield is still messed up"; 0.0.158 drew the trunk as two lines): the game's down
# face is Blockbench's turned 180 degrees (vsapi CubeMeshUtil: down runs u toward -x where up runs it toward +x), so swap
# both u and v, not just v. An offline render with the game's down-face corners shows 0.0.158's two-line trunk and a clean tree now.
KITE_SHIELD = {"model": "numenorean_kite_shield.json", "atlas": "numenorean_kite_shield.png", "name": "Numenorean shield", "flipDown": True,
               "hand": place_grip(SHIELD["hand"], MORDOR_GRIP, (8.0, 21.9, 12.8 - SHIELD_OUT + SHIELD_IN["kiteshield"]), _NEW_SHIELD_ROT)}
DW_TOWER_SHIELD = {"model": "dwarven_tower_shield.json", "atlas": "dwarven_tower_shield.png", "name": "Dwarven tower shield",
                   "hand": place_grip(SHIELD["hand"], MORDOR_GRIP, (5.25, 18.0, 7.3 - SHIELD_OUT + SHIELD_IN["dwtowershield"]), _NEW_SHIELD_ROT)}
DW_IRON_SHIELD = {"model": "dwarven_iron_shield.json", "atlas": "dwarven_iron_shield.png", "name": "Dwarven shield",
                  "hand": place_grip(SHIELD["hand"], MORDOR_GRIP, (7.0, 17.85, 4.9 - SHIELD_OUT + SHIELD_IN["dwshield"]), _NEW_SHIELD_ROT)}
# 0.0.77 (owner: "here is a model for the easterling shield", easternlingshieldV1.bbmodel, kept as
# tools/weapons/source/easterling_shield.bbmodel): built like the tower shield, with the same upright handle bar on the
# back (x 6 to 6.5, y 15 to 17, z 6.78 to 7.98 on the converted model), so the tower shield's hold at that bar's middle.
EASTERLING_SHIELD = {"model": "easterling_shield.json", "atlas": "easterling_shield.png", "name": "Easterling shield",
                     "hand": place_grip(SHIELD["hand"], MORDOR_GRIP, (6.25, 16.0, 7.38 - SHIELD_OUT + SHIELD_IN["eastshield"]), _NEW_SHIELD_ROT)}
# 0.0.94 (owner's models, 2026-11-05/06, converted at build time from tools/weapons/source): all three are upright
# with the face to +Z and the handle behind, like the tower shield, so the same hold at their own handle, slid out by
# SHIELD_OUT. Gondor's curved shield (gondorianshieldV2) has a flat grip plate behind the middle (x 4.5 to 10.5, y 13.7
# to 19.7, z 7.8 to 8): held at its middle, as the tower shield's handle sits 0.5 behind its plate. Boromir's round
# shield (boromir_v6): its handle bar (4.5 to 7.5, 8.5 to 9.5, z 2 to 3). The elven shield: the bar on two posts
# behind it (x 7.5 to 8.5, y 18.5 to 30.5, z 0 to 1); it is the tallest shield (39 units, 1.48 blocks: tower 32).
# tools/preview/shieldmeasure.py: Gondor's as the tower shield (worst 0.40 px into a 1 px armor margin), Boromir's and
# the elven one clear. Lowest point while walking or running: Gondor's at the feet' level, the elven one 1 px below.
GONDOR_SHIELD = {"source": "gondorian_shield.bbmodel", "name": "Gondorian shield",
                 "hand": place_grip(SHIELD["hand"], MORDOR_GRIP, (7.5, 16.68, 7.3 - SHIELD_OUT + SHIELD_IN["gondorshield"]), _NEW_SHIELD_ROT)}
BOROMIR_SHIELD = {"source": "boromir_shield.bbmodel", "name": "Gondorian round shield",
                  "hand": place_grip(SHIELD["hand"], MORDOR_GRIP, (6.0, 9.0, 2.5 - SHIELD_OUT + SHIELD_IN["boromirshield"]), _NEW_SHIELD_ROT)}
# 1.0.47 (LOTR Art, owner approved: it lay on its side, long axis level, point to the back): a quarter turn further
# (z -357.9), point down, and held at the bar's lower end (y 18.5, the bar running up the forearm) so the point stays
# 0.12 block off the ground at rest and 0.02 at the lowest walk frame (at the bar's middle it went 0.19 below).
# shieldfit on the elf body: SHIELD_IN 0.5, nothing into the bare body, 0.46 px into a 1 px torso / 0.5 px arm margin.
ELF_SHIELD = {"source": "elven_shield.bbmodel", "name": "Elven shield",
              "hand": place_grip(SHIELD["hand"], MORDOR_GRIP, (8.0, 18.5, 0.5 - SHIELD_OUT + SHIELD_IN["elfshield"]),
                                 dict(_NEW_SHIELD_ROT, z=_NEW_SHIELD_ROT["z"] - 90))}
# 0.0.97 (owner, 2026-11-07: haradrim_light_shield.bbmodel and haradrim_heavy_shield.bbmodel, no notes): both face +Z
# with the grip and a forearm strap behind. Each turned so it stands along the forearm with the strap toward the
# elbow (checked offline: the forearm runs from the grip toward the strap): the light shield (upright, long axis Y,
# strap below the grip) on the Mordor shield's own rotation, the heavy wicker shield (long axis X, strap at x 7.6)
# a quarter turn further (+90). Held at the grip's middle: light (10, 4.75, 5.9), heavy (16, 0.75, 5.55). Moved in
# toward the arm until the back rests on the sleeve (0.0.96's rule; tools: shieldfit-style measurement on the human
# body): light 0.6 px (crosspiece and back rim sink at most 0.45), heavy 0.5 px (battens at most 0.15; the grips and
# straps sit on the hand and forearm as modelled).
HD_LIGHT_SHIELD = {"source": "haradrim_light_shield.bbmodel", "name": "Haradrim light shield",
                   "hand": place_grip(SHIELD["hand"], MORDOR_GRIP, (10.0, 4.75, 5.9 + 0.6), SHIELD["hand"]["rotation"])}
HD_HEAVY_SHIELD = {"source": "haradrim_heavy_shield.bbmodel", "name": "Haradrim heavy shield",
                   "hand": place_grip(SHIELD["hand"], MORDOR_GRIP, (16.0, 0.75, 5.55 + 0.5),
                                      dict(SHIELD["hand"]["rotation"], z=SHIELD["hand"]["rotation"]["z"] + 90))}
# 0.0.112 (owner, 2026-11-09: "replace the black numenorean shield with the new one"; black nemenorian shield.bbmodel):
# a flat plate with a rim and a red emblem on its +Y face, point toward +Z, and no strap or handle. Held as the kite
# shield: first turned x 90 (face +Y to the kite's +Z, point +Z to its -Y), folded into one rotation (solved offline,
# hold @ Rx(90) = Rx(x) Ry(y - 180) Rz(z)); the grip on the centreline the kite's share of the length below the top
# (z 9.96), 0.1 behind the rim's back (y 16.0) as the kite's grip is behind its straps. Checked offline against the
# human body over idle, walk, sprint and attack poses (shieldfit): at most 0.34 px into a 1 px torso / 0.5 px arm armor
# margin (the kite shield: 0.55).
BN_SHIELD = {"source": "black_numenorean_shield.bbmodel", "name": "Black Numenorean shield",
             "hand": place_grip(SHIELD["hand"], MORDOR_GRIP, (8.0, 16.0, 9.96), {"x": -62.55, "y": 267.67, "z": 154.53})}
SHIELDS = {"shield": SHIELD, "mmshield": MM_SHIELD, "kiteshield": KITE_SHIELD, "bnshield": BN_SHIELD, "dwtowershield": DW_TOWER_SHIELD,
           "dwshield": DW_IRON_SHIELD, "eastshield": EASTERLING_SHIELD, "gondorshield": GONDOR_SHIELD,
           "boromirshield": BOROMIR_SHIELD, "elfshield": ELF_SHIELD, "hdlightshield": HD_LIGHT_SHIELD,
           "hdheavyshield": HD_HEAVY_SHIELD}
# 1.0.33 (owner, 2026-12-09: the Haradrim curved sword "too small in comparison to other swords", the Black Numenorean
# shield "small in comparison to the other shields"; "do a check and make all the weapons for their intentions
# similarly sized, shortswords, longswords, spears, shields, axes, great hammers etc."). Measured held size (the
# longest side of the shape's bounding box x scale, in blocks) and set each outlier to its kind's size:
#   one-handed swords 1.45 (gdsword 1.45, rhsword 1.43, bnsteelsword 1.51, hdsword 1.53, orc scimitar 1.44): the
#     Haradrim curved sword, Misty Mountains sword and Easterling scimitar were 1.28, the Morgul blade 1.68 (-> 1.55);
#   daggers 0.8 (dwdagger, knife 0.76): the orc dagger was 1.08;
#   one-handed axes and hammers 1.15 (dwaxe 1.16, dwshorthammer 1.19): orc axe 0.91, orc hammer 1.02, Rohirric axe
#     1.56 (-> 1.3, its long haft kept a little longer);
#   spears 2.5 (game spears 2.34): Black Numenorean 2.90, Misty Mountains 2.72, Rohirric 2.44, Haradrim 2.30, elven
#     2.25 (the dwarven boar spear stays 2.23 for the shorter dwarves);
#   round shields 1.0 (Haradrim light 0.98, dwarven 0.93): Boromir's round shield was 0.60;
#   kite and infantry shields 1.25 (Easterling 1.20, Gondor 1.24, Haradrim heavy 1.31): Black Numenorean 0.99,
#     Numenorean kite 1.10, Mordor 1.13 (-> 1.2), Misty Mountains 1.52;
#   tall shields 1.35: the elven shield was 1.48 (the dwarven tower shield stays 1.21 for dwarves).
# Two-handed weapons already agree: longswords 1.9-2.0, polearms 2.56-2.58, the dwarven warhammer 2.11. Bows unchanged.
# A shield or weapon scales about its grip, so it stays in the hand; a shield's plate moves out with its scale.
RESIZED = {"hdcurvedsword": 0.68, "mmsword": 0.68, "eastscimitar": 1.076, "morgulblade": 0.554, "dagger": 0.444,
           "axe": 0.758, "hammer": 0.676, "rhaxe": 0.5, "bnspear": 0.69, "mmspear": 0.662, "rhspear": 0.615,
           "hdspear": 0.652, "elfspear": 0.667}
RESIZED_SHIELDS = {"boromirshield": 1.0, "bnshield": 0.758, "kiteshield": 0.682, "shield": 0.637, "mmshield": 0.493,
                   "elfshield": 0.547}
for _name, _scale in RESIZED.items():
    ALL_WEAPONS[_name]["scale"] = _scale
for _name, _scale in RESIZED_SHIELDS.items():
    SHIELDS[_name]["hand"] = dict(SHIELDS[_name]["hand"], scale=_scale)
# Races whose melee NPCs may carry a shield, and which. Several: each NPC that rolls a shield picks one at random
# (0.0.76, dwarves). Mordor since 0.0.55, Misty Mountains 0.0.71, Black Numenoreans and dwarves 0.0.76.
# 0.0.101: a full "domain:code" is a game shield (stand-ins: Rohan and Dale the wood-and-metal shield, Dunlendings the
# crude one), drawn as the game draws it.
SHIELD_OF = {"rohan": ["game:shield-woodmetal"], "dale": ["game:shield-woodmetal"], "dunlending": ["game:shield-crude"],
             # 0.0.112 (owner): Black Numenoreans carry their new shield, which Mordor orcs may also carry beside their
             # own ("the black numenorean shield can be used by orcs"; chose Mordor), and the Numenorean kite shield
             # goes to Arnor (owner's choice).
             "mordororc": ["shield", "bnshield"], "goblin": ["mmshield"], "blacknumenorean": ["bnshield"], "arnor": ["kiteshield"],
             "dwarf": ["dwtowershield", "dwshield"], "easterling": ["eastshield"], "variag": ["eastshield"],
             # 0.0.94: Gondor (owner: "gondor only"; both shields at random, "A") and elves (owner: "elves only").
             "gondor": ["gondorshield", "boromirshield"], "elf": ["elfshield"],
             # 0.0.97 (my call, the owner sent the two Haradrim shields without notes): by rank, as their armor goes
             # (infantry, heavy infantry, warlord): the light shield for recruits, the heavy one for warriors and
             # captains. A dict by rank instead of a list.
             "haradrim": {"recruit": ["hdlightshield"], "warrior": ["hdheavyshield"], "captain": ["hdheavyshield"]}}
# The archers' bow (0.0.55): our own simple model (tools/weapons/orc_bow.json, dark wood, leather grip, iron nocks),
# since no bow model was supplied; the owner can send one to replace it. Held in the right hand as vanilla holds bows,
# grip at (0, 0, 8). 0.0.59 (user, 2026-11-03: "update the animations of the bow to be at rest until it is drawn to
# fire. then an animation to draw back and fire"): two items with the same model. The rest bow is in the hand of the
# idling, walking arm. 0.0.61 (user, 2026-11-03: "for the bow do option C", of three holds in
# previews/bow-idle-options.png; 0.0.59's upright hold read as a thin stick in game): carried level at the side, front
# end tipped 20 degrees down, string up, turned 15 degrees so the back end swings clear of the leg, grip in the hand
# (tools/preview/bowrest.py <body> <bow> 20 trail 15: clear of the legs and torso in every idle, walk and sprint
# frame; previews/bow-rest-0.0.61.png). Was upright along the leg: rotation (178.7, -161.1, -104.2). The drawn bow, shown only while drawing and for the first moment of the release (DRAWN_WHILE), has
# the 0.0.55 full-draw transform: stave upright with the string toward the archer (vanilla's bowaim pose). Until
# 0.0.58 the archer held the bow out in front between shots (holdinglanternrighthand), which is gone.
# 0.0.71 (user, 2026-11-04: "why do they still have the test bow. I gave you a json file called orc_bow"): the owner's
# own orc_bow model (86 elements, 37 px, grip at (2.6, 0.9, 8), limbs and string on -Y), with the nine textures it
# names copied from the owner's texture pack (the bundled "Mordor Orc Bow Texture.png" is a packed sheet whose matching
# JSON wasn't sent; pelt and string are vanilla). Same holds as before, re-solved for its grip and string side:
# rest = bowrest.py 20 trail 15 with BOW_GRIP=2.6,0.9,8 BOW_STRING=-1; drawn = 0.0.55's rotation rolled 180 degrees
# about the stave, translated to the new grip.
BOW = {"model": "orc_bow.json", "name": "Orc bow",
       "hand": {"translation": {"x": 0.1628, "y": 0.0973, "z": -0.4936}, "rotation": {"x": -1.9, "y": 176.1, "z": -157.9},
                "origin": {"x": 0, "y": 0, "z": 0}, "scale": WEAPON_SCALE}}
BOW_DRAWN = {"model": "orc_bow.json", "name": "Orc bow", "shape": "bow",
             "hand": {"translation": {"x": 0.2316, "y": 0.1989, "z": -0.4317}, "rotation": {"x": 14.1, "y": 170.1, "z": -168.4},
                      "origin": {"x": 0, "y": 0, "z": 0}, "scale": WEAPON_SCALE}}
# When the drawn bow shows: the whole draw, the first 200 ms of the 450 ms release, while the arm comes down from the
# aim (after that the rest bow fits the lowered arm), and the shove when an enemy is too close to shoot (0.0.60: an
# upright bow bash, where the rest bow pointed forward like a stick). Milliseconds after the animation starts; 0 = while
# it runs. Weapons.cs looks these codes up as the shape animations the game tracks (bowaim, bowhit, hit).
DRAWN_WHILE = {"lotrnpcs-bow-draw": 0, "lotrnpcs-bow-release": 200, "lotrnpcs-bow-attack": 0}
# The string pulled back (0.0.73, user, 2026-11-04: "whenever the bow is drawn back, can the string on it change to a
# pulled back state?"). Measured offline (the bow on the seraph body, its full-draw hold, vanilla bowaim over DRAW_MS):
# the draw hand reaches the string at frame 9 and pulls it straight back, in the string's plane near the grip's middle,
# to y -16.0 at frame 15, where the pose holds. Three bows show the string as two segments from the tips to the apex at
# x 2.2, z 8, each from the frame the hand gets that far: a third (y -8.5, frame 11), two thirds (-12.3, frame 13) and
# the full draw (-16.0, frame 15). The release and the shove show the straight drawn bow (the string snaps back).
DRAW_MS_FOR_POSES = 1100  # = DRAW_MS below (asserted)
BOW_STRING_APEX_X = 2.2
BOW_PULLS = [("bow-pull1", -8.5, 11), ("bow-pull2", -12.3, 13), ("bow-pull3", -16.0, 15)]
BOW_PULL_ITEMS = {name: {"model": "orc_bow.json", "name": "Orc bow", "pull": y, "hand": BOW_DRAWN["hand"]} for name, y, _ in BOW_PULLS}
BOW_POSES = ([{"item": f"lotrnpcs:orcweapon-{name}", "while": {"lotrnpcs-bow-draw": [round(frame * DRAW_MS_FOR_POSES / 16), 0]}}
              for name, _, frame in reversed(BOW_PULLS)]
             + [{"item": "lotrnpcs:orcweapon-bow-drawn", "while": {a: [0, ms] for a, ms in DRAWN_WHILE.items()}}])
# The Misty Mountains archers' bow (0.0.75, the owner's moria_bow.json, packed against "Moria Bow Texture.png"): 47 px
# long, grip at (3.25, 0.8, 8), string on -Y at y -9.2 (deeper than the Mordor bow's -5.8). Same rest and full-draw
# holds as the Mordor bow, moved to this grip (move_grip, the way the Misty Mountains shield was moved in 0.0.71). The
# draw hand is where it is for the Mordor bow, so the pulled string follows it from where it reaches this deeper
# string (frame 11.3 of 16): the apex at x 2.85 (2.2 moved by the grip) and y -10.5, -13.3, -16.1 at frames 12, 13.5
# and 15 (the Mordor bow's hand positions, moved by the grip, read between its measured frames 11, 13 and 15).
MM_BOW_GRIP, ORC_BOW_GRIP = (3.25, 0.8, 8.0), (2.6, 0.9, 8.0)


def move_grip(hand, old_grip, new_grip):
    """A held item's transform with the item moved so new_grip lands where old_grip did (same rotation)."""
    rx, ry, rz = (math.radians(hand["rotation"].get(a, 0)) for a in "xyz")
    ry -= math.pi
    x, y, z = ((o - n) / 16 for o, n in zip(old_grip, new_grip))
    x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
    x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
    y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
    t = hand["translation"]
    return dict(hand, translation={"x": round(t["x"] + x, 4), "y": round(t["y"] + y, 4), "z": round(t["z"] + z, 4)})


MM_BOW = {"model": "moria_bow.json", "atlas": "Moria Bow Texture.png", "name": "Orc bow",
          "hand": move_grip(BOW["hand"], ORC_BOW_GRIP, MM_BOW_GRIP)}
MM_BOW_DRAWN = {"model": "moria_bow.json", "name": "Orc bow", "shape": "mmbow",
                "hand": move_grip(BOW_DRAWN["hand"], ORC_BOW_GRIP, MM_BOW_GRIP)}
MM_BOW_APEX_X = round(BOW_STRING_APEX_X + MM_BOW_GRIP[0] - ORC_BOW_GRIP[0], 2)
MM_BOW_PULLS = [("mmbow-pull1", -10.5, 12), ("mmbow-pull2", -13.3, 13.5), ("mmbow-pull3", -16.1, 15)]
MM_BOW_PULL_ITEMS = {name: {"model": "moria_bow.json", "atlas": "Moria Bow Texture.png", "name": "Orc bow", "pull": y,
                            "apexX": MM_BOW_APEX_X, "atlasName": "mmbow", "hand": MM_BOW_DRAWN["hand"]} for name, y, _ in MM_BOW_PULLS}
MM_BOW_POSES = ([{"item": f"lotrnpcs:orcweapon-{name}", "while": {"lotrnpcs-bow-draw": [round(frame * DRAW_MS_FOR_POSES / 16), 0]}}
                 for name, _, frame in reversed(MM_BOW_PULLS)]
                + [{"item": "lotrnpcs:orcweapon-mmbow-drawn", "while": {a: [0, ms] for a, ms in DRAWN_WHILE.items()}}])
# Each archer race's bow, by item and poses. 0.0.76 (user: "the default bow should be the vanilla longbow, not the orc
# bow"): every race not listed carries the game's longbow, with the game's own hand transform and no string stages.
BOW_OF = {"mordororc": ("lotrnpcs:orcweapon-bow", BOW_POSES), "goblin": ("lotrnpcs:orcweapon-mmbow", MM_BOW_POSES),
          # 0.0.101 game stand-ins: the recurve bow for elves, Easterlings and Haradrim, the simple bow for Dunlendings.
          "elf": ("game:bow-recurve", []), "easterling": ("game:bow-recurve", []), "haradrim": ("game:bow-recurve", []),
          "dunlending": ("game:bow-simple", [])}
DEFAULT_BOW = ("game:bow-long", [])


def pull_string(shape, apex_y, apex_x=None):
    """The model's straight "bowstring" replaced by two segments from its ends to the apex (x apex_x, by default
    BOW_STRING_APEX_X, and z 8)."""
    apex_x = BOW_STRING_APEX_X if apex_x is None else apex_x
    string = next(e for e in shape["elements"] if e["name"] == "bowstring")
    shape["elements"].remove(string)
    y_mid = (string["from"][1] + string["to"][1]) / 2
    half_t = (string["to"][1] - string["from"][1]) / 2
    for name, tip_x in (("bowstring top", string["to"][0]), ("bowstring bottom", string["from"][0])):
        dx, dy = apex_x - tip_x, apex_y - y_mid
        length = math.hypot(dx, dy)
        shape["elements"].append({
            "name": name, "from": [tip_x, round(y_mid - half_t, 4), string["from"][2]],
            "to": [round(tip_x + length, 4), round(y_mid + half_t, 4), string["to"][2]],
            "rotationOrigin": [tip_x, round(y_mid, 4), 8], "rotationZ": round(math.degrees(math.atan2(dy, dx)), 2),
            "faces": copy.deepcopy(string["faces"])})
# Archer animations: draw over DRAW_MS (vanilla bowaim, 16 frames, held at the end), loose (bowhit), and a shove with
# the bow when cornered (the unarmed hit, timed like the weapons). No pose between shots since 0.0.59: the arms idle.
DRAW_MS = 1100
assert DRAW_MS == DRAW_MS_FOR_POSES, "keep the pulled-string timing in step with the draw"
BOW_ANIMS = [
    {"code": "lotrnpcs-bow-draw", "animation": "bowaim", "animationSpeed": round(16 / 30 / (DRAW_MS / 1000), 3),
     "blendMode": "Average", "weight": 0.01, "elementWeight": None},
    {"code": "lotrnpcs-bow-release", "animation": "bowhit", "animationSpeed": 1, "blendMode": "Average", "weight": 0.01,
     "elementWeight": None},
    {"code": "lotrnpcs-bow-attack", "animation": "hit", "animationSpeed": round(7 / 30 / (400 / 1000), 3),
     "blendMode": "Average", "weight": 0.01, "elementWeight": None},
]
# Factions whose NPCs carry these weapons (user: "to be used by the mordor orcs only").
ARMED_FACTIONS = set(WEAPONS_OF)  # Mordor since 0.0.45, Misty Mountains since 0.0.75
# Factions with an archer unit (0.0.55 Mordor; 0.0.69 every orc faction; 0.0.70 user, 2026-11-04: "every faction
# (except hobbits) gets archers."). Same unit, stats, bow and arrows as Mordor's, in the faction's recruit armor; the
# bow is the one stand-in model for everyone until the owner's own bows arrive.
ARCHER_RACES = ["mordororc", "angmarorc", "goblin", "uruk", "gundabadorc", "gondor", "rohan", "dale", "arnor", "haradrim",
                "dunlending", "blacknumenorean", "easterling", "dwarf", "wickeddwarf", "elf", "tormentedelf"]
# A swing moves the arms, torso and head, but hardly the legs, so an orc that attacks while running keeps running.
UPPER_BODY = ["UpperArmR", "LowerArmR", "ItemAnchor", "UpperArmL", "LowerArmL", "ItemAnchorL", "UpperTorso", "Neck", "Head"]
LEGS = ["UpperFootL", "LowerFootL", "UpperFootR", "LowerFootR"]
ATTACK_WEIGHTS = {e: 10 for e in UPPER_BODY} | {"LowerTorso": 3} | {e: 0.5 for e in LEGS}
HOLD_WEIGHTS = {e: 10 for e in ["UpperArmR", "LowerArmR", "UpperArmL", "LowerArmL"]}
WEAPON_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "weapons")
WEAPON_TEXTURE_DIR = os.path.join(WEAPON_DIR, "textures")
WEAPON_ATLAS_DIR = os.path.join(WEAPON_DIR, "atlas")
WEAPON_SOURCE_DIR = os.path.join(WEAPON_DIR, "source")


def _load_bbmodel_converter():
    """tools/bbmodel_to_vs.py, loaded by path (gen runs with python -I, so its folder isn't on sys.path)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("bbmodel_to_vs", os.path.join(os.path.dirname(os.path.abspath(__file__)), "bbmodel_to_vs.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BBMODEL = _load_bbmodel_converter()
# Packed textures live in atlas/. gen also looks in pending/, because the text patch the project keeps between rebases
# can't move PNGs: a texture wired in mid-patch can stay there until the next rebase moves it.
WEAPON_ATLAS_DIRS = [WEAPON_ATLAS_DIR, os.path.join(WEAPON_DIR, "pending")]


def atlas_png(file_name):
    for folder in WEAPON_ATLAS_DIRS:
        if os.path.exists(os.path.join(folder, file_name)):
            return os.path.join(folder, file_name)
    sys.exit(f"weapon texture {file_name} is in none of {WEAPON_ATLAS_DIRS}")


def own_weapon_textures():
    """The user's textures for the weapon models, by the lowercase "game:" path the models name them with."""
    found = {}
    for root, _, files in os.walk(WEAPON_TEXTURE_DIR):
        for name in files:
            if name.lower().endswith(".png"):
                rel = os.path.relpath(os.path.join(root, name), WEAPON_TEXTURE_DIR)[:-4].replace(os.sep, "/")
                found["game:" + rel.lower()] = os.path.join(root, name)
    return found


def hand_transform(grip, rotation, scale=WEAPON_SCALE):
    """The item's tpHandTransform: the grip point lands on the hand's attachment point, after the hand's own 180 degree
    turn and the weapon's rotation, at WEAPON_SCALE. Origin 0, so translation is in the weapon's own block units."""
    import math
    rx, ry, rz = (math.radians(rotation.get(a, 0)) for a in "xyz")
    ry -= math.pi  # the RightHand attachment point's rotationY of -180

    def rot(v):  # the game's Mat4f.RotateByXYZ: z first, then y, then x
        x, y, z = v
        x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
        x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
        y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
        return x, y, z
    # grip: (x, y) on the model's centre plane z = 8, or (x, y, z) (0.0.76).
    gz0 = grip[2] / 16 if len(grip) > 2 else 0.5
    gx, gy, gz = rot((grip[0] / 16, grip[1] / 16, gz0))
    return {"translation": {"x": round(-gx, 4), "y": round(-gy, 4), "z": round(-gz, 4)},
            "rotation": {a: rotation.get(a, 0) for a in "xyz"},
            "origin": {"x": 0, "y": 0, "z": 0}, "scale": scale}


def weapon_anims():
    anims = []
    for a in BOW_ANIMS:
        anims.append(dict(a, elementWeight=HOLD_WEIGHTS if a["elementWeight"] == "hold" else ATTACK_WEIGHTS))
    for name, w in ALL_WEAPONS.items():
        anims.append({"code": f"lotrnpcs-{name}-attack", "animation": w["attack"],
                      "animationSpeed": round(w["impact"] / 30 / (hit_ms(w) / 1000), 3),
                      "blendMode": "Average", "weight": 0.01, "elementWeight": ATTACK_WEIGHTS})
        if w.get("hold"):
            anims.append({"code": f"lotrnpcs-{name}-hold", "animation": w["hold"], "blendMode": "Average", "weight": 0.01,
                          "elementWeight": {e: 10 for e in w["holdElements"]} if w.get("holdElements") else HOLD_WEIGHTS})
    return anims


def weapon_list(weapons=WEAPONS, weights=None):
    """The lotrnpcs:heldweapon behavior's list (weights: name -> weight, 0.0.82; 1 is left out)."""
    return [{"item": w.get("item", f"lotrnpcs:orcweapon-{name}"), "attackAnimation": f"lotrnpcs-{name}-attack"}
            | ({"hitMs": hit_ms(w)} if hit_ms(w) != DAMAGE_AT_MS else {})
            | ({"holdAnimation": f"lotrnpcs-{name}-hold"} if w.get("hold") else {})
            | ({"twoHanded": True} if w.get("twoHanded") else {})
            | ({"weight": weights[name]} if weights and weights.get(name, 1) != 1 else {}) for name, w in weapons.items()]


def held_weapon(faction, rank):
    """The lotrnpcs:heldweapon behavior for an NPC: archers keep their bow; other Mordor orcs pick a weapon and may
    carry the shield. The retired guard and shock types (1.0.4) carry what their plain rank does."""
    if rank == "archer":
        bow, poses = BOW_OF.get(faction, DEFAULT_BOW)
        return {"code": "lotrnpcs:heldweapon", "fixed": True,
                "weapons": [{"item": bow, "attackAnimation": "lotrnpcs-bow-attack"} | ({"poses": poses} if poses else {})]}
    base = BASE_RANK.get(rank, rank)
    prefs = WEAPON_PREFS.get(faction, {}).get(base)
    listed = {name: ALL_WEAPONS[name] for name in prefs} if prefs else WEAPONS_OF.get(faction, {})
    shields = SHIELD_OF.get(faction, [])
    shields = shields.get(base, []) if isinstance(shields, dict) else shields
    if rank == "rider":
        # 1.0.22 (owner, 2026-12-02, after the mounted lineup: "I want all riders to use the spear only as default"):
        # riders carry only their faction's spears (0.0.125 weighted spears x3). Mordor orcs have no spear of their
        # own, so their riders take the orc spear the Misty Mountains and Gundabad orcs carry.
        listed = {n: w for n, w in listed.items() if w.get("attack") == "spearhit" and not w.get("footOnly")} or {"mmspear": MM_WEAPONS["mmspear"]}
        prefs = {n: (prefs or {}).get(n, 1) for n in listed}
    behavior = {"code": "lotrnpcs:heldweapon", "weapons": weapon_list(listed, prefs)}
    if shields:
        behavior["shields"] = [s if ":" in s else f"lotrnpcs:orcweapon-{s}" for s in shields]
    return behavior


def write_weapons():
    own = own_weapon_textures()
    bundled = set()
    items = {**{k: w for k, w in ALL_WEAPONS.items() if "item" not in w}, **SHIELDS, "bow": BOW, "bow-drawn": BOW_DRAWN, **BOW_PULL_ITEMS, "mmbow": MM_BOW, "mmbow-drawn": MM_BOW_DRAWN, **MM_BOW_PULL_ITEMS}
    for name, w in items.items():
        if w.get("shape"):
            # Another pose of an item already written (the drawn bow): only the item, on that item's shape.
            write(f"itemtypes/orcweapon-{name}.json", {
                "code": f"orcweapon-{name}", "class": "Item", "maxstacksize": 1,
                "shape": {"base": f"lotrnpcs:item/orcweapon/{w['shape']}"},
                "attributes": {"handbook": {"exclude": True}},
                "tpHandTransform": w["hand"],
                "guiTransform": {"rotation": {"x": 0, "y": 90, "z": -45}, "origin": {"x": 0.5, "y": 0.1, "z": 0.5}, "scale": 1.2},
            })
            continue
        sheet = None
        if w.get("source"):
            # 0.0.94: converted from the owner's Blockbench project at build time (bbmodel_to_vs), so the text patch
            # carries the model and its embedded texture without a separate PNG.
            shape, sheet = BBMODEL.convert(BBMODEL.load(os.path.join(WEAPON_SOURCE_DIR, w["source"])))
            if w.get("unfight"):
                separate_coplanar(shape["elements"])
            w = dict(w, atlas=w["source"])
        else:
            with open(os.path.join(WEAPON_DIR, w["model"]), encoding="utf-8-sig") as f:
                shape = json.load(f)
        if w.get("atlas"):
            # One texture for the whole model (0.0.65): every face draws from it, whatever the model's own name for it.
            def retexture(elements):
                for e in elements:
                    for face in (e.get("faces") or {}).values():
                        if isinstance(face, dict) and face.get("texture"):
                            face["texture"] = "#atlas"
                    retexture(e.get("children") or [])
            retexture(shape["elements"])
            size = [shape.get("textureWidth", 16), shape.get("textureHeight", 16)]
            # The pulled-string bows share their bow's texture (atlasName).
            atlas_name = w.get("atlasName", name)
            shape["textures"] = {"atlas": f"lotrnpcs:item/orcweapon/atlas/{atlas_name}"}
            shape["textureSizes"] = {"atlas": size}
            dest = os.path.join(A, "textures", "item", "orcweapon", "atlas", atlas_name + ".png")
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if sheet is not None:
                sheet.save(dest, optimize=True)
            else:
                shutil.copyfile(atlas_png(w["atlas"]), dest)
            shape["textures"], textures = {}, shape["textures"]
        else:
            textures = {}
        for key, path in shape["textures"].items():
            if path.lower() in own:
                # Asset paths are lowercase in the game, so the bundled copy is too.
                fixed = "lotrnpcs:item/orcweapon/" + path.lower().split(":", 1)[1]
                bundled.add(path.lower())
            else:
                fixed = WEAPON_TEXTURES.get(path.lower(), path)
                if fixed not in WEAPON_TEXTURES_OK and fixed not in WEAPON_TEXTURES.values():
                    sys.exit(f"{w['model']}: texture {key} = {path} is neither the user's, known good, nor mapped in WEAPON_TEXTURES")
            textures[key] = fixed
        shape["textures"] = textures
        shape.pop("editor", None)
        if w.get("flipDown"):
            def flip_down(elements):
                for e in elements:
                    face = (e.get("faces") or {}).get("down")
                    if isinstance(face, dict) and face.get("uv"):
                        u0, v0, u1, v1 = face["uv"]
                        face["uv"] = [u1, v1, u0, v0]
                    flip_down(e.get("children") or [])
            flip_down(shape["elements"])
        if "pull" in w:
            pull_string(shape, w["pull"], w.get("apexX"))
        write(f"shapes/item/orcweapon/{name}.json", shape)
        write(f"itemtypes/orcweapon-{name}.json", {
            "code": f"orcweapon-{name}",
            "class": "Item",
            "maxstacksize": 1,
            "shape": {"base": f"lotrnpcs:item/orcweapon/{name}"},
            # Only ever shown in an NPC's hand: not in the creative inventory, not in the handbook.
            "attributes": {"handbook": {"exclude": True}},
            "tpHandTransform": w["hand"] if "hand" in w else hand_transform(w["grip"], w["rotation"], w.get("scale", WEAPON_SCALE)),
            "guiTransform": {"rotation": {"x": 0, "y": 90, "z": -45}, "origin": {"x": 0.5, "y": 0.1, "z": 0.5}, "scale": 1.2},
        } | ({"tpOffHandTransform": w["hand"]} if name in SHIELDS else {}))
    # The arrow's shaft, head and fletching (write_arrow) are the owner's textures too. Until 0.0.65 the old weapon
    # models also used them, so they came along with those.
    bundled |= {"game:planks/walnut1", "game:mord/rustiron", "game:cloth/black"} & set(own)
    for path in sorted(bundled):
        dest = os.path.join(A, "textures", "item", "orcweapon", *path.split(":", 1)[1].split("/")) + ".png"
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(own[path], dest)
    write_arrow(bundled)
    unused = sorted(set(own) - bundled)
    if unused:
        sys.exit(f"weapon textures no model uses: {unused}")


def write_arrow(bundled):
    """The archers' arrow (0.0.55): a vanilla-style projectile of our own class (Archery.cs), drawn with the same
    bundled textures as the weapons: a walnut shaft, a rusty iron head and black fletching. It flies tip first along
    +X, as the game turns projectiles."""
    tex = {"shaft": "lotrnpcs:item/orcweapon/planks/walnut1", "head": "lotrnpcs:item/orcweapon/mord/rustiron",
           "fletch": "lotrnpcs:item/orcweapon/cloth/black"}
    for path in ("game:planks/walnut1", "game:mord/rustiron", "game:cloth/black"):
        assert path in bundled, path

    def box(name, f, t, texture):
        return {"name": name, "from": f, "to": t,
                "faces": {k: {"texture": "#" + texture, "uv": [0, 0, 2, 2]} for k in ("north", "east", "south", "west", "up", "down")}}
    write("shapes/entity/npcarrow.json", {"textureWidth": 16, "textureHeight": 16, "textures": tex, "elements": [
        box("shaft", [0, 0.85, 7.5], [14, 1.85, 8.5], "shaft"),
        box("head", [14, 0.6, 7.25], [16.5, 2.1, 8.75], "head"),
        box("fletching up", [0.2, 1.85, 7.95], [3.2, 3.0, 8.05], "fletch"),
        box("fletching down", [0.2, -0.3, 7.95], [3.2, 0.85, 8.05], "fletch"),
        box("fletching side", [0.2, 1.3, 6.8], [3.2, 1.4, 9.2], "fletch"),
    ]})
    physics = {"code": "passivephysics", "groundDragFactor": 1, "airDragFactor": 0.25, "gravityFactor": 0.75}
    write("entities/projectile/npcarrow.json", {
        "code": "npcarrow",
        "class": "LotrNpcsArrow",
        "hitboxSize": {"x": 0.125, "y": 0.125},
        "attributes": {"handbook": {"exclude": True}},
        "client": {"renderer": "Shape", "size": 0.75, "shape": {"base": "lotrnpcs:entity/npcarrow"},
                   "behaviors": [physics, {"code": "interpolateposition"}]},
        # Gone 20 seconds after it was shot, wherever it landed.
        "server": {"behaviors": [physics, {"code": "despawn", "minSeconds": 20}]},
        "sounds": {},
    })


ANIMS += weapon_anims()


def nametag(name):
    return {"code": "nametag", "showtagonlywhentargeted": True, "selectFromRandomName": [name]}


# Archers (0.0.55, user, 2026-11-03: "bring up archer units, primarily for mordor, up to the current spec that the npcs
# are at right now"; "The archers are just an additional unit, they don't have ranks"). Every faction but the Shire since 0.0.70. Same
# seek, melee and hiring as everyone; they shoot from up to 24 blocks out and 20 above or below (0.0.74, user,
# 2026-11-04; was 20 out and 12 up or down), one arrow every 3.1 to 3.9 seconds (a
# 1.1 second draw, then 2 to 2.8 seconds), 3 piercing damage at tier 8 (a warrior's sword hits for 4 at tier 9),
# stop 16 blocks from a target they can see instead of walking up to it, and step back from enemies within 2 blocks (0.0.74, user, 2026-11-04: "step back when they are within 2 blocks"; was 4).
ARCHER_TASK = {"code": "lotrnpcs:shootattack", "priority": 2.6, "slot": 0, "range": 24, "verticalRange": 20, "minRange": 2,
               "damage": 3, "damageTier": 8, "damageType": "PiercingAttack", "drawMs": DRAW_MS, "releaseMs": 450,
               "mincooldown": 2000, "maxcooldown": 2800, "arrowSpeed": 28, "gravityFactor": 0.75, "airDragFactor": 0.25, "dispersionDeg": 2.5,
               # 1.0.39 (check 196): the first shot needn't wait out a between-shots cooldown (vanilla starts every task
               # on mincooldown-maxcooldown unless told otherwise), so an archer looses about 1.1 s after it has a target.
               "initialMinCoolDown": 0, "initialMaxCoolDown": 0,
               "projectileCode": "lotrnpcs:npcarrow", "shootSound": "game:sounds/bow-release",
               "animation": "lotrnpcs-bow-draw", "releaseAnimation": "lotrnpcs-bow-release"}
ARCHER_STAND_OFF = 16
RIDER_WANDER_LEASH = 12
# 0.0.161 (in game 2026-11-17, 151.C3: riders hit the warriors in their path for 37-80 s before an archer came within
# the 24-block seek): a rider looks for archers up to 36 blocks off. Anyone else it still takes only within 24
# (Riders.NonArcherSeekRange, checked in FactionSeek.cs ArcherFirst).
RIDER_ARCHER_SEEK_RANGE = 36


def entity(code, name, extra_attributes, skin_client, skin_server, health=25, armor_tier=0, melee=(3, 1), archer=False,
           sounds=None):
    ai_tasks = [dict(t, damage=melee[0], damageTier=melee[1], damageType="SlashingAttack") if t["code"] == "lotrnpcs:meleeattack" else t
                for t in AI_TASKS]
    # 0.0.147 (checklist 126.1, 2026-11-16: 5 idle Rohan riders were 30-100 blocks off after 70 s; a walking horse
    # covers about 4 blocks a second, so the game's wander legs of up to 30 blocks add up fast): riders wander on a
    # leash, the game's own maxDistanceToSpawn, walking back when farther from where they spawned.
    if "lotrnpcsMounts" in extra_attributes:
        ai_tasks = [dict(t, maxDistanceToSpawn=RIDER_WANDER_LEASH) if t["code"] == "wander" else t for t in ai_tasks]
        ai_tasks = [dict(t, seekingRange=RIDER_ARCHER_SEEK_RANGE) if t["code"] == "lotrnpcs:seekentity" else t for t in ai_tasks]
    if archer:
        ai_tasks = [dict(t, standOff=ARCHER_STAND_OFF) if t["code"] == "lotrnpcs:seekentity" else t for t in ai_tasks]
        ai_tasks.insert(1, ARCHER_TASK)
    return {
        "code": code,
        "class": "EntityAgent",
        "tags": ["humanoid", "habitat-land"],
        "canClimb": True,
        "hitboxSize": {"x": 0.6, "y": 1.85},
        "eyeHeight": 1.7,
        "attributes": extra_attributes,
        "behaviorConfigs": {"controlledphysics": {"stepHeight": 1.1}},
        "client": {
            "renderer": "Shape",
            "size": 1.05,
            "pitchStep": False,
            "shape": {"base": NPC_BODY},
            "texture": {"base": FA_BASE_TEXTURE},
            "behaviors": [
                {"code": "lotrnpcs:repulseagents"},  # 1.0.34: hard bodies through the game's repulse hook (Repulse.cs)
                nametag(name),
                # Right-click talk menu and recruit info (Hireable.cs).
                {"code": "lotrnpcs:hireable"},
                {"code": "controlledphysics"},
                {"code": "interpolateposition"},
                # 0.0.112: the dead body opens to a knife, like a drifter's (BodyLoot.cs).
                {"code": "harvestable", "duration": 2},
            ] + skin_client,
            "animations": ANIMS,
        },
        "server": {
            "behaviors": [
                {"code": "lotrnpcs:repulseagents"},
                nametag(name),
                {"code": "controlledphysics"},
            ] + ([{"code": "lotrnpcs:rankarmor", "tier": armor_tier}] if armor_tier else []) + [
                # Talk menu, hiring and recruit upkeep (Hireable.cs). Before health, so it can cancel friendly fire.
                {"code": "lotrnpcs:hireable"},
                {"code": "health", "currenthealth": health, "maxhealth": health},
                {"code": "taskai", "aiCreatureType": "Humanoid", "aitasks": ai_tasks},
                # 0.0.88 (owner: NPCs "will fling themselves off the edge" of deep pits): right after the AI, so it can
                # stop a step the AI just set (EdgeGuard.cs).
                {"code": "lotrnpcs:edgeguard"},
                # Fights back with its allies when hurt (FactionMember.cs). 0.0.137: after the AI, so its facing (Face) wins
                # over the path follower's turn toward where it walks.
                {"code": "lotrnpcs:factionmember"},
                # 0.0.112 (owner, review Q10): a drifter-style body. The drops list stays empty: lotrnpcs:bodyloot fills it
                # from the config (WildBodyLoot, HiredBodyLoot), so admins can change it without new assets.
                {"code": "harvestable", "duration": 2, "fixedweight": True, "drops": []},
                {"code": "lotrnpcs:bodyloot"},
                {"code": "deaddecay", "hoursToDecay": 3},
                {"code": "floatupwhenstuck", "onlyWhenDead": True},
            ] + skin_server,
        },
        # 1.0.9 (owner: orcs shouldn't grunt like a player): hurt and death from the race's voice in races.json
        # (tools/make_sounds.py makes them from CC0 recordings, 1.0.10), the vanilla player's for a race without one.
        # 1.0.11: "grumble" too, played now and then by src/Grumbles.cs (vanilla's "idle" would play every ~11 s).
        "sounds": {"hurt": "game:player/hurt", "death": "game:player/death", "swim": "game:player/swim"} | (sounds or {}),
    }


# Player Model Lib draws a race model. Each entry: entity code, display name, race ("lotrnpcs:<race>", a key of
# tools/data/races.json, which names the model and the looks the race may have), skin texture for the creative item
# icon, starting gear.
SKINS = "lrc:entity/humanoid/skinparts/"
ORC_SKIN = SKINS + "orc/orcskin8"
# Rank outfits are vanilla armor items, worn through the vanilla gear inventory. Looks only for now:
# armor on NPCs doesn't reduce damage in vanilla, and it isn't dropped on death.
RECRUIT_GEAR = ["game:armor-body-jerkin-leather", "game:armor-legs-jerkin-leather"]
WARRIOR_GEAR = ["game:armor-head-chain-iron", "game:armor-body-chain-iron", "game:armor-legs-chain-iron"]
# Rank strength (user): health scales like drifters (tainted 22, nightmare 40, double-headed 54), no rank armor.
# Melee was tuned in game under Combat Overhaul: slashing, about 0.75, 2 and 3.5 damage per torso hit through
# iron LOTR faction armor (13 slashing resist), and 3, 4 and 7 on an unarmored player.
# 0.0.43 (user, 2026-11-03: "reduce the health of all the npcs by 6"): 22, 34 and 48 (were 28, 40 and 54), and 19
# for the two rankless leftovers (was 25). NPCs already in a world are brought down on load (FactionMember.cs).
# Each entry is (health, rank armor tier, (melee damage, damage tier)); armor tier 0 leaves out lotrnpcs:rankarmor.
RANK_STATS = {"recruit": (22, 0, (3, 8)), "warrior": (34, 0, (4, 9)), "captain": (48, 0, (7, 9)),  # 0.0.153 had 96 and 10.5; 0.0.155 keeps that only against NPCs (Riders.CaptainNpcFight)
             
              # 0.0.55 archers (a unit, not a rank): a warrior's health, a recruit's shove when cornered.
              "archer": (34, 0, (3, 8)),
              # Retired in 1.0.4 (owner, after an outside review: "Remove both"): the 0.0.113 guard and shock classes.
              # Their types stay, hidden, so a world's ones load and become plain warriors or recruits.
              "guard": (43, 0, (3.2, 9)), "shock": (27, 0, (5, 9)),
              # 0.0.117 riders (promoted from the warrior line next to captain): a warrior's numbers; the mount is the gain.
              "rider": (34, 0, (4, 9)),
              "recruitguard": (28, 0, (2.4, 8)), "recruitshock": (18, 0, (3.75, 8))}
# Ranks that wear, carry and offer what another rank does (riders, for gear only: in the code a rider is its own rank,
# Promotion.StatRank; the retired guard and shock types).
BASE_RANK = {"guard": "warrior", "shock": "warrior", "rider": "warrior", "recruitguard": "recruit", "recruitshock": "recruit"}
BRANCH_NAMES = {"guard": "guard", "shock": "shock trooper", "recruitguard": "guard recruit", "recruitshock": "shock recruit"}
RANKLESS_STATS = (19, 0, (3, 1))
CAPTAIN_GEAR = ["game:armor-head-antique-blackguard-damaged", "game:armor-body-antique-blackguard-damaged",
                "game:armor-legs-antique-blackguard-damaged"]
# Gundabad's fallback when its armor mod is missing: the rank outfits without helmets (user: "No helmets").
GUNDABAD_FALLBACK = {rank: [c for c in gear if "armor-head-" not in c]
                     for rank, gear in (("recruit", RECRUIT_GEAR), ("warrior", WARRIOR_GEAR), ("captain", CAPTAIN_GEAR),
                                        ("archer", RECRUIT_GEAR))}
# What each race wears (1.0.4, outside review: armor "needs an easy way" to change and to add factions): the outfits by
# race and rank, the Haradrim's outfits without their armor mod, who always wears a helmet and the hobbits' hats are
# in tools/data/armor.json, with a note on each race's choices. lotrnpcs:startinggear picks one complete outfit at
# random and falls back to the vanilla rank outfit above when an armor mod isn't installed. The owner's choices behind
# them (0.0.35 to 0.0.159) are in that file's notes and this file's git history.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "armor.json"), encoding="utf-8") as f:
    ARMOR = loads(f.read())
FACTION_SETS = ARMOR["armor"]
# Archers wear their race's recruit outfits unless it lists its own (Gondor's Rangers).
for _f in ARCHER_RACES:
    FACTION_SETS[_f].setdefault("archer", [list(st) for st in FACTION_SETS[_f]["recruit"]])
FALLBACK_SETS = {race: {rank: sets for rank in ("recruit", "warrior", "captain", "archer")}
                 for race, sets in ARMOR["armorWithoutMods"].items()}
HATS = ARMOR["hats"]
HOBBIT_GEAR = FACTION_SETS["hobbit"]["recruit"][0]
# Spawning bare-headed (0.0.82, owner's list: "All orcs and uruks can be unhelmed unless otherwise noted"; owner: "all
# units should still have the option to be unhelmeted", so every unit keeps "No helmet" in the looks menu).
ORC_RACES = {"mordororc", "angmarorc", "goblin", "uruk", "gundabadorc"}
HELMET_ALWAYS = {race: set(ranks) for race, ranks in ARMOR["alwaysHelmeted"].items()}


def helmet_optional(faction, rank):
    if faction in ORC_RACES:
        return True
    return rank not in HELMET_ALWAYS.get(faction, set())


# Helmets that also hide beards and mustaches (0.0.81, owner: "beards cannot be worn with these helmets either", the
# Haradrim helmets: veils and a mask over the face). Wildcards, read by lotrnpcs:helmethidehair.
BEARD_HIDING_HELMETS = ["haradrimarmor:armor-head-*"]
# 0.0.96 (owner, 2026-11-07: "with the new gundabad helmet, the ears stick out from the sides"): helmets that also hide
# the ears skin part (orc ears), so they don't poke out of the helmet's sides. Only the owner's Gundabad Helmet.
EAR_HIDING_HELMETS = ["gundabad:armor-head-tierfourplate-gundabadhelmetone-gundabadhelmetone-none"]


def ranks(race, people, model, skin):
    """Recruit, warrior and captain test NPCs of one faction."""
    return [(f"test-{race}-{rank}", f"{people} {BRANCH_NAMES.get(rank, rank)}", model, skin, gear)
            for rank, gear in (("recruit", RECRUIT_GEAR), ("warrior", WARRIOR_GEAR), ("captain", CAPTAIN_GEAR), ("archer", RECRUIT_GEAR),
                               ("guard", WARRIOR_GEAR), ("shock", WARRIOR_GEAR))]


ANGMAR_MEN = ["lotrnpcs:dunlending", "lotrnpcs:blacknumenorean"]
ANGMAR_RECRUITS = ["lotrnpcs:mordororc", "lotrnpcs:dunlending"]

TEST_NPCS = [
    ("test-goblin", "Goblin", "lotrnpcs:goblin", SKINS + "orc/orcskin6", []),
    ("test-mordororc-recruit", "Mordor orc recruit", "lotrnpcs:mordororc", ORC_SKIN, RECRUIT_GEAR),
    ("test-mordororc-warrior", "Mordor orc warrior", "lotrnpcs:mordororc", ORC_SKIN, WARRIOR_GEAR),
    ("test-mordororc-captain", "Mordor orc captain", "lotrnpcs:mordororc", ORC_SKIN, CAPTAIN_GEAR),
    ("test-mordororc-archer", "Mordor orc archer", "lotrnpcs:mordororc", ORC_SKIN, RECRUIT_GEAR),
    ("test-mordororc-guard", "Mordor orc guard", "lotrnpcs:mordororc", ORC_SKIN, WARRIOR_GEAR),
    ("test-mordororc-shock", "Mordor orc shock trooper", "lotrnpcs:mordororc", ORC_SKIN, WARRIOR_GEAR),
    # Angmar (user): their own faction, same stats as Mordor orcs, Angmar armor.
    # 1.0.7 (owner, 2026-11-26: "Angmar captain should use the black numenorean model, since that's what the armor is
    # for"; "make angmar recruits vary between orc and human, then the warriors and captains can both be humans.
    # (wildmen, black numenoreans)"): recruits and archers are half orcs, half Wildmen (LRC's wildmen model; "recruits
    # cannot be black numenoreans"); warriors are Wildmen or Black Numenoreans, captains ("captains black numenoreans only") Black Numenoreans, all with
    # their own race's names. An orc promoted to warrior becomes a Man with new looks.
    ("test-angmarorc-recruit", "Angmar recruit", ANGMAR_RECRUITS, ORC_SKIN, RECRUIT_GEAR),
    ("test-angmarorc-warrior", "Angmar warrior", ANGMAR_MEN, SKINS + "human/blacknumenor/humanskin17", WARRIOR_GEAR),
    ("test-angmarorc-captain", "Angmar captain", ["lotrnpcs:blacknumenorean"], SKINS + "human/blacknumenor/humanskin17", CAPTAIN_GEAR),
    ("test-angmarorc-archer", "Angmar archer", ANGMAR_RECRUITS, ORC_SKIN, RECRUIT_GEAR),
    ("test-angmarorc-guard", "Angmar orc guard", "lotrnpcs:mordororc", ORC_SKIN, WARRIOR_GEAR),
    ("test-angmarorc-shock", "Angmar orc shock trooper", "lotrnpcs:mordororc", ORC_SKIN, WARRIOR_GEAR),
    ("test-uruk", "Uruk-hai", "lotrnpcs:uruk", SKINS + "orc/orcskin9", []),
    # Misty Mountains orcs and Isengard Uruk-hai (user): same ranks and stats as Mordor orcs, their own armor.
    ("test-goblin-recruit", "Misty Mountains orc recruit", "lotrnpcs:goblin", SKINS + "orc/orcskin6", RECRUIT_GEAR),
    ("test-goblin-warrior", "Misty Mountains orc warrior", "lotrnpcs:goblin", SKINS + "orc/orcskin6", WARRIOR_GEAR),
    ("test-goblin-captain", "Misty Mountains orc captain", "lotrnpcs:goblin", SKINS + "orc/orcskin6", CAPTAIN_GEAR),
    ("test-goblin-archer", "Misty Mountains orc archer", "lotrnpcs:goblin", SKINS + "orc/orcskin6", RECRUIT_GEAR),
    ("test-goblin-guard", "Misty Mountains orc guard", "lotrnpcs:goblin", SKINS + "orc/orcskin6", WARRIOR_GEAR),
    ("test-goblin-shock", "Misty Mountains orc shock trooper", "lotrnpcs:goblin", SKINS + "orc/orcskin6", WARRIOR_GEAR),
    ("test-uruk-recruit", "Uruk-hai recruit", "lotrnpcs:uruk", SKINS + "orc/orcskin9", RECRUIT_GEAR),
    ("test-uruk-warrior", "Uruk-hai warrior", "lotrnpcs:uruk", SKINS + "orc/orcskin9", WARRIOR_GEAR),
    ("test-uruk-captain", "Uruk-hai captain", "lotrnpcs:uruk", SKINS + "orc/orcskin9", CAPTAIN_GEAR),
    ("test-uruk-archer", "Uruk-hai archer", "lotrnpcs:uruk", SKINS + "orc/orcskin9", RECRUIT_GEAR),
    ("test-uruk-guard", "Uruk-hai guard", "lotrnpcs:uruk", SKINS + "orc/orcskin9", WARRIOR_GEAR),
    ("test-uruk-shock", "Uruk-hai shock trooper", "lotrnpcs:uruk", SKINS + "orc/orcskin9", WARRIOR_GEAR),
    # Gundabad (0.0.62, work in progress): the Mordor orc body at 0.9 size (user's choice), the bone armor, no helmets.
    # 0.0.63: the Mordor orc with lighter skins (their own model until 1.0.4; now lotrnpcs:mordororc with Gundabad's skins in tools/data/races.json).
    *[(f"test-gundabadorc-{rank}", f"Gundabad orc {BRANCH_NAMES.get(rank, rank)}", "lotrnpcs:gundabadorc", SKINS + "orc/orcskin1", GUNDABAD_FALLBACK[BASE_RANK.get(rank, rank)])
      for rank in ("recruit", "warrior", "captain", "archer", "guard", "shock")],
    ("test-hobbit", "Hobbit Farmer", "lotrnpcs:hobbit", SKINS + "hobbit/hobbitskin1", HOBBIT_GEAR),
    # 0.0.35 (user, 2026-11-02): every faction has recruits, warriors and captains. These replace the unarmored
    # Gondor, Rohan, Dunlending, Easterling and Dwarf test NPCs.
    *ranks("gondor", "Gondor", "lotrnpcs:gondor", SKINS + "human/westernmen/humanskin1"),
    *ranks("rohan", "Rohan", "lotrnpcs:rohan", SKINS + "human/westernmen/humanskin1"),
    *ranks("dale", "Dale", "lotrnpcs:dale", SKINS + "human/westernmen/humanskin2"),
    *ranks("arnor", "Arnor", "lotrnpcs:arnor", SKINS + "human/westernmen/humanskin27"),
    *ranks("haradrim", "Haradrim", "lotrnpcs:haradrim", SKINS + "human/haradrim/humanskin23"),
    *ranks("dunlending", "Dunlending", "lotrnpcs:dunlending", SKINS + "human/westernmen/humanskin1"),
    *ranks("blacknumenorean", "Black Númenórean", "lotrnpcs:blacknumenorean", SKINS + "human/blacknumenor/humanskin17"),
    *ranks("easterling", "Easterling", "lotrnpcs:easterling", SKINS + "human/easterling/humanskin10"),
    # 1.0.30 (owner, 2026-12-09: "variag should be their own faction, but only have the warrior rank at present"): the
    # Variags of Khand, warriors only, on the Easterlings' model, with their weapons and shield and the Rhun mod's
    # Variag Raider armor. No riders, archers or captains; zone groups are all warriors.
    ("test-variag-warrior", "Variag warrior", "lotrnpcs:variag", SKINS + "human/easterling/humanskin10", WARRIOR_GEAR),
    *ranks("dwarf", "Dwarf", "lotrnpcs:dwarf", SKINS + "dwarf/dwarfskin1"),
    *ranks("wickeddwarf", "Wicked dwarf", "lotrnpcs:wickeddwarf", SKINS + "dwarf/dwarfskin3"),
    *ranks("elf", "Wood elf", "lotrnpcs:elf", SKINS + "elf/elfskin1"),
    *ranks("tormentedelf", "Tormented elf", "lotrnpcs:tormentedelf", SKINS + "elf/elfskin11"),
]

# 0.0.117 mounted riders (docs/notes/feverstone-mounts.md; owner, 2026-11-12: Rohan, Gondor, Dale and Arnor on horses,
# Isengard, Mordor, Gundabad and Angmar orcs on dire wolves, elves on elk, dwarves on Teapot's giant boars; the mount
# spawns as part of the unit, and the mod works without the mounts' mods). Each rider type lists the mounts it may get;
# Riders.cs uses the first ones that exist in the world, and offers no rider rank when none do.
HORSES = [f"feverstonewilds:horse-tamed-{g}-{t}" for t in ("quarter", "shire") for g in ("male", "female")]
DIREWOLVES = [f"feverstonewilds:tame-direwolf-{g}" for g in ("male", "female")]
# 0.0.157 (owner: "a caribou sized to a horse, male, and with horns"): a caribou type added to the game's tamed deer by
# tools/patches/caribou-mount.json (seat and gear points on the caribou shape, size 1.45, antlers nearly all year).
CARIBOU = ["game:tameddeer-caribou-male-adult"]
GIANT_BOARS = [f"teapotsgiantboar:tame-giantboar-giant-{t}-male" for t in ("01", "02", "03", "04", "05")]     + [f"teapotsgiantboar:tame-giantboar-giant-{t}-female" for t in ("01", "02")]
MOUNTS_OF = {"gondor": HORSES, "rohan": HORSES, "dale": HORSES, "arnor": HORSES,
             "uruk": DIREWOLVES, "mordororc": DIREWOLVES, "gundabadorc": DIREWOLVES, "angmarorc": DIREWOLVES,
             # 0.0.156 (owner: "misty mountain orcs dont have a rider class"): goblins ride dire wolves too.
             "goblin": DIREWOLVES,
             # 0.0.156 (owner: "add a rider to all of the factions, horses are the default unless otherwise stated"). The
             # Shire has no warriors, so no rider.
             "dunlending": HORSES, "haradrim": HORSES, "easterling": HORSES, "blacknumenorean": HORSES,
             "tormentedelf": HORSES,
             # Wicked dwarves ride giant boars like the dwarves (owner, 2026-11-17).
             "wickeddwarf": GIANT_BOARS,
             "elf": CARIBOU, "dwarf": GIANT_BOARS}
TEST_NPCS += [(code.removesuffix("-warrior") + "-rider", name.removesuffix(" warrior") + " rider", model, skin, gear)
              for code, name, model, skin, gear in list(TEST_NPCS)
              if code.endswith("-warrior") and code.removeprefix("test-").removesuffix("-warrior") in MOUNTS_OF]
# 0.0.154: every faction's recruit has a guard and a shock class (Promotion.RecruitBranches), wearing the recruit's gear.
TEST_NPCS += [(code.removesuffix("-recruit") + "-" + branch, name.removesuffix(" recruit") + " " + BRANCH_NAMES[branch], model, skin, gear)
              for code, name, model, skin, gear in list(TEST_NPCS) if code.endswith("-recruit")
              for branch in ("recruitguard", "recruitshock")]
# Natural spawning (user, 2026-11-02): recruits, warriors and rare captains spawn on the surface inside admin
# zones (/recruits zone) that list their faction, one group every 3 to 5 minutes near a player. SpawnZones.cs does all
# of it, finding the NPC types by these lotrnpcsFaction and lotrnpcsRank attributes; there are no vanilla spawn
# rules, because a vanilla spawn chance can't promise a steady rate (0.0.29 used them).
# The factions (tools/data/factions.json, 1.0.5): their ids, order, sides, stances, tiers and member races. The mod reads
# them from config/lotrnpcs-factions/lotrnpcs.json (FactionRegistry); FACTION_OF maps each NPC code's race part to its
# faction id, read by the faction system from lotrnpcsFaction. The retired tormented elves stay mapped so their hidden
# types still build.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "factions.json"), encoding="utf-8") as f:
    FACTIONS = loads(f.read())["factions"]
for fac in FACTIONS:
    assert fac["side"] in ("free", "shadow", "none"), f"factions.json: {fac['id']} side {fac['side']}"
    assert fac["stance"] in ("aggressive", "defensive"), f"factions.json: {fac['id']} stance {fac['stance']}"
    assert fac["tier"] in ("men", "uruk", "levy", "orc", "goblin", "elf", "dwarf"), f"factions.json: {fac['id']} tier {fac['tier']}"
assert len({fac["id"] for fac in FACTIONS}) == len(FACTIONS), "factions.json: an id appears twice"
FACTION_OF = {race: fac["id"] for fac in FACTIONS for race in fac["races"]} | {"tormentedelf": "tormentedelves"}
write("config/lotrnpcs-factions/lotrnpcs.json",
      [{k: fac[k] for k in ("id", "side", "stance", "tier", "friendlyRaces")} for fac in FACTIONS])
# NPCs whose code doesn't end in their rank. Hobbits have one rank, farmers, which counts as the Shire's recruit rank
# (user, 2026-11-02: "make them recruit equivalent"), so they get recruit stats and Shire zones spawn them.
RANK_OF = {"test-hobbit": "recruit"}
# Left out of the creative menu (user, 2026-11-03: "in the menu there is still basic npcs for uruk hai, goblin, and
# hobbit"). Their entity types stay, so NPCs already in a world keep loading. Hobbits came back in 0.0.42 (user: "put
# hobbits in the spawn menu anyway").
HIDDEN = {"test-goblin", "test-uruk"}
# Taken out (owner, 2026-11-18): the guard and shock classes and the tormented elves. Their types stay, hidden, so NPCs
# of them in a world load and turn into their plain rank or go (PromotionSystem.Retire); nothing spawns them.
RETIRED_RANKS = {"guard", "shock", "recruitguard", "recruitshock"}
RETIRED_FACTIONS = {"tormentedelves"}
HIDDEN |= {code for code, *_ in TEST_NPCS if code.rsplit("-", 1)[-1] in RETIRED_RANKS
           or FACTION_OF.get(code.removeprefix("test-").split("-")[0]) in RETIRED_FACTIONS}


# Names on hire (0.0.54, user, 2026-11-03: "when hired have their name be randomized anyway to names befitting the
# race"). 1.0.8: the lists live in data/names.json (owner's lists of 2026-11-28 replaced the old ones; Gondor and
# Arnor share one, orcs and Uruk-hai share one, goblins keep theirs). Looks.cs picks one at random; hobbits add a
# family name from "hobbitsurname".
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "names.json"), encoding="utf-8") as f:
    NAMES = json.load(f)
HOBBIT_NAMES, HOBBIT_SURNAMES = NAMES.pop("hobbit"), NAMES.pop("hobbitsurname")
# Which list each people uses (the code's race part).
NAMES_OF = {"mordororc": "orc", "angmarorc": "orc", "gundabadorc": "orc", "goblin": "goblin", "uruk": "uruk", "gondor": "gondor", "rohan": "rohan",
            "dale": "dale", "arnor": "arnor", "haradrim": "haradrim", "dunlending": "dunlending",
            "blacknumenorean": "blacknumenorean", "easterling": "easterling", "variag": "easterling", "dwarf": "dwarf", "wickeddwarf": "dwarf",
            "elf": "elf", "tormentedelf": "elf"}


# Spawn item portraits (user, 2026-11-03: "villager esque item profile pictures of the head, some shoulder, and the
# armor the entity is wearing"): Portrait.cs builds them from these specs. Evil factions scowl, the others look resolute,
# hobbits are kind; a race model without that expression shows its first one.
EVIL = {"mordor", "angmar", "mistymountains", "gundabad", "isengard", "dunlendings", "blacknumenoreans", "easterlings", "variags", "haradrim",
        "wickeddwarves", "tormentedelves"}
PORTRAIT_FACE = {f: "angry" for f in EVIL} | {"shire": "kind"}
# Skin parts a race's portrait shows instead of the model's first variant. Without an entry the portrait takes the
# first hair style that isn't bald (Portrait.cs), since a bald head with the model's default pale features read as
# faceless (user, 2026-11-03). Dwarves get a full beard.
PORTRAIT_PARTS = {"dwarf": {"beard": "brd-box20-full"}, "wickeddwarf": {"beard": "brd-box20-full"}}
# 1.0.45: join-card portraits are drawn at full GUI light; these factions' first helmets are much lighter than the
# rest (luminance 125-134 against 79-93, LOTR Art), so their portraits are darkened to match.
PORTRAIT_SHADE = {"blacknumenorean": 0.7, "variag": 0.7}
PORTRAITS = {}
# 1.0.4: each race's Player Model Lib model and the looks it may have (lotrnpcsSkinParts, kept by
# lotrnpcs:presetskinmodel; the looks menu offers only these).
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "races.json"), encoding="utf-8") as f:
    RACES = json.load(f)
# 1.0.49 (owner): no white-grey "wheat" hair on hobbits.
assert "wheat" not in RACES["hobbit"]["parts"]["haircolor"] + RACES["hobbit"]["parts"]["brows"], "races.json: hobbit wheat hair"

for code, name, race_code, skin_texture, gear in TEST_NPCS:
    # 1.0.7: a list of races gives the type several models, one picked at random per NPC (a race listed twice is
    # twice as likely); each keeps its own looks and names (lotrnpcsByModel). The first is the portrait's.
    race_keys = [r.split(":", 1)[1] for r in ([race_code] if isinstance(race_code, str) else race_code)]
    race = RACES[race_keys[0]]
    model = race["model"]
    preset = {"code": "lotrnpcs:presetskinmodel", "skinModel": model}
    by_model = {}
    if not isinstance(race_code, str):
        if len(race_keys) > 1:
            preset["skinModels"] = [RACES[r]["model"] for r in race_keys]
        for r in dict.fromkeys(race_keys):
            by_model[RACES[r]["model"]] = {"parts": RACES[r]["parts"], "names": NAMES[NAMES_OF[r]]}
    skin = [preset, {"code": "PlayerModelLib:ExtraSkinnable"}]
    # The gear inventory goes after Player Model Lib, which swaps in the race model that the gear is added onto.
    # 0.0.80 (owner: "when the helmet is on, hide the hair options underneath"): after the gear, so it can see a helmet.
    # 0.0.81 (owner: "beards cannot be worn with these helmets either"): the Haradrim helmets hide beards and mustaches too.
    client_gear = [{"code": "seraphinventory"}, {"code": "lotrnpcs:helmethidehair", "hideBeardUnder": BEARD_HIDING_HELMETS, "hideEarsUnder": EAR_HIDING_HELMETS}] if gear else []
    faction, _, rank = code.removeprefix("test-").partition("-")
    rank = RANK_OF.get(code, rank)
    base = BASE_RANK.get(rank, rank)
    sets = FACTION_SETS.get(faction, {}).get(base, [])
    # 0.0.78: sets worn only when no set above is complete (the owner's armor mod isn't installed).
    fallback_sets = FALLBACK_SETS.get(faction, {}).get(base, [])
    server_gear = [{"code": "seraphinventory"}, {"code": "lotrnpcs:startinggear", "sets": sets, "items": gear}
                   | ({"fallbackSets": fallback_sets} if fallback_sets else {})
                   | ({"hats": HATS[faction]} if faction in HATS else {})] if gear else []
    # Gear textures go before Player Model Lib, whose texture lookup only knows the race model's own textures.
    gear_textures = [{"code": "lotrnpcs:geartextures"}] if gear else []
    health, armor_tier, melee = RANK_STATS.get(rank, RANKLESS_STATS)
    attributes = {"lotrnpcsFaction": FACTION_OF[faction], "lotrnpcsSkinParts": race["parts"]}
    if by_model:
        attributes["lotrnpcsByModel"] = by_model
    # 1.0.9/1.0.11: the race's sound set, which also picks its grumble lines in chat (Grumbles.cs). A type with
    # several models (Angmar) sounds like its first race, the one its portrait shows.
    voice = race.get("voice")
    if voice:
        attributes["lotrnpcsVoice"] = voice
    if code in HIDDEN:
        attributes["inCreativeInventory"] = False
    if rank in RANK_STATS:
        attributes["lotrnpcsRank"] = rank
    if rank == "rider":
        attributes["lotrnpcsMounts"] = MOUNTS_OF[faction]
    if faction == "hobbit":
        attributes["lotrnpcsNames"], attributes["lotrnpcsSurnames"] = HOBBIT_NAMES, HOBBIT_SURNAMES
    elif faction in NAMES_OF:
        attributes["lotrnpcsNames"] = NAMES[NAMES_OF[faction]]
    # The helmets its owner may choose in the looks menu (0.0.58, user, 2026-11-03: "the helmets only have the switch
    # on and off, not the option to choose the helmet"): every helmet in this type's armor sets. Not the vanilla
    # fallback outfit's, which would sit beside the faction helmets on a server with the armor mods; an NPC in the
    # fallback outfit still gets its own helmet as a choice (Looks.HelmetChoices adds the one worn or kept). Pieces with
    # an @slot (the Easterling captain's coif on the face) aren't helmets.
    # 0.0.76 (user: "Each rank of a faction should have access to the helmets of the ranks beneath it as well as its
    # own rank"): its own first, then the lower ranks'. Archers are promoted recruits and wear recruit sets already.
    # 0.0.112 (owner, 2026-11-09: "follow the prompt for armors to make sure they have the correct helmets whitelisted",
    # "specifically orcs"): orcs and Uruk-hai offer only the helmets the 0.0.82 loadout list gives their own unit (a
    # Black Uruk no longer picks the Raider helmets, an Uruk captain only the General helmets).
    lower = [] if faction in ORC_RACES else {"warrior": ["recruit"], "captain": ["recruit", "warrior"]}.get(base, [])
    all_sets = sets + [st for r in lower for st in FACTION_SETS.get(faction, {}).get(r, [])]
    helmets = list(dict.fromkeys(c for s in all_sets for c in s if "armor-head-" in c and "@" not in c))
    if helmets:
        attributes["lotrnpcsHelmets"] = helmets
        # 0.0.82: whether it may spawn bare-headed (HELMET_ALWAYS); read by Looks.RollHelmet.
        attributes["lotrnpcsHelmetOptional"] = helmet_optional(faction, base)
    PORTRAITS[code] = {"model": model, "skin": skin_texture,
                       "parts": {p: v[0] for p, v in race["parts"].items() if p in ("haircolor", "brows", "eyecolor", "face")}
                                | {"facialexpression": PORTRAIT_FACE.get(FACTION_OF[faction], "determined")} | PORTRAIT_PARTS.get(faction, {}),
                       "sets": sets + fallback_sets, "items": gear, "shade": PORTRAIT_SHADE.get(faction, 1.0)}
    weapons = [held_weapon(faction, rank)] if rank == "archer" or ((faction in WEAPONS_OF or faction in SHIELD_OF or faction in WEAPON_PREFS) and base in ("recruit", "warrior", "captain")) else []
    write(f"entities/{code}.json", entity(
        code, name, attributes,
        [preset] + gear_textures + skin[1:] + [{"code": "PlayerModelLib:EntityTextureSourceBehavior"}] + client_gear + weapons,
        skin + server_gear + weapons + ([{"code": "lotrnpcs:rider"}] if rank == "rider" else []),
        health, armor_tier, melee, archer=rank == "archer",
        sounds={kind: f"lotrnpcs:creature/{voice}/{kind}*" for kind in ("hurt", "death", "grumble")} if voice else None,
    ))

write_weapons()

# The creative tab's order (0.0.71): free peoples, then the Shadow, each faction's units together, recruit to archer.
CREATIVE_FACTIONS = [fac["id"] for fac in FACTIONS] + ["tormentedelves"]
CREATIVE_RANKS = ["recruit", "warrior", "captain", "rider", "archer"]
def _creative_key(code):
    race, _, rank = code.removeprefix("test-").partition("-")
    return CREATIVE_FACTIONS.index(FACTION_OF[race]), CREATIVE_RANKS.index(RANK_OF.get(code, rank))
CREATIVE_ORDER = sorted((c for c, *_ in TEST_NPCS if c not in HIDDEN), key=_creative_key)
assert set(FACTION_OF.values()) == set(CREATIVE_FACTIONS)

write("itemtypes/creature.json", {
    "code": "creature",
    "class": "ItemCreature",
    "maxstacksize": 64,
    "variantgroups": [{"code": "type", "states": [c for c, *_ in TEST_NPCS]}],
    # The plain full-body mesh, shown only if a portrait can't be built.
    "shape": {"base": FA_BODY},
    "texturesByType": {f"*-{c}": {"seraph": {"base": skin}} for c, _, _, skin, _ in TEST_NPCS},
    "behaviors": [{"name": "lotrnpcs:npcportrait"}],
    "attributesByType": {f"*-{c}": {"lotrnpcsPortrait": spec} for c, spec in PORTRAITS.items()},
    # Own creative tab (user): "LOTR NPCs", plus the general tab so the search finds them. The hidden NPCs' items
    # stay registered, so ones already in an inventory don't turn into unknown items.
    # 0.0.71 (user, 2026-11-04: "re-order the creative inventory to have all the units of a faction next to each
    # other, not scattered about"): the game lists a tab by item id, and a world hands out ids in the order variants
    # first appeared (new archers landed at the end). So one variant (the hidden goblin, never shown itself) carries
    # the whole list as explicit stacks, which the tab shows in the order given: CREATIVE_ORDER.
    "creativeinventoryStacksByType": {"*-test-goblin": [{"tabs": ["general", "lotrnpcs"],
                                                         "stacks": [{"type": "item", "code": f"lotrnpcs:creature-{c}"} for c in CREATIVE_ORDER]}]},
    "materialDensity": 600,
    # The portrait mesh is a bust centred in the 1x1x1 item space. The angles are Fantasy Creatures' (whose humanoid
    # spawn items face the same way as ours), turned 25 degrees for a three-quarter view.
    # 0.0.38's bust filled about 60% of the slot at scale 1; 0.0.39 crops it to the head and shoulders and scales up.
    "guiTransform": {"rotation": {"x": 0, "y": -65, "z": -180}, "origin": {"x": 0.5, "y": 0.5, "z": 0.5}, "scale": 1.5},
    "fpHandTransform": {"rotation": {"x": 0, "y": -90, "z": 0}, "origin": {"x": 0.5, "y": 0.5, "z": 0.5}, "scale": 0.6},
    "groundTransform": {"rotation": {"x": 0, "y": -90, "z": 0}, "origin": {"x": 0.5, "y": 0, "z": 0.5}, "scale": 0.6},
})

# How the game names an NPC in death messages and the damage log, such as "killed by a Mordor orc captain".
# Without a "prefixandcreature-" entry it says "a wild animal".
PEOPLE = {"Goblin": "goblin", "Hobbit Farmer": "hobbit farmer"}


def prefix_and_creature(name):
    who = PEOPLE.get(name, name)
    return ("an " if who[0] in "AEIOUaeiou" else "a ") + who


# Talk menu lines (user, 2026-11-02: hire, and "a brief random dialogue when they ask a question"). Original text.
# GuiDialogTalk picks a random numbered line of a kind for the NPC's faction, falling back to the general ones.
# In menu lines {0} is the price, {1} the coin's name, {2} the most recruits a player may lead, {3} the owner,
# {4} how many the player leads now, {5} the most that may follow at a time.
TALK = {
    "talk-opt-hire": "I'd like to hire you. ({0} × {1})",
    "talk-opt-hire-free": "I'd like to hire you.",
    "talk-opt-ask": "I have a question.",
    "talk-opt-follow": "Follow me.",
    "talk-opt-hold": "Hold your position here.",
    "talk-opt-guard": "Guard this area.",
    "talk-opt-guard-shared": "Guard this area for our people.",
    "talk-opt-return": "Go back on watch here.",
    "talk-opt-borrow": "Come with me.",
    "talk-opt-looks": "Let me change how you look.",
    "talk-opt-dismiss": "I don't need you any more.",
    "talk-opt-dismiss-yes": "Yes, you're free to go. (The coins aren't refunded.)",
    "talk-opt-dismiss-no": "On second thought, stay.",
    "talk-opt-bye": "Goodbye.",
    "talk-greet-1": "Well met.",
    "talk-stranger-1": "I don't know you. Move along.",
    "talk-stranger-2": "We don't take orders from strangers.",
    "talk-own-1": "Your orders?",
    "talk-shared-1": "I keep watch here for {3}'s people. Do you need me?",
    "talk-shared-2": "{3} said any of their people may call on me.",
    "talk-own-2": "I'm listening.",
    "talk-others-1": "I serve {3}. Take it up with them.",
    "talk-others-2": "{3} pays me, not you.",
    "talk-stay-1": "As you wish.",
    # The appearance dialog (0.0.54).
    "talk-looks-done-1": "Very well. I'll wear it proudly.",
    "talk-looks-done-2": "Do I look the part now?",
    "talk-looks-done-3": "If it pleases you, it pleases me.",
    "talk-looks-cancel-1": "Back as I was, then.",
    "talk-looks-cancel-2": "No changes? Fine by me.",
    "looks-title": "How {0} looks",
    "looks-name": "Name",
    "looks-rename": "Rename",
    "looks-helmet": "Helmet",
    "looks-toggle": "Switch",
    "looks-on": "On",
    "looks-off": "Off",
    "looks-weapon": "Weapon",
    "looks-weapon-none": "None",
    "looks-variant": "{0} ({1} of {2})",
    "looks-done": "Done",
    "looks-cancel": "Cancel",
    "looks-part-baseskin": "Skin",
    "looks-part-face": "Face",
    "looks-part-eyecolor": "Eyes",
    "looks-part-facialexpression": "Expression",
    "looks-part-ears": "Ears",
    "looks-part-hairbase": "Hair",
    "looks-part-hairextra": "More hair",
    "looks-part-haircolor": "Hair color",
    "looks-part-brows": "Brows",
    "looks-part-mustache": "Mustache",
    "looks-part-beard": "Beard",
    "looks-notyours": "Only the one who hired this NPC can change how it looks.",
    "looks-badname": "A name needs 1 to 24 letters, and may also use spaces, apostrophes and hyphens.",
    "looks-badpart": "That look isn't available for this NPC.",
    "looks-badweapon": "This NPC can't carry that weapon.",
    "looks-nohelmet": "This NPC has no helmet.",
    "looks-badhelmet": "This NPC can't wear that helmet.",
    "looks-helmet-none": "No helmet",
    "looks-shield": "Shield",
    "looks-badshield": "This NPC has no shield.",
    "looks-shieldtwohanded": "The poleaxe takes both hands, so the shield can't go with it.",
    "talk-stay-2": "Good. I'd rather stay.",
    "talk-dismiss-ask": "You're sending me away? The coin you paid stays with me.",
    "talk-hired": "Your coin is good. I'm yours to command.",
    "talk-hired-guard": "Your coin is good. Your band is full, so I'll keep watch here until you call for me.",
    "talk-followfull": "Your band is full. {6} Send someone off first.",
    "talk-full": "You lead as many recruits as anyone can keep in line. {7}",
    "talk-captains-full": "Your band already has as many captains as it can keep. Another would only quarrel with them.",
    "talk-poor": "That's not enough. I want {0} × {1}.",
    "talk-nocoin": "I'd want {0} × {1}, but nobody here has seen such a coin. (An admin can change HireCoin in lotrnpcs-factions.json.)",
    "talk-follow": "Lead the way.",
    "talk-hold": "I'll hold here.",
    "talk-guard": "I'll keep watch over this place.",
    "talk-guard-shared": "I'll keep watch here. Any of your people may call on me.",
    "talk-borrowed": "{3} trusts you, so I'll come. Lead the way.",
    "talk-dismissed": "Farewell, then.",
    # Hired NPCs go by rank, then name (user, 2026-11-03: call hired NPCs by their rank, then
    # their name). {3} here (and {1}/{2} below where noted) is "warrior Gorbag"; Shire hobbits
    # are farmers. Rankless NPCs go by their name alone.
    "title-recruit": "Recruit",
    "title-warrior": "Warrior",
    "title-captain": "Captain",
    "title-archer": "Archer",
    # 0.0.113 promotion-only branches. title-<faction>-guard and title-<faction>-shock name a faction's own.
    "title-guard": "Guard",
    "title-shock": "Shock trooper",
    # 0.0.117: mounted riders.
    "title-rider": "Rider",
    "title-recruitguard": "Guard recruit",
    "title-recruitshock": "Shock recruit",
    "title-shire-recruit": "Farmer",
    "recruit-yours": "Your {3}: {0} in {2} formation, {1} stance",
    "recruit-yours-guard": "Your {1}: guarding their post, {0} stance",
    "recruit-of": "{1}, in the service of {0}",
    "recruit-borrowed": "Following {0} for now",
    "recruit-shared": "Guarding for its owner's group",
    "recruit-yours-borrowed": "Your {1}: lent to {0}",
    "recruit-yours-guard-shared": "Your {1}: guarding their post for your group, {0} stance",
    "order-follow": "following",
    "order-hold": "holding position",
    "order-guard": "guarding",
    # What the owner sees when looking at their recruit. The game draws the orders key next to help-orders, as it
    # is bound (R unless changed).
    "help-talk": "Talk",
    "help-orders": "Hold for orders",
    "recruit-died": "Your {0} has died.",
    # Promotion (0.0.76). {0} the recruit's title and name before, {1} after; in the menu {0} the rank, {1} the price, {2}
    # the coin. talk-promote-* use the talk menu's placeholders ({0} price, {1} coin).
    "recruit-xp": "XP: ({0}/{1})",
    "promote-ready": "Your {0} has earned enough experience to be promoted. Talk to them to promote them.",
    "promote-done": "Your {0} is now {1}.",
    "talk-opt-promote": "Promote to {0} ({1} × {2})",
    "talk-opt-promote-free": "Promote to {0}",
    "talk-promote-poor": "A promotion costs {0} × {1}, and you don't have that much.",
    "talk-promote-nocoin": "A promotion would cost {0} × {1}, but nobody here has seen such a coin. (An admin can change HireCoin in lotrnpcs-factions.json.)",
    # 0.0.113: the promotion screen (Roster.cs). {0} in promote-title is the recruit's title and name; promote-have {0}/{1}
    # XP, {2} coins of {3}.
    "talk-opt-promote-menu": "Promote...",
    "promote-unavailable": "That promotion isn't open to them right now.",
    "promote-title": "Promote {0}",
    "promote-have": "XP {0}/{1}  ·  You have {2} × {3}",
    "promote-health": "Health {0}",
    "promote-damage": "Damage {0}",
    "promote-arrows": "Arrows {0}",
    "promote-withshield": "{0}, always with a shield",
    "promote-leads": "Can become: {0}",
    "promote-last": "The last rank on this path",
    "promote-price": "{0} × {1}",
    "promote-free": "Free",
    "promote-poor": "Not enough coins",
    "promote-captains-full": "Captain places full",
    "promote-button": "Promote",
    "promote-keeps": "The name, looks and orders stay. The armor becomes the new rank's.",
    # 0.0.113: the roster screen. roster-summary {0} recruits, {1} following; roster-where {0} blocks, {1} compass point;
    # roster-away and roster-elsewhere {0} x, {1} z (from the map middle), {2} how long ago.
    "orders-roster": "Roster: all your recruits",
    "roster-title": "Your recruits",
    "roster-summary": "{0} recruits, {1} following you",
    "roster-captains": "Captain places used: {0}",
    "roster-filter-all": "All {0}",
    "roster-filter-following": "Following {0}",
    "roster-filter-guarding": "Guarding {0}",
    "roster-filter-ready": "Ready to promote {0}",
    "roster-filter-away": "Not loaded {0}",
    "roster-col-name": "Name",
    "roster-col-rank": "Rank",
    "roster-col-xp": "XP",
    "roster-col-order": "Order",
    "roster-col-stance": "Stance",
    "roster-col-where": "Where",
    "roster-none": "No recruits here.",
    "roster-borrowed": "Borrowed by {0}",
    "roster-unseen": "Not seen since the update",
    "roster-where": "{0} blocks {1}",
    "roster-away": "Not loaded: last seen {0} / {1}, {2}",
    "roster-elsewhere": "In another place: {0} / {1}",
    "roster-minutes": "{0} min ago",
    "roster-hours": "{0} h ago",
    "roster-days": "{0} days ago",
    "roster-map": "Map",
    "roster-call": "Call",
    "roster-promote": "Promote",
    "roster-dismiss": "Dismiss",
    "roster-dismiss-sure": "Sure?",
    "roster-page": "Page {0} of {1}",
    "roster-lastseen": "(last seen)",
    "roster-mapped": "{0} is marked on your map until you rejoin.",
    "roster-nomap": "The world map isn't available.",
    "roster-gone": "That recruit is no longer yours.",
    "roster-notloaded": "They're too far away to hear you (not loaded).",
    "roster-already": "Your {0} is already following you.",
    "roster-call-full": "Your band is full. Send someone off first.",
    "roster-called": "Your {0} is on the way.",
    "roster-dismissed": "Your {0} has been dismissed.",
    "roster-dismissed-later": "Dismissed. They'll leave your service when their area next loads.",
    "compass-n": "north", "compass-ne": "northeast", "compass-e": "east", "compass-se": "southeast",
    "compass-s": "south", "compass-sw": "southwest", "compass-w": "west", "compass-nw": "northwest",
    # The whitelist menu (0.0.76), opened by /recruits whitelist. {0} in whitelist-more is how many aren't shown.
    "whitelist-title": "Recruit whitelist",
    "whitelist-explain": "Your recruits never attack the players on this list on sight, even when guarding or on the raid stance. They still fight back if one of them hurts you or your recruits.",
    "whitelist-listed": "On your whitelist",
    "whitelist-none": "Nobody yet.",
    "whitelist-remove": "Remove",
    "whitelist-more": "And {0} more. Type /recruits whitelist list to see everyone.",
    "whitelist-add-label": "Add a player",
    "whitelist-add": "Add",
    "whitelist-online": "Or pick a player who is online now:",
    "whitelist-close": "Close",
    # Orders menu (0.0.38, hold R). {0} in orders-title is how many recruits hear the player. Since 0.0.58 the R
    # controls call hired NPCs "recruits" (user, 2026-11-03), and since 0.0.74 everything does (user, 2026-11-04: the
    # mod should not use the old word anywhere).
    "hotkey-orders": "LOTR NPCs: recruit orders (hold)",
    "orders-none": "No recruits of yours are near enough to hear you.",
    "orders-title": "Recruits near you: {0} ({1}, {2})",
    "orders-page-movement": "Movement",
    "orders-page-combat": "Combat",
    "orders-follow": "1. Follow me",
    "orders-hold": "2. Hold position",
    "orders-move": "3. Move there",
    "orders-guard": "4. Guard here",
    "orders-guard-shared": "5. Guard here for my group",
    "orders-formation": "Formation",
    # 0.0.136: combat-page orders after the four stances.
    "orders-retreat": "5. Retreat",
    "orders-charge": "6. Charge (what you look at)",
    "orders-hint": "Scroll or Tab: switch page. Let go of {0} or press Esc to close.",
    "orders-sharedkey": "The recruit orders key {0} is also bound to: {1}. Holding {0} opens the orders menu first, so that won't react to it any more; to keep both, give one of them another key in Settings > Controls.",
    "formation-loose": "Loose",
    "formation-line": "Line",
    "formation-column": "Column",
    "formation-wedge": "Wedge",
    "formation-square": "Square",
    "formation-circle": "Circle",
    "stance-passive": "Passive",
    "stance-defensive": "Defensive",
    "stance-aggressive": "Aggressive",
    "stance-raid": "Raid",
    "stance-desc-passive": "never fight, not even when struck",
    "stance-desc-defensive": "fight only what attacks you or them",
    "stance-desc-aggressive": "attack every enemy they see",
    "stance-desc-raid": "attack every player and creature that isn't allied",
    "cmd-none": "No recruits of yours are near enough to hear you.",
    "cmd-follow": "Recruits following you: {0}",
    "cmd-follow-full": "Recruits following you: {0}. {1} stayed behind because your band is full. {2}",
    "cmd-hold": "Recruits holding position: {0}",
    "cmd-move": "Recruits on the move: {0}",
    "promote-guards": "{0} is promoted, but your ranked places are full, so it guards where it stands. Call it from the roster when a place frees.",
    "roster-band": "Following: {0} of {1} ranked places, {2} of {3} recruit places.",
    "cmd-retreat": "Recruits falling back to you: {0}. They start no fights for {1} seconds.",
    "cmd-charge": "Recruits charging: {0}",
    "cmd-charge-none": "No enemy there to charge. Look at one (up to 48 blocks), or have one near you.",
    "cmd-nofollowers": "None of your followers can hear you. Tell them to follow you first.",
    # Guard here (0.0.44). {1} is GuardRadius from lotrnpcs-factions.json.
    "cmd-guard": "Recruits guarding this spot: {0}. They patrol {1} blocks around it, and on the aggressive or raid stance they attack any player there who isn't a friend of yours (see /recruits whitelist).",
    "cmd-guard-shared": "Recruits guarding this spot for your group: {0}. They patrol {1} blocks around it, and anyone in your groups may talk to them to borrow one.",
    "cmd-notarget": "Look at the ground where they should go.",
    "cmd-toofar": "That's too far away to send them.",
    "cmd-formation": "Formation: {0}",
    "cmd-stance": "Stance: {0} (recruits: {1})",
    # /recruits whitelist (0.0.44): players the owner's recruits never attack on sight. {0} is the player's name.
    # Chat reads text as VTML, so no angle brackets.
    "whitelist-unknown": "Nobody called {0} has played on this server.",
    "whitelist-self": "Your recruits never attack you anyway.",
    "whitelist-already": "{0} is already on your recruits' whitelist.",
    "whitelist-added": "{0} is on your recruits' whitelist now. They won't attack {0} on sight, but they still fight back if {0} hurts you or them.",
    "whitelist-notlisted": "{0} isn't on your recruits' whitelist.",
    "whitelist-removed": "{0} is off your recruits' whitelist.",
    "whitelist-empty": "Your recruits' whitelist is empty. Add a player with /recruits whitelist add [name].",
    "whitelist-list": "Your recruits never attack these players on sight: {0}",
    # /recruits dismissall (0.0.73, user: "make an option in the chat to fire all your recruits"). {0} counts recruits.
    "dismissall-none": "You have no recruits to dismiss.",
    "dismissall-ask": "You have {0} recruits. To dismiss all of them, type /recruits dismissall confirm. Their hire fees aren't refunded.",
    "dismissall-done": "You dismissed all {0} of your recruits. They go back to their own people where they stand.",
    "dismissall-done-later": "You dismissed all {0} of your recruits. {1} of them are far away and will be free the next time someone comes near them.",
    # 0.0.90 follow shares (owner: "Chat would explain it, like room for 1 more orc or 0 more men").
    "room-line": "Room in your band: {0}.",
    # 0.0.91 (owner: players "should be notified how many recruits they have left in their capacity").
    "roster-line": "Room on your roster: {0}.",
    # 0.0.92 join menu (owner: players pick their faction after making a character; once; then admins change it).
    "join-title": "Choose your faction",
    "join-explain": "Pick the people you fight for. Their NPCs treat you as one of their own, you can hire their recruits, and their enemies become yours. You choose once; after that only an admin can change it.",
    "join-followers": "{0} followers",
    "join-follower": "{0} follower",
    "join-total": "{0} total",
    "join-legend": "Followers: how many recruits can walk with you at once. Total: how many recruits you can have in all.",
    "join-bloc-free": "Free Peoples",
    "join-bloc-shadow": "Shadow",
    "join-bloc-other": "Others",
    "join-stance-aggressive": "aggressive",
    "join-stance-defensive": "defensive",
    "join-stance-neutral": "neutral",
    "join-confirm": "Join the {0}? This is permanent: only an admin can change it.",
    "join-yes": "Join",
    "join-back": "Back",
    "join-later": "Decide later",
    "join-none": "There are no factions to join. Ask an admin.",
    "join-done": "You joined the {0}. Their NPCs now treat you as one of their own.",
    "join-reminder": "You haven't joined a faction yet, so every faction's NPCs treat you as a stranger and aggressive ones attack you. Type /recruits join to choose your faction.",
    "join-already": "You are a member of the {0}. Only an admin can change your faction.",
    "join-closed": "The {0} can't be joined from this menu. Ask an admin.",
    "join-unknown": "That faction doesn't exist any more. Open the menu again with /recruits join.",
    "hired-room": "You hired {0}. {1} {2}",
    "limits-dismissed": "Your recruits were over the new limits, so {0} left your service: {1}.",
    "limits-away": "all of them far away",
    "limits-dismissed-later": "{0} more will leave when you next come near them.",
    "limits-returned": "Your band was over the new limits, so {0} borrowed guards went back to keep watch.",
}
# Per faction: greetings for members, what they say when hired, and questions with their answers.
FACTION_TALK = {
    "gondor": (["Well met. The White City needs every sword it can get.", "Hail, friend of Gondor. What brings you here?"],
               "My sword is yours, for Gondor's sake.",
               [("How goes the watch on the eastern border?", "Badly. Fires burn in the mountains at night, and the patrols come back smaller every season."),
                ("What do you think of the horsemen of Rohan?", "Proud, and quick to anger. Still, I'd rather have them beside me than across from me."),
                ("Is the city safe?", "Safer than the fields. The walls have held for an age. Pray they hold another.")]),
    "rohan": (["Hail. The plains are wide, but we see who crosses them.", "You're no stranger to the Mark. Speak."],
              "I'll ride with you, as long as you ride against our foes.",
              [("Where is your horse?", "Grazing where the orcs can't find it. A rider without a horse is half a rider."),
               ("Have you seen orcs on the plains?", "Tracks, mostly. They move by night and burn what they can't carry."),
               ("What worries you most?", "The west. Too many farms near the hills have gone quiet this year.")]),
    "dale": (["Welcome to the lands of Dale. Mind the market, it's busier than it looks.", "A friend of Dale is welcome at our fires."],
             "Pay well and I'll fight well. That's how we do things in Dale.",
             [("How is trade with the dwarves?", "Good, when they're not haggling over every copper. Their toys sell well in the south."),
              ("Is the lake safe?", "Safe enough for fishermen. My grandfather's stories say otherwise, but he liked a tale."),
              ("What news from the east?", "Fewer traders every year, and the ones who come keep looking over their shoulders.")]),
    "arnor": (["Few walk these old roads. Fewer still are friends.", "The North remembers its own. Welcome."],
              "I'll walk your road. I've walked worse.",
              [("Where is the kingdom of Arnor?", "Under your feet. Ruins and barrows now, but we still keep the watch."),
               ("Why do you live in the wilds?", "Someone has to guard the quiet places, and the quiet folk in them. It's thankless work."),
               ("What haunts the old barrows?", "Things that should have stayed buried. Don't sleep near the standing stones.")]),
    "haradrim": (["The sun is hot and my patience is short. But you are one of us. Speak.", "Peace, cousin of the south."],
                 "Gold buys my spear, and your gold is good.",
                 [("What is the desert like?", "Endless. Water is worth more than gold there, and a friend is worth more than water."),
                  ("Have you seen the great war beasts?", "I marched beside one once. The ground shook for a mile around it."),
                  ("Why come so far north?", "Because we were told to. And because the north has rich land for the taking.")]),
    "dunlendings": (["You've the look of the hills. Sit, if you like.", "The hill folk don't forget a friend. Or an enemy."],
                    "I'll fight. The horse-lords owe us blood anyway.",
                    [("Why do you hate the horsemen?", "They took our grazing lands long ago, and they call us wild for wanting them back."),
                     ("Where do your people live?", "In the hills and valleys, in houses of turf and stone. We were here first."),
                     ("Who leads you?", "Whoever the clans follow this year. Lately a voice from a tower has been making promises.")]),
    "blacknumenoreans": (["You stand before the old blood of the West. Be brief.", "A servant of the true lords. Good. Speak."],
                         "My blade and my counsel, at a price. You have paid it.",
                         [("Where do your people come from?", "From the drowned island, long ago. We remember what the others chose to forget."),
                          ("Why do you serve the dark lord?", "Power is power. The kings of the West grew weak, so we chose the stronger master."),
                          ("What do you think of Gondor?", "Our cousins, grown soft and proud. One day they will kneel.")]),
    "easterlings": (["Kin of the east. The road was long, but we're here now.", "Welcome, brother. Share the fire."],
                    "I'll follow you. The east will remember your name.",
                    [("Why did you come west?", "For land, for plunder, for the lord who calls us. Mostly for land."),
                     ("What is your homeland like?", "Wide grass and cold winds. Horse clans and wagon towns. Nothing like these crowded hills."),
                     ("Do you trust the orcs?", "Nobody trusts orcs. We march beside them because we're told to.")]),
    "variags": (["Khand rides with you, then. Speak quickly.", "Another sword for the east. Good. What do you want?"],
                "Pay well and point me at the enemy. That is all a Variag asks.",
                [("Where is Khand?", "South and east of Mordor, where the grass gives way to dust. Hard land breeds hard riders."),
                 ("Are you Easterlings?", "We march beside them, but we are our own people. Ask them, they'll tell you the same."),
                 ("Why fight for the dark lord?", "He pays in land and plunder, and he wins. We go where the winning is.")]),
    "dwarves": (["Hail, friend of the mountain halls. Mind your step, the floor's new.", "A friend of the dwarves! Come, have a drink."],
                "Right then. My axe goes where you go, so long as the pay holds.",
                [("What do you dig for?", "Iron, gold, gems. And the old halls we lost when the deep things woke."),
                 ("Do you get along with elves?", "We trade. We don't share a table. Old grudges run as deep as mines."),
                 ("What's the best ale?", "Whatever's in my mug. Second best is whatever's in yours.")]),
    "wickeddwarves": (["You've a strong arm and a weak conscience. Good. Speak.", "Hah! Another one who knows where the real gold is."],
                      "Coin first, questions never. Lead on.",
                      [("Why did you leave your kin?", "They hoard for the sake of hoarding. We take what we need, from whoever has it."),
                       ("Who do you serve?", "Whoever pays in gold, not promises."),
                       ("Do you miss the great halls?", "Every day. That's why we'll take them back, from whoever sits in them.")]),
    "shire": (["Oh! Good day to you. Mind the garden.", "Well met, neighbour. Lovely weather for it."],
              "Well, I suppose a bit of adventure won't kill me. Probably.",
              [("Where's the best inn around here?", "Depends what you're after: good beer, good gossip or a quiet corner. Every village claims the first."),
               ("Have you seen anything strange lately?", "More big folk on the roads than usual. And riders in dark cloaks asking questions, so they say."),
               ("What do hobbits do all day?", "Garden, eat, visit, eat again. It's a very busy life, thank you.")]),
    "woodelves": (["Well met, friend. The stars are bright tonight.", "You walk among the elves. Be welcome."],
              "I will go with you a while. Our roads lie together, for now.",
              [("How old are you?", "Older than the oaks in this wood, and younger than the hills. Why do mortals always ask that?"),
               ("Will you sail west one day?", "One day. Not yet. There is still beauty here worth guarding."),
               ("What do your songs tell of?", "Of the light that was, and the friends we have lost. Our songs are long, and mostly sad.")]),
    "tormentedelves": (["You... you see clearly. Not like the others. Speak.", "The dark has a voice. You hear it too, don't you?"],
                       "Yes. I'll follow. Better to serve you than the voice in the dark.",
                       [("What happened to you?", "Taken, long ago. Broken, then mended wrong. I don't remember the light any more."),
                        ("Do you remember your kin?", "Faces in water. When I reach for them, they're gone."),
                        ("Why do you fight?", "Because the pain stops while I fight. Only then.")]),
    "mordor": (["What do you want? Make it quick, the boss is watching.", "Another one sent by the Eye. Fine. Talk."],
               "Fine. Point me at something soft and I'll stick it.",
               [("Who do you serve?", "The Eye. Everyone serves the Eye sooner or later. Better to do it willingly."),
                ("What do you eat?", "Whatever isn't fast enough. Don't ask what's in the stew."),
                ("Do you like the Isengard lot?", "The white-hand boys? Too proud by half. They think they're better than us because the sun doesn't bother them.")]),
    "angmar": (["Cold up here, eh? You get used to it. Or you die.", "The iron north has room for you. Speak."],
               "I'll come. Better than freezing in these ruins.",
               [("Who rules here?", "A king in iron, cold as the hills. Don't say his name too loud."),
                ("What happened to the old kingdoms here?", "We happened. Now they're barrows and broken towers, and the dead don't rest."),
                ("Why is it always so cold?", "The wind comes off the northern ice. And something else. It keeps the men away.")]),
    "mistymountains": (["Hss... a friend, is it? Don't get lost in the tunnels.", "You're not dinner, then. Pity. What do you want?"],
                       "Gold and meat, and I'll come. More meat than gold.",
                       [("Where do you live?", "Under the mountains. Miles of tunnels, all dark. We like it dark."),
                        ("Who is your king?", "The big one in the great cave. He's fat, but he's mean."),
                        ("Do you go out in daylight?", "Not if we can help it. The sun burns. Night's for hunting.")]),
    "gundabad": (["You walk the north road and live. Speak, before that changes.", "Gundabad remembers its friends. Not many of them."],
                 "Bones and blood, and I'm yours. Point me at something.",
                 [("Why the bone armor?", "Iron rusts in the snow. Bone doesn't, and it shows what we've done to the ones who wore it."),
                  ("What is Gundabad?", "The mountain in the far north. The dwarves call it theirs. They're wrong."),
                  ("Do you fear the cold?", "The cold fears us. We were born in it.")]),
    "isengard": (["State your business. Isengard doesn't wait.", "Uruk-hai of the White Hand. What do you want?"],
                 "Good. I'll march day or night. Uruks don't tire.",
                 [("Who made you?", "The wizard, in the pits under his tower. We're better than the old orcs. Bigger, stronger."),
                  ("What does the white hand mean?", "That we belong to him. Wear it proud."),
                  ("Why cut down the forest?", "Fuel for the forges. Trees don't fight back. Mostly.")]),
}
# Strangers the Shire won't serve, but won't fight either (the Shire is the only defensive faction by default).
FACTION_STRANGER = {
    "shire": ["I don't know you, and I'll thank you to keep off my lawn.", "Big folk. Hmph. Mind where you put your boots.",
              "Good day. I've nothing to say to strangers, I'm afraid."],
}
for faction, (greets, hired, questions) in FACTION_TALK.items():
    for i, line in enumerate(greets, 1):
        TALK[f"talk-greet-{faction}-{i}"] = line
    TALK[f"talk-hired-{faction}"] = hired
    for i, (question, answer) in enumerate(questions, 1):
        TALK[f"talk-ask-{faction}-{i}"] = question
        TALK[f"talk-answer-{faction}-{i}"] = answer
for faction, lines in FACTION_STRANGER.items():
    for i, line in enumerate(lines, 1):
        TALK[f"talk-stranger-{faction}-{i}"] = line
assert set(FACTION_TALK) == set(FACTION_OF.values()), "talk lines for every faction"
# 0.0.90: each faction's people for the room line ("Room in your band: Mordor orcs 1, Men of Gondor 0.").
FOLK = {
    "gondor": "Men of Gondor", "rohan": "Riders of Rohan", "dale": "Men of Dale", "arnor": "Dunedain of Arnor",
    "haradrim": "Haradrim", "easterlings": "Easterlings", "variags": "Variags of Khand", "blacknumenoreans": "Black Numenoreans", "dunlendings": "Dunlendings",
    "isengard": "Uruk-hai", "mordor": "Mordor orcs", "angmar": "Servants of Angmar", "gundabad": "Gundabad orcs",
    "mistymountains": "Goblins of the Misty Mountains", "woodelves": "Wood elves", "tormentedelves": "Tormented elves",
    "dwarves": "Dwarves", "wickeddwarves": "Wicked dwarves", "shire": "Hobbits",
}
assert set(FOLK) == set(FACTION_OF.values()), "a folk name for every faction"
for faction, folk in FOLK.items():
    TALK[f"folk-{faction}"] = folk

# 1.0.11 (owner: idle NPCs "grumble a noise or something" in chat): when an idle NPC plays its grumble sound, players
# within GrumbleChatRange read one of its voice's lines ("Mordor Orc Snaga Gorbag: *grumbles*"); Grumbles.cs.
GRUMBLES = {
    "orc": ["*grumbles*", "*snorts and spits*", "Hrrgh... my feet ache.", "*mutters in the Black Speech*",
            "Grr... when do we eat?", "*growls at nothing*", "Stinking daylight...", "*belches*"],
    "men": ["*sighs*", "Hmph.", "*clears throat*", "*mutters about the weather*", "Long day...", "*yawns*",
            "*hums a marching tune*", "Quiet out here."],
    "dwarf": ["*grumbles*", "Hrmph.", "*mutters in Khuzdul*", "Too much sky up here.", "*taps the ground, listening*",
              "*grumbles about elves*", "I could use an ale.", "*strokes beard*"],
    "elf": ["*hums softly*", "*sighs*", "*listens to the trees*", "The stars will be bright tonight.",
            "*whispers in Sindarin*", "*hums an old song*", "*watches the horizon*", "Mortals are always in a hurry."],
    "hobbit": ["*stomach rumbles*", "*hums a walking song*", "Is it nearly supper?", "*puffs on a pipe*", "*yawns*",
               "My feet are sore.", "*sighs*", "I could do with a sit down."],
}
GRUMBLE_LINES = 8  # Grumbles.LinesPerVoice
VOICES = {r["voice"] for r in RACES.values() if r.get("voice")}
assert set(GRUMBLES) == VOICES and all(len(v) == GRUMBLE_LINES for v in GRUMBLES.values()), "8 grumble lines for every voice"
TALK["grumble-say"] = "{0}: {1}"
for voice, lines in GRUMBLES.items():
    for i, line in enumerate(lines, 1):
        TALK[f"grumble-{voice}-{i}"] = line

# The creative tab's name is looked up in the game domain (user, 2026-11-03: the tab read "tabname-lotrnpcs").
lang = {"game:tabname-lotrnpcs": "LOTR NPCs", "tabname-lotrnpcs": "LOTR NPCs"}
for code, name, *_ in TEST_NPCS:
    lang[f"item-creature-{code}"] = name
    lang[f"entity-{code}"] = name
    lang[f"prefixandcreature-{code}"] = prefix_and_creature(name)
for weapon, w in {**{k: w for k, w in ALL_WEAPONS.items() if "item" not in w}, **SHIELDS, "bow": BOW, "bow-drawn": BOW_DRAWN, **BOW_PULL_ITEMS, "mmbow": MM_BOW, "mmbow-drawn": MM_BOW_DRAWN, **MM_BOW_PULL_ITEMS}.items():
    lang[f"item-orcweapon-{weapon}"] = w["name"]
lang["entity-npcarrow"] = "Arrow"
lang.update(TALK)
# 1.0.8: the owner's own wording (data/lang-en.json, from their edited en.json of 2026-11-28) replaces the generated
# text key by key. A key here that the mod no longer makes is an error, so renamed keys don't go stale silently.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "lang-en.json"), encoding="utf-8") as f:
    LANG_OWNER = json.load(f)
assert not set(LANG_OWNER) - set(lang), f"lang-en.json keys the mod doesn't make: {sorted(set(LANG_OWNER) - set(lang))}"
lang.update(LANG_OWNER)
write("lang/en.json", lang)
# 0.0.158: names for the caribou our patch adds to the game's tamed deer (in game they showed the raw key), in the
# game's own wording for the elk.
write("../game/lang/en.json", {
    "item-creature-tameddeer-caribou-male-adult": "Tamed caribou (male)",
    "item-creature-tameddeer-caribou-female-adult": "Tamed caribou (female)",
    "item-dead-creature-tameddeer-caribou-male-adult": "Dead tamed caribou (male)",
    "item-dead-creature-tameddeer-caribou-female-adult": "Dead tamed caribou (female)",
    "deathmsg-tameddeer-caribou-*": "Player {0} was killed by a caribou.",
    "creaturegroup-tameddeer-caribou": "Caribou"})

with open(os.path.join(out, "modinfo.json"), "w", encoding="utf-8") as f:
    f.write(dumps({
        "type": "code",
        "modid": "lotrnpcs",
        "name": "LOTR NPCs",
        "version": "1.0.52",
        "description": "Recruits, warriors and captains of every Middle-earth faction. They spawn in admin zones (/recruits zone), "
                       "fight by faction, and can be hired and commanded (talk to them; hold R for orders). Needs LOTR Races "
                       "and Classes (by Dango Dango Dango, Shakgriig and Buggoi) for the race models.",
        "authors": ["Emperorcharizar"],
        "contributors": ["Dango Dango Dango", "Shakgriig", "Buggoi"],
        "dependencies": {"playermodellib": "1.23.8", "lrc": "0.4.1"},
        "side": "Universal",
        "requiredOnClient": True,
        "requiredOnServer": True,
    }))
