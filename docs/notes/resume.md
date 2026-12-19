---
name: resume
description: Where the lotrnpcs work stands and what's next; read first, update before stopping
---

# Update 2026-12-18: 1.0.39 on main. Fixes what LOTR Test found on 1.0.38 at check 196.1: lobs fell about 5 blocks short (the aim ignored the game's air drag; it now flies the game's own curve), the first arrow waited out a 2-2.8 s cooldown (removed, about 1.1 s after a target now), archers between shots could stop "fighting" and wander out of range of an enemy behind a wall (kept fighting until the next search), and the battle log now writes misses ("arrow ... missed", landing distance in the damage column). Archers still don't walk round walls (owner, 2026-12-18). Details in lotrnpcs-0113.md 1.0.39. Next: re-run 196.1, 196.4 and 196.5 in game when the owner says the PC is free. Ask before `--publish`.

# Update 2026-12-18: 1.0.38 on main and in Mods (game closed, not launched). Fixes check 196.1 (LOTR Test's run of 1.0.37: archers behind a wall never shot). Cause: the shoot task's turn speed came from the path traverser, which is 0 until the NPC first walks; an archer that picked a lob target before ever walking never faced it. Fix Archery.TurnRadPerSec, offline tests added. Details in lotrnpcs-0113.md 1.0.38. Next: re-run 196.1 and the new 196.4 in game when the owner says the PC is free, then 192-196. Ask before `--publish`.

# Update 2026-12-18: handoff check, no code change. Main is still 1.0.37 (commit 1288ef4); the owner's PC clone matches it, with nothing uncommitted after the Dec 12 push. This repo is the source of truth: the old claude.ai project docs (claude/HANDOFF.md, claude/THREADS.md, lotrnpcs-handoff.zip, the patch workflow) stop at 0.0.97 and are superseded. New account on claude.ai: its cloud machine may not reach the .NET SDK download, so build on the owner's Windows PC instead (see docs/handover/README.md, "Starting on a new account"). Next is unchanged: launch and test checklist 192-196 when the owner says the PC is free. Ask before `--publish`.

# Update 2026-12-12: 1.0.37 on main and in Mods (game closed). Owner approved features 1, 4, 5, 6, 7, 8 of the list in lotrnpcs-0113.md 1.0.34; 4 and 7 were already built. Done: 1 repulse hook (1.0.34, src/Repulse.cs, checklist 193), 5 camp life (1.0.35, src/Camp.cs, checklist 194), 6 cheaper sight checks (1.0.36, FactionSeek.SeenInSearch, checklist 195), 8 arcing archer shots (1.0.37, Archery lob, checklist 196). All approved features done; none checked in game. Next: launch and test 192-196. 192 (weapon sizes) still unchecked. Ask before `--publish`.

# Update 2026-12-09: 1.0.33 on main and in Mods (game closed, not launched): weapons and shields of a kind sized alike (table in gen_testnpcs.py RESIZED), elf longsword hold with natural elbows. Checklist 192.

# Update 2026-12-09: 1.0.32 on main and in Mods (game closed, not launched: owner said "do not test in game yet"). Elves hold the longsword upright (film stills); Gondor captain helmet renamed for gond 0.6.0; the 5 held-back mod updates installed (old zips in Mods-old). Checklist 191 for the next launch.

# Update 2026-12-09: 1.0.31 on main and installed: Easterling scimitar 1.43 blocks (was 0.90). Held-back mod updates checked (lotrnpcs-0113.md): PML 1.26.1, CO 0.18.10, Synergy 1.1.25 safe; Feverstone 3.3.0 likely (check dire wolf riders); gond 0.6.0 renames the Fountain Guard helmet our Gondor captains wear (armor.json needs the new code). None installed yet.

# Update 2026-12-09: 1.0.30 on main and installed: the Variags of Khand, a warriors-only Shadow faction (Easterling model, weapons and shield, Rhun Variag Raider armor). Checklist 189. Mod update checker: `python tools/modupdates.py --all` (2026-12-09: the 7 safe updates installed, old zips in Mods-old; waiting on the owner: gond 0.6.0, playermodellib 1.26.1, combatoverhaulfork 0.18.10, feverstonewilds 3.3.0, synergy 1.1.25).

