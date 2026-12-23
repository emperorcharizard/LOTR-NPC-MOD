# Changelog

## 1.0.53 (2026-12-23)
- The Uruk-hai sword and the Uruk-hai berserker sword no longer have see-through gaps: the berserker sword's two end spikes are solid instead of hollow triangles, and the slit between the Uruk-hai sword's blade and its bright edge is filled. Size, holds, swings and who carries them are unchanged.

## 1.0.52 (2026-12-20)
- New weapon, the Mordor orc hooked gaff: a polearm with a hooked head, held upright before the right shoulder like the orc spear and thrust like it. Mordor orc recruits and warriors may carry it beside their other six weapons. Captains, riders and other factions don't get it.
- The Uruk-hai berserker sword rests about half a block lower: held in the right hand at the right hip with the blade leaning forward and up, instead of upright before the shoulder with the blade a block above the head. Its chop is unchanged.

## 1.0.51 (2026-12-19)
- New weapon, the Uruk-hai sword: a one-handed cleaver. Uruk-hai warriors and captains may carry it beside the falx and the iron spear.
- New weapon, the Uruk-hai berserker sword: two-handed, 2.33 blocks long, held upright before the right shoulder like the elven longsword and swung with the same chop, so no shield goes with it. About 1 in 4 Uruk-hai warriors carry it.
- Uruk-hai recruits, riders and archers are unchanged.

## 1.0.50 (2026-12-19)
- Followers in a Line (and the other formations but Loose) keep their spread at contact: each one's first blow goes to the enemy it was paired with while forming, instead of the whole front turning onto the first enemy that struck one of them or onto the nearest enemy in reach. One hit by a different enemy still fights that enemy back, and one whose enemy died or has MaxAttackersPerTarget attackers still finds another.
- Archers are unchanged.

## 1.0.49 (2026-12-19)
- With the Rhun armor mod: our mod patches the four Rhun helmet shapes to remove the leftover editor elements (a see-through reference body and empty arm markers) that made the game log "did not define a step parent element ... Will not be visible" each time an Easterling or Variag in a Rhun helmet was drawn. The helmets themselves attach to the head as before.
- Hobbits no longer get white-grey (wheat) hair or brows; the other hair colours are unchanged.

## 1.0.48 (2026-12-19)
- Followers standing beside the near end of a narrow bridge (diagonally next to it) step round the corner and cross, instead of standing there. They still never walk off a drop deeper than 4 blocks.
- Followers in a formation other than Loose (Line and the rest) spread their first blows over the enemies, one each where they can, instead of most of them hitting the same enemy. One hit by an enemy still fights back, and MaxAttackersPerTarget still applies.
- Archers are unchanged.

## 1.0.47 (2026-12-19)
Hold fixes from LOTR Art's review of 1.0.42 (owner approved):
- The elven shield stands upright along the left forearm, point down, instead of lying on its side with the point sticking out behind the hip.
- Misty Mountains and Gundabad orcs (and Mordor riders) hold the orc spear upright before the right shoulder between thrusts, instead of level at the hip. The thrust is unchanged.
- The Haradrim curved sword and the Easterling axe are unchanged: checked offline, the sword already rests level and pointing forward like the other swords, and the axe does not pass through the body.

## 1.0.46 (2026-12-19)
- NPCs that traded blows and then lost sight of each other (a wall between them) give up about 5 seconds after they last saw or were hit by the other. Before, being hit kept them chasing for 30 seconds, and every blow traded where they met renewed it, so two enemies either side of a wall walked up and down it.
- Two enemies that meet after chasing round a wall stop and fight there instead of walking on past each other.
- Archers are unchanged.

## 1.0.45 (2026-12-19)
- Guards in the Circle formation each face outward from the centre (before, all faced the way you looked when giving the order). Line, Column, Wedge and Square still face the way you looked.
- Followers cross narrow bridges over deep drops instead of stopping at the edge beside the bridge. They still never walk off a drop deeper than 4 blocks; a formation place over a drop sends them to you instead.
- At the start of a fight, followers each strike the enemy they picked instead of all hitting the nearest one; one hit by another enemy still fights back. The cap on attackers per enemy (MaxAttackersPerTarget) still applies.
- The orders menu's header ("Recruits near you: ...") updates right after you pick a stance or order.
- The Black Numenorean and Variag cards in the join menu are no longer much paler than the others.

