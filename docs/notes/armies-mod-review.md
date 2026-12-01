---
name: armies-mod-review
description: 2026-12-01 read-only review of "Armies" 1.0.0 by Aoife (VS 1.22.7) for ideas; techniques worth borrowing (ideas only, no code or assets), compatibility notes
---

# Armies 1.0.0 (Aoife) review, 2026-12-01

Owner: "see what you can gleam from this mod" (Downloads/Armies_v1.0.0.zip). Unzipped and decompiled (ilspycmd) in a
scratch folder, never run. No licence or readme in the zip: take ideas only, copy nothing (code, shapes, sounds)
without the author's written permission. One 334 KB DLL (ArmiesSystem.cs alone ~15,000 decompiled lines), 41 files,
no Harmony patches, depends only on game 1.22.7.

## What it is
Squads of 5-10 men around a standard bearer that stand, march (column or battle line), fight and make camp in rank and
file; mustered at a mustering point or by a Marshal NPC (dialogue, reports, finds enemies); commanded with a war horn
(right-click ground = march, enemy = attack, own unit = halt / toggle stance) or led directly (player WASD steers the
unit's heading). Roaming bandit bands, enemy generals, yearly town invasions (pay them off or fight; with Townsfolk),
camps with fires, chairs, musicians (hurdy-gurdy, pipe), map markers. Unit types in JSON: config/units/*.json (men,
pooled health, march speed, camp recovery hours, gear tables, muster cost, loot when destroyed).

## Techniques relevant to lotrnpcs
1. **One central controller, no per-NPC AI.** Soldiers have `taskai` with an empty task list; `ArmiesSystem.OnTick`
   (every 200 ms) walks loaded units (grouped by an `armyUnit` id) and runs bearer, followers, combat, stances, camp.
   A 50 ms tick only for player-led units. Every listener is wrapped in a timer (`Timed`) feeding `/... perf`.
   Compare our per-NPC AI tasks and 4/s scans (lag research, lotrnpcs-performance.md).
2. **Repulse through the game's hook.** `EntityBehaviorArmyRepulse : EntityBehaviorRepulseAgents,
   ICustomRepulseBehavior`: no push between men of the same unit (formation code places them), stronger push on the
   ground. A cheaper route to our "solid bodies" than our own KeepApart scan.
3. **Mount gait sound loop.** On mount death/despawn (client OnEntityDeath/OnEntityDespawn) they stop the private
   `EntityBehaviorGait.gaitSound` loop (reflection). Our 1.0.15 QuietMounts only skips PlayEntitySound (hurt, death,
   idle); a gait's looping sound is separate and may be what still plays.
4. **Mounts without tack.** Elk flagged `armyElk`/`armyMount`, no saddle or bridle anywhere in the code: they never
   hit the frozen-corpse problem we fixed in 1.0.18 by taking tack off at death.
5. **Pooled unit health and casualties.** Damage drains the unit's `armyHP`; men die as tokens, front rank first
   (`PickCasualty`: slots < 5). Health shown per unit.
6. **Rout.** A unit surrounded on its last rank breaks: men leave the unit, lower shields, walk away from players.
7. **Shield blocking.** While guarding (`raiseshield-left` animation, 1.2-2.2 s), a soldier blocks slashing, piercing
   and blunt hits from the front half circle; shield wall stance for units, fire-arrows stance for archers.
8. **Archers.** Ballistic solutions (`SolveLowPitch`/`SolveHighPitch`, `FlightHeightAt`), line-of-fire check
   (`ClearLine`) so they don't shoot through friends, flaming arrows that can start fires.
9. **Formation shape.** Column vs battle line, width adapts to open ground (`NaturalWidthAt`/`OpenWidthAt`), generals
   assign flanks (`AssignFlanks`), units hold a zone or post.
10. **Pathing through fences and hedges.** A ghost collision tester and own A* (`GhostNavigate`) let marching units
    pass hedges/leaves and break fences they touch (not gates or doors).
11. **Body clean-up.** `armiesdecay`: dead soldiers vanish 4 game hours after death or once harvested;
    `AllowDespawn = false` while alive.
12. **Camp ambience.** Units camp: fires, chairs in a ring, sitting poses, idle animations, musicians playing.
    Fits our grumbles/idle-life direction.

## Compatibility if both are installed (not tested)
Armies treats a creature as hostile when its `taskai` tasks target players (`AttacksPlayersByType`, cached per type);
our wild NPCs' tasks do, so its units would probably attack all our NPCs (friendly factions included), and ours
would fight back when hit. Its soldiers carry `armySide`; ours don't know them. No Harmony, so no patch clashes.