# Update 2026-12-09: 1.0.29 on main and installed: Easterling axe held higher (no leg clipping), wrap in the Rhun red. Checklist 188. Next: a Variag faction with only the warrior rank (owner).

# Update 2026-12-09: 1.0.28 on main: Easterlings in Rhun armor (rhun0.1.0 and iseng0.6.0 installed in the test world, iseng0.5.1 in Mods-old). Checklist 187. Variag set reserved for a future Variag faction (owner). Owner asked about automatic mod update checks (idea: script on the mod DB API).

# Update 2026-12-09: 1.0.27 on main and installed (1.0.26 renamed only lang text; 1.0.27 renames the name tags too and refreshes old NPCs)
Owner: wild hobbits are now "Hobbit Farmer", and the Uruk-hai names drop "Isengard" (lang-en.json overrides). Checklist 186. Ask before `--publish` (owner said "Not yet" for 1.0.25).

# Update 2026-12-09: 1.0.25 on main and INSTALLED in the test world
Owner tested 1.0.24 in the lineups: riders spear-only, grips, Misty Mountains spear, Rohan grip, Easterling halberd hold and axe flicker, elven longsword, quiet rider wolves/boars all pass (182.3, 183.3, 183.4, 184.1-184.9). 184.7 found that Rohan/Dale's game round shield (shield-woodmetal) never showed on NPCs: fixed in 1.0.25 (ShieldStack gives it iron and oak), checklist 185. Owner passed the race sounds and grumbles by ear the same day (176.1-176.4, 177.1). Open: 184.3 (player spear grip), 176.5-176.7, 177.3-177.5, 179, 180.5/180.6, 181.2, 182.1/182.2, 185.2. Ask before `--publish`.

# Update 2026-12-02: 1.0.23 on main (1.0.22 installed): shields on weaponless NPCs after reload, Easterling axe flicker, elven longsword bigger with its own two-handed guard (184.7-184.9)

# Update 2026-12-02: 1.0.22 (installed in the test world)
Owner's lineup review: riders spear only, Combat Overhaul spears gripped 43% up for NPCs (SpearGrip.cs), bigger Misty Mountains spear, Rohan spear held lower, Easterling axe's own two-handed halberd hold. Checklist 184. Install with tools/game/restart.ps1 when the owner is ready.

# Update 2026-12-02: 1.0.21 on main (built, not installed: the owner's game was running)
`/recruits weaponlineup riders` stands every rider type on its mount, one row per rider type, a column per weapon/shield (owner asked). Not run in game yet: checklist 183. Install with tools/game/restart.ps1 when the owner is done playing.

# Update 2026-12-09: 1.0.24 on main (not installed; 1.0.22 is in the test world). Built in the race-sounds session as "1.0.21" on top of 1.0.23 and relabelled 1.0.24
NPC riders' mounts fully quiet: entity sounds (1.0.15), gait loops (1.0.20), and now their AI tasks' sounds (dire wolf/boar growls, howls, attacks) cleared by QuietMounts.Mark. Open: 182 by ear, 180.5/180.6, 181.2, 176/177/179. Next idea from the Armies review: the ICustomRepulseBehavior repulse hook. Ask before `--publish`.

# Update 2026-12-01: 1.0.20 on main, INSTALLED in the test world 2026-12-02 (1.0.18 removed from Mods)
Our riders' horses and caribou no longer loop trot/gallop hoofbeats (QuietMounts patches EntityBehaviorGait's gait sound loop). Armies 1.0.0 reviewed for ideas: docs/notes/armies-mod-review.md (next candidate from it: the ICustomRepulseBehavior repulse hook). Open: 182 by ear, 180.5/180.6, 181.2, 176/177/179. Ask before `--publish`.

# Update 2026-11-30: 1.0.19 on main (not installed; 1.0.18 is in the test world)
Easterling axe turned over (x 180, like the orc poleaxe); elven longsword gripped mid-handle (x 9) and turned over (x 270). Reference sheets now previews/weapon-reference-1.0.19-*.png. Owner asked for no in-game check of this one. Open: 180.5/180.6 owner's look, 181.2, sounds by ear. Ask before `--publish`.