## 1.0.44 (2026-12-19)
- Pressing a number key in the talk menu no longer types that number into the appearance menu it opens (pressing 5 renamed a recruit "Skrinakh5"). The Name box only takes typing once you click it.
- Angmar recruits, warriors and captains may carry the Mordor orc poleaxe, a two-handed weapon, so a two-hander can be picked for them in the appearance menu.
- NPCs give up on an enemy they can no longer see about 5 seconds after they last saw it. Before, a fight restarting (a call for help, a new search) reset that timer, so two enemies either side of a long wall walked up and down it for half a minute or more.
- Two enemies that meet in the open, for example at the end of a wall, now walk straight at each other and fight, instead of following their old paths round the wall and passing each other.
- Archers are unchanged.

## 1.0.43 (2026-12-19)
Looks fixes from LOTR Art's review of 1.0.42 (owner approved):
- No rusty ("ruined") or flint weapons any more. Dunlendings carry the wood club or the iron spear; Black Numenorean recruits and warriors the Blackguard blade or their spear; Uruk-hai the falx or the iron spear. NPCs that held a removed weapon pick again when they load.
- Mordor recruits wear Mordor helmets only (no Angmar helmet), in Mordor's red and black; Mordor captains in black as well as red.
- Gundabad recruits wear the Gundabad bone armor or the Northern Orcs medium set with the Northern Orcs medium helmet (was vanilla bear hide with a Mordor helmet).
- Black Numenorean recruits wear the brown set, so they no longer look like Mordor's black.
- Uruk-hai warriors and captains wear the painted sets two times in three.
- Gondor hair no longer comes in indigo dye.
- Gondor, Rohan, Dale and Arnor each have their own share of the Western Men skins: Rohan and Dale the fairer ones, Gondor and Arnor fair to olive.
- Not in this version (the tools that check them are missing on the build PC): the elven shield turned upright along the arm, the Haradrim curved sword resting blade-forward, and spears carried sloped or upright at rest.