# Update 2026-11-30: 1.0.18 on main and installed
Dead NPC mounts no longer freeze standing: the tack (saddle, bridle from PutOnTack) blocked the death animation; RiderSystem takes it off on death (Riders.TakeOffTack). Verified with dire wolves (checklist 181). Open: 181.2 other mounts, 180.2/180.5 weapon looks, 176/177/179 sounds by ear. Ask before `--publish`.

# Update 2026-11-30: 1.0.17 on main and installed in the test world
Black Numenorean spear 2.9 blocks (scale 0.8, was 2.17). Weapon reference sheets in previews/weapon-reference-1.0.17-*.png (model picture, code, name, length, units, idle and attack). Open: owner checks the sheets (180.5) and the spear by eye; 176/177/179 sounds by ear. Ask before `--publish`.

# Update 2026-11-30: 1.0.16 on main, held weapon check (installed in the test world)
Owner asked for a check of all held weapon positions. New testing command `/recruits weaponlineup [clear]` (DebugCommands) stands one NPC per body model and weapon/shield (97, 13 rows, name tag "row.column item"); offline renders by `tools/preview/weaponcheck.py`. Walked every row: nothing out of the hand. Open: owner's own look (180.2). Vanilla longbows stay level at the hip (owner: "Keep them level", 180.3). Also open: 176/177/179 (sounds by ear). Ask before `--publish`.

# Update 2026-11-30: 1.0.15 on main, silent NPC mounts
Owner: "the horse sounds are still on, remove them". Our riders' mounts make no entity sounds (`QuietMounts` in Riders.cs, Harmony prefix on Entity.PlayEntitySound, watched attribute lotrnpcsQuietMount). 178.2 passed in game on 1.0.14 (40-NPC crowd, all 10 riders fought). Checklist 179. Next: owner listens (176, 177, 179), then ask before `--publish`.

# Update 2026-11-29: 1.0.14 on main and INSTALLED in the test world (not released)
Riders strike any enemy in reach while their focus (archers first) is out of reach (`Riders.StrikesOther`, owner chose "Fight back"); before, they waited and rode through crowds without swinging. In game: rider blows 77 v 43, idle 11 v 51 rider-seconds, same staging. Checklist 178 (178.2 is the owner's crowd case). Includes 1.0.13 (no grumbling in combat) and the 1.0.10-1.0.12 sounds. Next: owner tests riders in a crowd and listens to the sounds (176, 177), then ask before `--publish`.

# Update 2026-11-29: 1.0.13 on main (not released, not installed; 1.0.12 is installed)
No grumbling in combat or for 30 s after it, or in a battle line (`InCombat`). Owner also reported (same day): riders ride through crowds of NPCs and won't attack (wild riders); fixed in 1.0.14.
**Incident 2026-11-29 22:46:** the owner's hired Angmar captain Karanzôr (entity 13693) followed the player through /tp to that staging and was killed by the Dunlendings. Lesson: before spawning enemies, check for the player's followers near the player (`/entity find e[range=40,alive=true]`, look for FollowOwner) and stage far from them, or have them guard first. Body near 2400 6 400.

# Update 2026-11-29: 1.0.12 on main (not released)
Owner: no animal hurt sounds, hurt sounds quieter. Orc hurt/death are now HaelDB's vocalist-3 yells at -3 semitones with a rasp (make_sounds.py `RASP`); loudness hurt 0.03, death 0.04, grumble 0.025 (was 0.05/0.05/0.035). Checklist 176.1/176.4 reworded. Next: owner listens in game, then ask before `--publish`.

# Update 2026-11-29: 1.0.11 on main, idle grumbles (not released, not installed)
Owner: idle sounds like the races plus chat lines. Idle NPCs grumble about every 2 min (`src/Grumbles.cs`, config GrumbleSeconds / GrumbleChatRange / GrumbleChatSeconds), playing the race's grumble clips and sending players within 12 blocks a line like "Mordor Orc Snaga Gorbag: *grumbles*" (8 lines per voice, gen_testnpcs.py GRUMBLES). races.json now names a `voice` per race. INSTALLED in the test world 2026-11-29 and checked by Claude: chat lines work in all five voices (177.2); sounds not checked by ear. Checklist 176 and 177.1/.3-.5 open. Next: owner listens in game, then ask before `--publish`.

# Update 2026-11-29: 1.0.10 on main, race sounds from CC0 recordings (not released, not installed)
Before listening to 1.0.9's synthesized set, the owner asked for more lore-accurate sounds ("do the hybrid"): `tools/make_sounds.py <folder>` now cuts, pitches and levels CC0 recordings (orc: Ogrebane and rubberduck growls; men/dwarf/hobbit: thebardofblasphemy's grunts at 0/-3/+4 semitones; elf: HaelDB's clearer voice at -2), 4 hurt + 2 death per set, credited in tools/CREDITS.txt. Details in lotrnpcs-0113.md 1.0.10. Next: owner listens (checklist 176), then ask before `--publish`.

# Update 2026-11-29: 1.0.9 on main, race hurt and death sounds (not released, not installed)
Owner picked five shared sets (orc, men, dwarf, elf, hobbit) and "make them yourself": `tools/make_sounds.py` synthesizes them (formant voice, no recordings) into `tools/sounds/creature/<set>/hurt1-3.ogg, death1-2.ogg`, committed; races.json `sounds` names each race's set, entity() in gen_testnpcs.py uses it (vanilla player sounds without one), build.py copies tools/sounds and fails on a missing lotrnpcs: sound. Defaults taken for the brief's questions 3-6: hurt and death only, packs inherit, Angmar types use their first race's set, no cooldown. Not heard in game yet: checklist 176. Next: owner listens (176) and says which sets to change (tweak SETS in make_sounds.py and rerun it); ask before `--publish`.

# Update 2026-11-29: 1.0.8 on main, GitHub test release v1.0.8 (not installed)
Owner sent All_Names.json and an edited en.json and chose "replacements, not merges". Names: tools/data/names.json (gen_testnpcs.py loads it; Gondor+Arnor share a list, orcs+Uruk-hai share one, goblins and hobbit surnames unchanged, duplicate "Ulf" in Dale dropped). Lang: tools/data/lang-en.json holds only the keys the owner changed (638) and overrides the generated text at the end of gen; a key the mod no longer makes fails the build. Edit wording THERE, not in gen_testnpcs.py, or the override hides the change. Typos fixed (Gondorianian, unecessary, Becuase, whitelist-removed). Offline tests pass. Checklist 175.

# Update 2026-11-26: 1.0.7 on main (not released)
Owner's look changes: Angmar recruits half orcs / half Wildmen, warriors Wildmen or Black Numenoreans, captains Black Numenoreans (types can list several models: skinModels + lotrnpcsByModel); Mordor captains wear Gundabad tusked or warlord helmets; Gundabad recruits vanilla bear hide armor + Mordor raider helmet. Untested in game (checklist 174). Owner will send name additions and a lang file.

# Where we are (updated 2026-11-18: 1.0.4 RELEASED on GitHub (from an outside review, see first entry); 1.0.1 (blow timing fix) installed in the test world, not released. Open: Gondor now beats Mordor 4/4 in equal 9 v 9s (was Mordor 3/3 on 0.0.168); owner sign-offs on hiring, menus, looks, two players, optional mods; the server without LRC)

**1.0.5 in progress (2026-11-19, on main e925638 (fast-forward from the session branch), test zip + lindonnpcs_0.1.0.zip in /mnt/project-files/lotrnpcs/1.0.5/, NOT installed or tested in game; GitHub test releases v1.0.5 and v1.0.6 (rebels removed; owner "publish as 1.06") published 2026-11-19; 1.0.6 INSTALLED on the owner PC 2026-11-19 (1.0.4 moved to %APPDATA%\\VintagestoryData\\Mods-old; Lindon pack not installed) from the owner PC, https://github.com/emperorcharizard/LOTR-NPC-MOD/releases/tag/v1.0.5, with lindonnpcs_0.1.0.zip): custom factions.** Owner asked how admins could add factions with new races and armor; scope doc https://claude.ai/artifact/Uvq1d7XGwGL9fc5NtfDyx2; owner card: "Other server admins too" = step 1 then step 2. Step 1 done: `tools/data/factions.json` -> `config/lotrnpcs-factions/lotrnpcs.json`, read by `FactionRegistry` at server start; DefaultFactions, sides (DefaultLines), FactionTiers.Of, SpawnZones.Factions, Join order/sections read it (generated NPC files identical to 1.0.4; tests pass). Step 2 BUILT (FactionPacks.cs, example tools/examplepack -> releases/lindonnpcs_0.1.0.zip; offline tests only, needs the in-game check 173): faction packs, JSON-only mods with `assets/<pack>/config/lotrnpcs-factions/*.json` whose NPC types lotrnpcs builds at load by cloning a template faction's types (IAssetManager.Add before ModRegistryObjectTypeLoader, ExecuteOrder 0.2, server only); needs an in-game spike. Old config files take in pack factions once (FactionConfig.AddNewFactions, AddedFactions). Rebels were built then REMOVED the same day (owner: "remove the faction command and just keep it as current to make a new faction in the config, the admin sets them to that faction"): a civil war = a new faction (a pack with template gondor) plus /recruits faction set. Checklist 173. Owner also asked for a simple updated PDF of code + config instructions once done.

**1.0.4 (2026-11-18, RELEASED on GitHub https://github.com/emperorcharizard/LOTR-NPC-MOD/releases/tag/v1.0.4 at 4a876be, owner chose "Publish v1.0.4 now"; NOT installed in the test world):** outside review of 1.0.3 (probably an LRC author; owner: "3. Make it a dependency. 5. Remove both. Fix everything else mentioned", "Be sure to do what they mentioned with the reformatted jsons", "Break up wordy sections with blank space"). (1) LRC required (modinfo `lrc` 0.4.1): NPCs use LRC's models directly (gondor/rohan/dale/arnor share lrc:freepeople), faction looks are limits in `tools/data/races.json` (attributes.lotrnpcsSkinParts, kept by lotrnpcs:presetskinmodel's `Looks.KeepInLimits` after PML randomizes; looks menu via `Looks.PartsFor`); only lotrnpcs:goblin/mordororc/uruk stay ours (`tools/lrc_models.py`, refs stay lrc:); weapon animations by JSON patch `patches/lrc-body-animations.json`; old lotrnpcs:<race> models remapped on load (`IsRetiredModel`); `ModelConfigs.Find` locates LRC model files (freepeople-char.json). PML facts from IL: RandomizeSkin runs in ActuallyInitialize only when appliedParts is empty; ApplyTraitAttributes returns early without a characterClass, so LRC traits don't touch NPCs. (2) guard/shock retired: types still generated hidden; `PromotionSystem.Retire` 1 s after load makes them warrior/recruit. (3) tormented elves retired: despawned on load. (4) elves -> woodelves, config v36 migration. (5) JSON via `tools/jsonfmt.py`, config via `SpacedConfig`. (6) armor in `tools/data/armor.json` (+ README with add-a-faction steps). Zip 1.44 MB. Checklist 172. Next: owner installs LRC + 1.0.4 and tests 172 (in-game check of the LRC models is the risky part). Releases are made from the owner's PC (cloud gets 403); 4a876be made generated files UTF-8 for Windows builds.

**1.0.3 (2026-11-17, installed on the owner's PC, GitHub release v1.0.3 at tag a31424b):** config and code legibility (owner chose "Comments + split big files": Factions.cs and Hiring.cs split by topic, comments rewritten to plain what/why with history left to docs/notes and CHANGELOG, config #Instructions regrouped). Sides: each faction has `Enemies` and `Allies` lines (config v35, `FactionDef.Enemies/Allies`, written on one line by `OneLineList`); allies win if either lists the other, a name in neither line is neutral, and SetConfig rewrites both factions' lines to match (`LinesChanged` -> file stored). Defaults: Free Peoples allied, Shadow allied (incl. wicked dwarves), Dunlendings and tormented elves enemies of all (owner card). Players are safe from allied factions' NPCs (`PlayerSide.AlliedTo`) but hire only their own (owner card). Wicked dwarf riders on giant boars. v34 files drop old Relations entries except ShareFriends alliances. Checklist 171. Next: owner tests checklist 171.

**0.0.156 (2026-11-16):** owner tested 154.1/154.2 by hand (work), then asked for one hire option and a "Let me change your class" page in the own menu; built, not installed. Owner also reported a broken shield texture on a Misty Mountains guard recruit (screenshot: kite shield with noisy black/white pattern).

**2026-11-16 later (0.0.150-0.0.155):** owner's rider role: beat 2 warriors, lose to a captain, harass archers. Riders at a warrior's numbers (0.0.150), go for archers and hit them x2 (0.0.151/152), captains x1.5 dealt / x0.5 taken against NPCs only (0.0.155; 0.0.153's 96/10.5 reverted because players in iron/steel must be able to kill captains). In game: 1 rider beat 2 warriors; 3 riders beat 5 warriors + 3 archers 5-0 (archers first); captain beat rider on 0.0.153 and 0.0.155. 0.0.154 guard and shock recruits (hire menu + free "Train as"), untested in game: computer use can't hold right-click to open the talk menu, so the owner tries 154.1-154.4. Checklist 151 has every faction pair with a rank pairing (owner asked). Open: rider price (51, worth ~30), invisible iseng dunlendinghelmetheavier2 on Dunlending captains (empty step-parent in the Isengard mod's shape; drop it from gen picks?).

**2026-11-16, riders (owner target "3 riders should beat 5-7 warriors"):** 0.0.149 (1.5x) still won 3 v 6 6-0 and 3 v 8 8-0 with no rider lost; 148.1 (horses gallop) passed. 0.0.150 sets RiderScale 1.0 (a warrior's numbers on a horse); next: test 150.1 (3 v 6, 3 v 8), set Synergy's activation range back ON, then ask the owner about the rider price (51, now worth about 30).

**2026-11-16, release work (release doc https://claude.ai/artifact/EzQti2A9DBbNxvuea6Vp9e):** 0.0.143 rider test done (143.1 partly met: out-of-reach Dunlending swings 55-65%, were 71-79%). 0.0.144 (`Riders.GoneByBlow`, replaces Outrunning: foot soldiers predict the rider's place at the blow from the horse's motion) built, not installed; next: install it, run 144.1 twice with Synergy's activation range off, then the release doc's step 3 groups.

**Latest build:** 0.0.124 (idle wild allies within JoinFightRange, 32, join a fight in hops, `CallIdleAllies`; 0.0.123 used 16) on top of 0.0.122: wild NPCs fight without battle lines (`WildBattleLines`, false by default; recruits in formation keep lines), 0.0.120/0.0.121 pairing removed (owner chose "Back to 0.0.119 fighting"). In game (17:51): Dunlendings 24-2, only 24 of 38 orcs fought (0.0.123: 27, 26-10); 14 orcs stayed alive and never joined, so the call range isn't the cause (see lotrnpcs-0113.md 0.0.124). 0.0.121 (pair by position) ran 28-0 to the Dunlendings and is superseded. Before it, 0.0.119, GitHub release v0.0.119. Commits up to `1a1c32e` and later doc commits on `main`.

**Recent work (full details in `lotrnpcs-0113.md`):**
- 0.0.118: a battle line counts as met when another line of its side within 24 blocks has met (`SideMetNear`).
- 0.0.119 (owner: "only if they are set in the same formation"): idle allies of the same side and formation join a forming line (`Rally`, "joinLine" notify). In game, whole armies now form one long line before contact, and 60 of 64 NPCs fought (40 before).

- 0.0.120: Rally asks before adding (`WouldRally`), and after contact members pair with the enemy nearest their slot, at most 2 per enemy (`Pair`), for the 110.1 blob. In game (17:10): blob NOT fixed, Dunlendings 27-7, new line-met-front idle; see the 0.0.120 section of lotrnpcs-0113.md.

**Owner's goal for battles (2026-11-13, after the 0.0.121 run), read before more line work:** these are still wild NPCs. The goal is NOT long lines fighting each other, only no giant blob of units; two ranks would be fine. The current line movement looks very choppy. Each test should show what changed from the last one, so compare runs with the same staging.
Later (owner): "I just want combat to be as smooth as possible and as optimized lag wise as possible." Next test to try needs no code: `BattleLines: false` and `MaxAttackersPerTarget: 2` in ModConfig/lotrnpcs-factions.json (the BattleSpacing cap, second ring and push in Battle.cs already exist), same 38 v 26 staging, both armies spawned before the log starts.
And (owner): "not too many conflicting paths": one system decides where a fighting NPC walks (not line slot vs pairing vs rally vs surround spot pulling against each other).

**0.0.125 (riders, owner 2026-11-13):** a seated rider skips its walk, run and idle animations (`Riders.IsLegAnimation`, via `AnimationManager.OnStartAnimation` in `EntityBehaviorRider`), so only the game's seat pose (rideelk, started by `EntityAgent.doMount`) moves its legs; riders weight spears x3 (`held_weapon` in gen_testnpcs.py); `MountedExtraReach` 1 block (was 0.5). Checklist 125: in game they sit and hold spears, but wandered off and parked in fights.
**0.0.126:** the mount walks unless the rider's task moves at `Riders.RunTaskSpeed` (0.029) or more (seek, hide, running follow), so wandering riders stop galloping out of Synergy's range; in a fight a standing mount walks in to `CloseInDistance` (2.5) of its enemy. Checklist 126, not yet in game.

**Owner, 2026-11-13 evening:** fine with a blob if it makes fights simpler; the one requirement is that NPCs never pass through each other (solid bodies). Lag research doc: https://claude.ai/artifact/3KeDXfgY6VNmL21Z75dF9s (proposed 0.0.127: wild NPCs skip line/surround code, a hard contact rule replacing repulseagents between our NPCs, idle scan 2.5 s). Waiting on the owner's go.

**Owner, 2026-11-14 (supersedes the no-blob goal above):** "I am now fine with the blob if that makes fights simpler, my only request is that the mobs dont intersect each other, like they have a solid surface that doesnt let other npcs phase through", plus: research the laggiest parts of the mod. Findings and plan: the 2026-11-14 section of `lotrnpcs-performance.md`.

**0.0.127:** NPC gear leaves out its tiny pieces on the client (`src/GearDetail.cs`, `.npcgeardetail on|off|<size>`, client config StripTinyGearDetail / TinyGearSize 0.5). Only about 1% of gear elements at 0.5 (gear-pieces.md 4b); bench it and try 1 or 1.5 by eye. Checklist 127, not yet in game.

**Balance (owner, 2026-11-13 late):** chose "Leave balance as it is" after 0.0.129's 38 v 26 from single spawn spots went 26-21 to the goblins (matches the sim; equal coin is close to even; Uruk-hai ~0.58, dwarves ~0.44 left as they are). Stage future battle tests with each army on one spot. Latest build 0.0.129 (archers ignore join calls when they can shoot, 0.0.128; every NPC starting a fight calls idle allies, 0.0.129). 0.0.127 gear-detail strip showed no measurable FPS gain.

**0.0.130:** riders' health and damage are the warrior's times (captain price / warrior price)^0.82 (about 2.2; they cost a captain's price), and NPCs have hard bodies (`KeepApart`, 0.7 blocks, half the overlap each tick). Checklist 130, not yet in game.

**0.0.131:** a fighting rider's mount stands and turns to its target within 3.5 blocks or while swinging (0.0.130 riders lost hits because the horse walked on during the swing); the battle log writes such lost blows as `nocontact`. 0.0.130 in game: riders 0-3 and 4-3 v 10 Dunlendings, goblins 26-14 v Dunlendings, solid bodies cost nothing in the bench. Checklist 131, not yet in game.

**0.0.132:** a mounted rider keeps its melee target (focus) while it lives within 6 blocks; the mount steers by it. 0.0.131 in game: contact fixed (0 nocontact), riders 1-3 v 10 Dunlendings, hits spread. Owner choosing a charge, about 3x stats, or riders as they are. Checklist 132, not yet in game.

**0.0.134:** packaging only: duplicate race skins bundled once, JSON packed without indentation (2.62 -> 2.09 MB zip, 16 -> 8.6 MB unpacked). Checklist 134.

**0.0.133:** riders charge and wheel away (owner's choice): with a focus 5-16 blocks off they gallop at it, a blow at a gallop is a charge hit (x2 damage, knockback), they ride on 7 blocks and wheel back; boxed in they stand and fight; orders bound the ride-out. 0.0.132 in game: focus works, 3 and 5 kills but riders still lose 3 v 10. Checklist 133, not yet in game (owner: don't test yet).

**0.0.135 (owner: "Equal stats, everyone 3"):** every faction has the Men's per-rank numbers, 3 followers, roster 16 and the Men's prices (the prices were the coordinator's call); riders 2.24x everywhere; NpcVsNpcDamageMultiplier 0.5 halves NPC hits on non-players so fights last longer; config version 31 moves shipped values. Checklist 135, not yet in game. Next queued: 0.0.136 retreat and charge orders.

**0.0.136:** Retreat and Charge on the orders menu's combat page (keys 5 and 6): Retreat = drop fights, come back, no new fights for RetreatSeconds (10); Charge = run at the enemy looked at (48 blocks; else nearest the point; else nearest you within 24), fight like Aggressive out of formation for up to 30 s (ends 5 s after the last enemy within 16). Checklist 136, not yet in game.

**0.0.137:** hits from the 120-degree rear cone do 1.5x (BackHitMultiplier, BackArcDegrees); fighting NPCs face the nearest enemy within 6 blocks while they move and step back at a walk with the walkback animation (factionmember now runs after the AI). Checklist 137, not yet in game.

**Riders (owner, 2026-11-14):** "Leave the ladder as it is": riders stay 76 / 8.83, not counted toward the captain limit; better ranks just cost more.

**0.0.138:** one captain per player (MaxCaptains 1, config v32 from RosterPerCaptain); bands of 3 any-rank followers plus 2 recruit-only places (RecruitExtraFollowers); a promoted follower past the ranked places guards and stays on the roster. Checklist 138, not yet in game.

**0.0.139:** riders strike while charging (mount holds straight at the target until the blow, at most 0.6 s; no swing-sync wait when mounted; ride-out turns back at 12 blocks; debug rider melee lines). 0.0.138's riders never struck (gallop through the swing). Checklist 139, not yet in game.

**In game 2026-11-14 on 0.0.138 (results in lotrnpcs-0113.md):** riders never struck (fix = 0.0.139, installed but NOT tested, owner: "Install but dont retest"); 9 Gondor v 9 Mordor warriors: Gondor won 3 of 3, 1.97 per hit, ~92 s fights (3-4x longer than before); likely cause: orc weapons land their blow ~100 ms later (owner deciding: one 400 ms blow time for all weapons, extra damage for slow weapons, or more fights); back hits counted; skins fine. Still open: 135.1/135.3-5, 136, 137.1-137.4, 138, 139.

**0.0.140:** every melee weapon strikes 400 ms into the swing (owner: "Same blow time for every weapon"); each swing animation is sped up or slowed to fit (undoes 0.0.99 wind-ups). Built, zip in releases, NOT installed (0.0.139 is in Mods). Checklist 140.

**0.0.141:** a mount whose rider hasn't steered it for 0.5 s stops (riders frozen by Synergy left their horses galloping; likely the 100+ block drift). Built in the cloud, NOT installed. Checklist 141. Review notes in lotrnpcs-0113.md.

**Open problems:**
1. **110.1, lines fold into a blob at contact.** Within ~10 s of meeting, both lines collapse into one blob; up to 7 orcs hit one Dunlending in 20 s. The 38 orc v 26 Dunlending fight ended 24-4 for the orcs (110.1 wants it closer than 26-2). Look at what the front and the extras do at contact: front members take the nearest free enemy and hold their side (`HoldsFront`); extras wrap round (`HoldSlot` returns false once the line has met). Staging: batches of 5, columns 40 blocks apart, player at 1500 30 300 (see the "Staged" entries in lotrnpcs-0113.md).
2. Checklist items still open in 110-119: 110.1, 112.2 (needs a second player), 112.6, 112.8 (weapons and shields in hand, by eye), 113.5, 113.8, 113.9, 114.8, 116.2, 117.6 (needs Teapot's Giant Boar), 117.8 (needs Feverstone Wilds removed), 119.2 (recruits in two formations).
3. Sections 1-109 of the checklist were never ticked, although many were tested back then (results in the older notes).

**Test world:** "Emperorcharizars Superflat Place", creative, superflat. The battle area is around 1500 3 300. The owner's hired goblin Muckrot is in the roster; leave it alone. Followers teleport with the player: never stage a fight with them nearby (Karanzôr was lost that way, 2026-11-29).

**2026-11-15 in game:** 0.0.142 installed. Riders now strike (all swings reach the blow; 6 and 9 kills v 10 Dunlendings, no losses) but chase up to ~55 blocks (139.3 open). 0.0.140 blow timing: Mordor won 1 of 3 v Gondor (was 0 of 3). 0.0.141 horses stayed close. Open: 135.1/135.3-5, 136, 137, 138 (needs hiring), 139.3.