## 1.0.42 (2026-12-19)
- Melee blows reach from the front of the body. They were measured from half a body behind the NPC (the game's "ahead" point goes backward), so soldiers had to close in nose to nose and some blows missed an enemy right in front of them. Every melee NPC, riders too, now reaches about 0.6 block farther toward what it faces; swing speed and blow timing are unchanged.

## 1.0.41 (2026-12-19)
- Riders never sit at campfires. A wild rider is put on its mount a moment after it appears, and in that moment it could start camping and then ride to the fire and stand there for up to a minute and a half.
- Archers with no clear shot hold fire. The arrow used to leave from just behind the archer while the shot was checked from just in front, so at the edge of a roof an archer saw a lob, found it blocked when it came to shoot, and fired flat into the wall instead. The arrow now leaves from where the shot is checked, and an archer only looses when the straight line or the lob is clear from where it stands.

## 1.0.40 (2026-12-18)
- Wild NPCs on foot stand about 10 to 30 seconds between wander walks (they used to set off again after about a second). New setting `WanderPauseSeconds` in ModConfig/lotrnpcs-factions.json (default 20; 0 = the game's own short pause).
- A wild NPC that wanders more than JoinFightRange (32 blocks) from where most of its spawn group is walks back to them, then wanders as before. No leash: they still roam, as a group. Recruits, riders and NPCs in a fight are not pulled back.

## 1.0.39 (2026-12-18)
- Archers' lobs over walls now come down on their target. The aim ignored the air slowing the arrow, which over a lob's long flight made every arrow fall about 5 blocks short. Flat shots are a little more accurate too.
- Archers loose their first arrow about a second after they have a target (they used to wait 2-3 s first).
- An archer between shots stays in the fight instead of wandering off, so archers on either side of a wall keep shooting.
- Battle log (testing): arrows that miss are logged too, with how far from the target they landed.

## 1.0.38 (2026-12-18)
- Archers with a wall between them and their enemy now shoot. An archer that had never walked since it appeared couldn't turn (the game sets an NPC's turn speed only when it first walks), so it drew, never faced its target and never loosed. It now turns at the game's usual speed. Lobs over walls (1.0.37) work as intended.

## 1.0.33 (2026-12-09)
Owner: weapons of a kind should be sized alike.
- **One-handed swords:** all about 1.45 blocks. The Haradrim curved sword, Misty Mountains sword and Easterling scimitar are bigger (they were 1.28); the Morgul blade is a little shorter (1.55, was 1.68).
- **Daggers:** 0.8 blocks (the orc dagger was 1.08).
- **One-handed axes and hammers:** about 1.15 blocks (the orc axe was 0.91, the orc hammer 1.02); the Rohirric axe is 1.3 (was 1.56).
- **Spears:** all 2.5 blocks (they ranged from 2.25 to 2.90); the dwarven boar spear stays 2.23 for the shorter dwarves.
- **Shields:** round shields about 1.0 (Boromir's round shield was 0.60); kite and infantry shields about 1.25 (the Black Numenorean shield was 0.99, the Numenorean kite 1.10, the Mordor shield 1.13 (now 1.2), the Misty Mountains shield 1.52); the elven shield is 1.35 (was 1.48).
- **Unchanged:** two-handed weapons already agreed (longswords about 2, polearms about 2.6, the dwarven warhammer 2.1). Bows are unchanged.
- **Elven longsword hold:** the left elbow no longer bends backwards (the solver now keeps elbows to the bends the game's own animations use).

## 1.0.32 (2026-12-09)
- Elves hold the elven longsword upright before them, as in the films (owner's stills): the blade straight up in front of the right shoulder, the right hand just under the guard at the chest, the left hand lower on the long handle by the pommel. It was a forward guard with both hands bunched at the chest.
- Gondor captains' Fountain Guard helmet follows its new name in To Rule Them All: Gondor 0.6.0 (`gondorhelmetfountain-gondorhelmetfountain`; was `gondorhelmetinfantry-gondorhelmetfountain`). With Gondor 0.5.2 their outfit is skipped and captains wear the plain vanilla one; update the Gondor mod.

## 1.0.31 (2026-12-09)
- The Easterling scimitar is bigger (owner: "incredibly small"): 1.43 blocks, was 0.90, the size of the orc scimitar and the Gondor sword. Easterlings and Variags carry it.

## 1.0.30 (2026-12-09)
- New faction: the Variags of Khand (owner), warriors only for now. They're on the Shadow side and aggressive, using the Easterlings' body and looks, weapons (black bronze spear, Easterling scimitar, Easterling axe) and shield, and the Rhun mod's Variag Raider armor. They have no recruits, captains, archers or riders yet; zone groups of Variags are all warriors. Existing server configs take the faction in once, with its Enemies and Allies lines.

## 1.0.29 (2026-12-09)
Owner, on the Easterling axe:
- It is held higher and no longer clips through the legs: the right hand holds the foot of the wrap (it held the top), and the two-handed hold was re-solved with the hands a little higher and the shins kept clear. The butt now ends outside the left leg at knee height.
- The red of its handle wrap is the Rhun armor's red (the maroon of the Easterling armor, shading kept).

## 1.0.28 (2026-12-09)
- Easterlings wear the To Rule Them All: Rhun armor (owner): Clansman for recruits and archers, Warrior for warriors, Warlord for captains. Without the Rhun mod they wear the plain vanilla rank outfits (they wore tin bronze before). Its Variag Raider set is kept for a Variag faction of its own later.
- Works with To Rule Them All: Isengard 0.6.0 (new Uruk-hai armor shapes and textures, same item codes).

## 1.0.27 (2026-12-09)
- The name tags of unhired hobbits and Uruk-hai now carry the new names too ("Hobbit Farmer", "Uruk-hai warrior"): 1.0.26 changed only the item and creature names, and a name tag comes from the NPC type's own name. Unhired NPCs already in a world take their type's current name when they load; named (hired) NPCs keep theirs.

## 1.0.26 (2026-12-09)
Owner:
- Unhired hobbits are called "Hobbit Farmer" (was "Hobbit"); hired, their title stays "Farmer".
- The Uruk-hai names drop "Isengard": "Uruk-hai Snaga", "Uruk-hai Warrior", "Uruk-hai Captain" and so on (all 9 Uruk-hai types). Talk lines and the faction name "Uruk-hai of Isengard" are unchanged.

## 1.0.25 (2026-12-09)
- Rohan and Dale NPCs' game round shield (`game:shield-woodmetal`) shows: it is drawn from its stack's metal and wood, and our NPCs' shield had neither, so it drew as nothing. They now carry it in iron and oak. Seen in the lineup (column 4.7); the kite, dwarf, Easterling and crude shields were fine.

## 1.0.24 (2026-12-09)
- NPC riders' mounts are fully quiet (owner): the dire wolves' and giant boars' growls, howls and attack sounds, which come from their own AI, no longer play. They still move and fight as before.

## 1.0.23 (2026-12-02)
Owner, testing 1.0.22 in the lineup:
- Shields show again on NPCs that load with no weapon (the lineup's shield columns after a restart; also a recruit whose owner took its weapon but left its shield). The client only checked the shield when the weapon changed.
- The Easterling axe's head no longer flickers: its overlapping blade pieces shared face planes (z-fighting), and the parts that clashed are now each a hair thicker (at most 0.03 blocks).
- The elven longsword is bigger (scale 0.8, 2 blocks; was 1.5) and has its own two-handed guard (`elfswordhold`): both hands on the handle before the belly, the right at the handle's middle and the left below it, the blade forward and up with the edge down. It used the Gondor captain's guard, which stood it straight up from the right shoulder with the left hand off the handle. Preview: `previews/elfswordhold-1.0.22.png`.

## 1.0.22 (2026-12-02)
Owner's look over the mounted lineup (1.0.21):
- Riders carry only spears ("I want all riders to use the spear only as default"), their shields unchanged. Mordor orc riders, whose faction has no spear, take the orc spear the Misty Mountains and Gundabad orcs carry. Riders already in a world pick a spear when they next load.
- The game's spears (Combat Overhaul's versions, which put the hand at the butt) are held 43% up the shaft by our NPCs, on foot and mounted, like our own spears. Players keep Combat Overhaul's grip; without Combat Overhaul nothing changes. Client-side, `SpearGrip.cs`.
- The Misty Mountains orc spear is 1.2x bigger (2.7 blocks; it was the smallest).
- The Rohirric spear is held a little lower on the shaft (37% up from the butt, was 43%).
- The Easterling axe has its own two-handed hold, a halberd guard (`halberdhold`): the shaft across the front of the body, head up beyond the right shoulder, blade forward, both hands on the shaft. It used the hammers' shoulder carry. Preview: `previews/halberdhold-1.0.22.png` (solved by `tools/preview/solvehold.py`).

## 1.0.21 (2026-12-02)
- `/recruits weaponlineup riders` (testing, DebugCommands on; owner: "add riders to the recruit lineup command"): every rider type on its mount, one row per rider type and one column per weapon or shield it can hold, standing still with AI off and named "row.column item". Mounts stand 4.5 blocks apart. Rider types with no mount mod installed are left out. `/recruits weaponlineup clear` removes the riders and their mounts.

## 1.0.20 (2026-12-01)
- NPC riders' horses and caribou no longer loop their trot and gallop hoofbeat sounds (owner, after the Armies mod review). The gait's sound loop is stopped on our riders' mounts, alive or dead. Their growls, howls and attack sounds from the dire wolves' and boars' own AI are unchanged.

## 1.0.19 (2026-11-30)
- The Easterling axe is held the right way up (owner): blade below the shaft, turned over like the orc poleaxe.
- The elven longsword is held by the middle of its handle, not near the middle of the whole sword, and turned over so its edge leads (owner).
- Weapon reference sheets updated: `previews/weapon-reference-1.0.19-*.png` (replace the 1.0.17 ones).

## 1.0.18 (2026-11-30)
- Dead NPC mounts fall over instead of freezing standing in a howl or a gallop (owner's screenshot). The saddle and bridle our riders put on their mounts stopped the death animation; a rider's mount now loses its tack when it dies (not dropped), and lies dead like any animal. Bodies that already froze stay as they are until they decay.

## 1.0.17 (2026-11-30)
- The Black Numenorean spear is bigger (owner: "much too small"): 2.9 blocks held instead of 2.17, at the vanilla spears' own scale; now the longest spear (Rohirric 2.44, vanilla iron 2.34).
- Weapon reference sheets (owner): `previews/weapon-reference-1.0.17-seraph.png` (Men and orcs), `-dwarf.png`, `-elf.png` (since 1.0.19: `-1.0.19-`). Each row shows the model alone, coloured from its textures, at the size it is held, then the body holding it idle and attacking, labelled with its item code, in-game name, length and the units that carry it. Made by `tools/preview/weaponcheck.py`.

## 1.0.16 (2026-11-30)
- Testing command `/recruits weaponlineup` (admins, DebugCommands on): one NPC for every body model and every weapon or shield it can hold (97 NPCs, 13 rows), standing still with AI off, riders on foot, rows 8 blocks apart along the nearest compass direction, each named "row.column item" (aim at it) and listed in a chat legend. `/recruits weaponlineup clear` removes them. `tools/preview/weaponcheck.py` renders the same pairs offline.
- Held weapon check of every unit (owner): no weapon or shield out of the hand, inside the body or the wrong size. Two-handed weapons (poleaxes, war hammers, greatswords, elven longswords) rest in their hold pose; the archers' vanilla longbow is held level across the hip.

## 1.0.15 (2026-11-30)
- NPC riders' mounts are silent (owner: "the horse sounds are still on, remove them"): no hurt, death or idle sounds from the horses, dire wolves, giant boars and caribou our riders ride (the Feverstone horse brayed like a donkey at every hit). Other animals, players' own mounts included, keep their sounds; hoofbeats stay. Mounts already in a world go quiet when their rider next rides them.

## 1.0.14 (2026-11-29)
- Riders fight back in crowds (owner: they rode through crowds without attacking; chose "Fight back"). A rider riding for its target (archers first) used to swing at no one else until that target was in reach, even at men hitting it; now it strikes any enemy in reach on the way and keeps its target. Same staging as before (3 Rohan riders v 8 orc warriors with 3 archers behind): 77 rider blows instead of 43, 11 rider-seconds idle instead of 51, 5 kills for 2 riders lost instead of 3 for 3.

## 1.0.13 (2026-11-29)
- NPCs never grumble in combat (owner): not while fighting, not for 30 seconds after they last swung, shot, chased an enemy or were hit, and not while standing in a battle line.

## 1.0.12 (2026-11-29)
- Orcs no longer sound like animals when hit or killed (owner): their hurt and death cries are a man's rough yells, pitched down with a raspy edge, instead of monster-pack growls. The growls stay as their idle grumbles.
- Hurt sounds are quieter (owner: they got annoying): about the vanilla player grunt's loudness, 40% below before; death cries 20% and idle grumbles 30% quieter.

## 1.0.11 (2026-11-29)
- Idle NPCs grumble now and then (owner): about every 2 minutes (a random 1 to 3) an NPC that isn't fighting makes its race's idle noise (orcs growl, snort or belch; Men and dwarves grunt or cough; hobbits and elves sigh), and players within 12 blocks read a line from it in chat, e.g. "Mordor Orc Snaga Gorbag: *mutters in the Black Speech*", at most one line per player every 30 seconds. Eight lines per race. Config: `GrumbleSeconds` (0 = never), `GrumbleChatRange` (0 = no chat lines), `GrumbleChatSeconds`.
- `tools/data/races.json`: each race names its `voice` (orc, men, dwarf, elf, hobbit) instead of sound codes; it picks the hurt, death and grumble sounds and the grumble lines.

## 1.0.10 (2026-11-29)
- The race sounds are real voices now, from CC0 recordings (owner: more lore-accurate): orcs snarl and growl (Tolkien's orcs have harsh, hideous voices); Men use one man's pain and death grunts; dwarves other takes of him pitched down, hobbits pitched up; elves a second, clearer voice. Four hurt and two death clips per set, at the player grunt's loudness. Credits in `CREDITS.txt`.

## 1.0.9 (2026-11-29)
- NPCs cry out like their race when hurt or killed, instead of the vanilla player grunt (owner). Five shared sets: orcs (Mordor, Gundabad, goblins, Uruk-hai), Men (every race of Men), dwarves (with wicked dwarves), elves and hobbits, each with three hurt and two death cries picked at random, about as loud as the player grunt. The sounds are our own, synthesized by `tools/make_sounds.py` (no recordings). Each race names its set in `tools/data/races.json` (`sounds`); a type with several races (Angmar) uses its first race's set; faction packs keep their template's.

## 1.0.8 (2026-11-29)
- New name lists from the owner replace the old ones for Rohan, hobbits (first names; family names unchanged), Haradrim, elves, Easterlings, dwarves, Dunlendings, Dale, Black Numenoreans, Gondor and Arnor (one shared list) and orcs and Uruk-hai (one shared list). Goblins keep theirs. Lists now live in `tools/data/names.json`.
- The owner's lang wording (`tools/data/lang-en.json`) replaces the generated text: title-case unit and weapon names, new rank names (Snaga, Man-At-Arms, Lake Guard, Raider, Warlord, Lord, Sentinel, Warden, Kataphrakt...), Haradrim shown as "Southron", rewritten talk lines and menu texts. Typos fixed: "Gondorianian", "unecessary", "Becuase"; the whitelist remove message reads as a confirmation again.

## 1.0.7 (2026-11-26)
- Angmar captains are Black Numenoreans (the Wight Guard armor is cut for a Man) (owner).
- Angmar recruits and archers are half orcs, half Wildmen; warriors and riders are Wildmen or Black Numenoreans (owner). Each race has its own looks and names. An orc promoted to warrior becomes a Man with new looks (it keeps its name). Units are now "Angmar recruit" and so on, the folk "Servants of Angmar". An NPC type can now list several models (`skinModels` on `lotrnpcs:presetskinmodel`, with per-model looks and names in `lotrnpcsByModel`).
- Gundabad orc recruits wear vanilla bear hide armor, black or brown, with the Mordor Orc Raider helmet (owner; was the Gundabad bone armor).
- Mordor orc captains wear the Gundabad tusked or Gundabad warlord helmet with their red heavy armor (owner).

## 1.0.6 (2026-11-19)
- Rebels (in the 1.0.5 test release) removed: a civil war is a new faction the admin sets players to (owner).

## 1.0.5 (2026-11-19, test release)
- Factions are data: `tools/data/factions.json` lists each faction's id, side, stance, tier and member races, and the mod reads it at start instead of fixed lists in the code (default factions and sides, hire tiers, spawn zone factions, join menu order). Another mod can add a faction file of its own. New config files list the factions in join menu order. No other behaviour change; generated NPC files are identical to 1.0.4.
- Faction packs: a content mod can add a whole faction with one file, `assets/<its id>/config/lotrnpcs-factions/<name>.json`, naming a shipped faction as its template plus its own model, looks, names, armor by rank and mounts. lotrnpcs makes its NPC types and spawn items when the server loads; names come from the pack's lang file. A config file takes in a new pack faction once, on its side. Example pack: `tools/examplepack` (Lindon), built as `lindonnpcs_0.1.0.zip`. A civil war is a pack faction copying the faction's soldiers, with players moved to it by `/recruits faction set`.
- Simple guide: `docs/guide.md`, `docs/lotrnpcs-guide.pdf` and `.docx`.

## 1.0.4 (2026-11-18)
Changes from an outside review of 1.0.3 (owner: "Make it a dependency", "Remove both", "Fix everything else mentioned").
- LOTR Races and Classes is a required mod (`lrc` 0.4.1 in modinfo). Nothing of it is copied any more: most races use LRC's own model (Gondor, Rohan, Dale and Arnor all use `lrc:freepeople`), and what each faction may look like (hair, skin, eyes) is a list of limits in `tools/data/races.json`. Only the goblin, Mordor orc and Uruk-hai bodies are models of ours, made from LRC's with looks it doesn't have. Our weapon animations go onto LRC's bodies by a JSON patch. NPCs saved with an old model take their type's. Zip 2.35 MB to 1.44 MB.
- Guard and shock classes removed (warriors' branches and recruits' classes, and the "change your class" talk option). Existing ones become plain warriors or recruits and keep their XP.
- Tormented elves removed. Existing ones are removed when they load.
- The elves are the Wood Elves (`woodelves`). Config version 36 renames `elves`, keeping its values, and drops `tormentedelves` and the guard and shock values.
- All generated JSON is readable and patchable: short lists on one line, long ones split, blank lines between big sections. The server config is written the same way.
- Armor by race and rank is in `tools/data/armor.json`, with a note per race; `tools/data/README.md` explains the data files and how to add a faction.

## 1.0.3 (2026-11-17)
- Sides: each faction in `lotrnpcs-factions.json` has an `Enemies` line and an `Allies` line. Move a name from one to the other to change a pair; the mod copies it to the other faction. A faction in neither line is neutral. Config version 35.
- Default sides: the Free Peoples (Gondor, Rohan, Dale, Arnor, dwarves, the Shire, elves) are allies, the Shadow (Mordor, Angmar, Misty Mountains, Gundabad, Isengard, Haradrim, Easterlings, Black Númenóreans, wicked dwarves) are allies, and the two are enemies. Dunlendings and tormented elves fight everyone. Old pair entries in `Relations` are dropped once, except alliances with `ShareFriends`.
- Players are safe from NPCs of factions allied to their own, but hire only from their own faction (unless the alliance has `ShareFriends`).
- Wicked dwarf riders ride Teapot's giant boars, like the dwarves.
- Code: plain comments and smaller files; the config notes are regrouped and shorter. No behaviour change.

## 1.0.2 (2026-11-17)
- Retreat: followers start no fight task until it ends, including striking back at whoever hits them; riders drop the enemy they were finishing. Charge still fights. Movement orders' 5 s break-off works the same way.

## 1.0.1 (2026-11-17)
- Every foot soldier's blow lands 400 ms after its swing starts, for every weapon, even if it is hit or turned mid swing (spearmen lost blows when hit). Battle log: `noblow` rows for swings that end without a blow.

## 1.0.0 (2026-11)

First official release. Everything below was built and tested as test builds 0.0.1 to 0.0.168; the per-version history is in `docs/notes/` and `docs/test-checklist.md`.

**Factions and joining**
- 18 factions with their own looks, gear and names; race models bundled from LOTR Races and Classes.
- New players pick a faction from a menu (permanent; admins can change it with `/recruits faction set`).
- Relations in config: ally, neutral or enemy, with shared friends between allies.
- Every faction has the same stats per rank, 3 followers, a roster of 16 and the same prices (equal-stat PvP).

**Hiring, orders and promotion**
- Hire with rusty gears from the talk menu; 3 followers of any rank plus 1 recruit, 16 recruits in all, 1 captain per player.
- Hold R for orders: follow, hold, move, guard (also shared with your group), six formations, four stances, Retreat and Charge.
- Roster window (`/recruits roster`): find, call, promote or dismiss any recruit.
- XP from kills; promotion to warrior, guard, shock trooper, archer, captain or rider. Recruits switch between plain, guard and shock for free.
- Looks menu: rename, helmet, weapon and shield.

**Battles**
- Solid bodies, battle lines for followers in formation, up to 4 attackers on one NPC, hits from behind x1.5, a ±20% spread on hits.
- NPC-v-NPC hits do half damage, so fights last; players take and deal full damage.
- Captains hit harder and take less from other NPCs, but keep normal numbers against players.
- Riders on horses, dire wolves, boars or caribou: charge, strike (x2.5), wheel away, hunt archers first; foot soldiers swing at riders passing through them.
- Archers keep their range and stand their ground on walls.
- Out-of-combat healing; bodies hold a few rusty gears and cloth or leather.

**Spawning and servers**
- Admin spawn zones (`/recruits zone`) with patrol routes, rival groups where factions meet, captains with escorts and the occasional rider.
- Wild NPCs despawn when no one is near or after their lifetime; hired ones never do.
- No recruit starts a fight within 64 blocks of the world spawn.
- Client option to animate far NPCs at a lower rate (`.npcanimlod`) for big battles.
- Testing commands behind `DebugCommands` (off by default).
