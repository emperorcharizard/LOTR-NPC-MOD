---
name: handoff-race-sounds
description: Handoff for per-race/per-faction hurt and death sounds (owner asked 2026-11-30, to be built on the other account); where sounds are set today, proposed approach, owner questions, tests
---

# Handoff: race hurt and death sounds (2026-11-30)

The owner wants NPCs to sound like their race when hurt and when they die (orcs shouldn't grunt like a player).
They asked for the work to be done from their other Claude account, so nothing is implemented yet. This file is
the whole brief. Read `CLAUDE.md` and `docs/notes/resume.md` first as usual; main was at `f36be99` (1.0.8) when
this was written.

## Where sounds come from today

- Every NPC type gets the same vanilla sounds from `entity()` in `tools/gen_testnpcs.py` (around line 1005):
  `"sounds": {"hurt": "game:player/hurt", "death": "game:player/death", "swim": "game:player/swim"}`.
  `entity()` is called for every type in `TEST_NPCS` (one row per race and rank: recruit, warrior, captain,
  archer, rider, plus the hidden guard/shock types), so changing it there changes every faction.
- The arrow entity (`write_arrow`, about line 912) has `"sounds": {}`; leave it.
- Nothing in `src/` picks hurt or death sounds: the game plays the entity type's `sounds.hurt` / `sounds.death`
  itself. The only sound code in `src/` is the archer's shoot sound (`src/Archery.cs`, `shootSound` task config).
- Faction packs (`src/FactionPacks.cs`, `FactionRegistry.cs` comment on `template`) DeepClone a shipped
  faction's NPC type JSON, so a pack faction inherits the template's sounds as they are in the generated type.
- No `.ogg` files are bundled now. There is no `assets/` folder in the repo: build.py generates everything into
  `GEN/assets/lotrnpcs/` (`write(rel, data)` in gen_testnpcs.py) and copies hand-made files in, e.g.
  `shutil.copytree(tools/patches, GEN/assets/lotrnpcs/patches)` (tools/build.py about line 82).

Data files involved:
- `tools/data/races.json`: one entry per race key (goblin, mordororc, gundabadorc, uruk, gondor, rohan,
  dunlending, easterling, dwarf, hobbit, dale, arnor, haradrim, blacknumenorean, wickeddwarf, elf, ...), holding
  `model` and `parts`. Build-time only.
- `tools/data/factions.json`: one entry per faction (`id`, `races`, `side`, `stance`, `tier`, `friendlyRaces`).
  It is copied into the mod as `config/lotrnpcs-factions/lotrnpcs.json` and read at server start.
- Watch out: since 1.0.7 one NPC type can use several models (Angmar recruits are orcs or Wildmen, warriors
  Wildmen or Black Numenoreans: `skinModels` + `lotrnpcsByModel`). Entity-type sounds are per type, not per
  model, so an Angmar recruit that rolls a Wildman body would still grunt like an orc unless sounds are chosen at
  runtime (see option B).

## Proposed approach (recommendation: A first, B only if the owner needs Angmar's mixed types right)

**A. Build-time, per race (small, no C#).**
1. Add an optional `"sounds": {"hurt": "...", "death": "..."}` to entries in `tools/data/races.json` (or a new
   `tools/data/sounds.json` keyed by race if the owner prefers to keep races.json about looks).
2. In gen_testnpcs.py, look up the type's race and use its sounds, falling back to the current vanilla
   `game:player/*` for any race (or key) without one. Keep `swim` vanilla.
3. Keep the `.ogg` files in a new `tools/sounds/` folder (e.g. `creature/orc/hurt1.ogg`, `hurt2.ogg`,
   `death1.ogg`) and add a copytree next to the patches one in build.py so they land in
   `assets/lotrnpcs/sounds/`; reference them as `lotrnpcs:creature/orc/hurt`. Have the build fail if a race names
   a lotrnpcs: sound with no file (like `check_lrc_refs` does for LRC shapes). Before relying on it,
   check how vanilla picks random variants: look at a vanilla creature's `sounds` in the game's
   `assets/survival/entities` and its files under `assets/game/sounds/creature/` (whether the code ends with `*`,
   or names a numbered set). Copy that convention exactly.
4. Races can share a set (all orcs + goblins + uruks one "orc" set, Men one set, dwarves, elves, hobbits); that
   cuts the number of files and is likely what the owner means by "per race".
5. Keep the zip small: mono, short clips, ogg vorbis quality ~3. The zip is about 1.4-2 MB now; note its size
   before and after in the version note.

**B. Runtime, per model (only for mixed types like Angmar).** A small behavior (or an addition to an existing
server behavior such as `lotrnpcs:factionmember`) that, on hurt/death, plays the sound for the NPC's actual model
from an attribute (`lotrnpcsByModel.<model>.sounds`) and suppresses the type default. More code and a sync risk;
only do it if the owner says Angmar's Wildmen must not sound like orcs.

**Faction packs.** The cheap version: pack factions keep their template's sounds (no work). If the owner wants
packs to set their own, add an optional `sounds` field to `FactionDef` (next to `model`, `skin`, `names`) and have
`FactionPacks.cs` overwrite `copy["sounds"]` on the cloned type when it is set; document it in
`tools/data/README.md` and the Lindon example pack. Pack sound files live in the pack's own domain
(`<pack>:creature/...`).

## Open questions for the owner (ask one at a time, most important first)

1. Which races get their own sounds, and which share? (Suggested groups: orcs/goblins/uruks; Men; dwarves; elves;
   hobbits. Or only orcs for now, everyone else stays vanilla.)
2. Where do the sound files come from, and are we allowed to bundle them? Options: the owner records or makes
   them; CC0 packs (credit anyway, in `CREDITS`/README); sounds from another mod only with that author's written
   permission (as was done for LRC assets). Do not pull sounds from other mods in the modpack without permission.
3. Hurt and death only, or also idle/aggro sounds (`sounds.idle`, played at random)? Idle sounds add noise in big
   battles; ask before adding.
4. Should faction packs be able to set their own sounds (the `FactionDef.sounds` field above), or just inherit?
5. Angmar's mixed recruits/warriors: OK that the type's sound is used whatever body it rolls (option A), or must
   it match the body (option B)?
6. Volume/range: battles have 30+ NPCs; should hurt sounds be quieter or have a cooldown so 30 orcs don't all
   scream at once? (Vanilla plays hurt on every hit; a cooldown needs option B-style code.)

## Release and test

- Bump `"version"` in `tools/gen_testnpcs.py`, run `python tools/build.py` (offline tests must pass), add a
  section to `docs/notes/lotrnpcs-0113.md` (the running version note) or a new version note linked from
  `docs/notes/MEMORY.md`, and a CHANGELOG line. Commit and push to main; ask the owner before `--publish`.
- Test checklist: section **176** in `docs/test-checklist.md` (added with this handoff). Fill in the exact races
  once question 1 is answered.
- Update `docs/notes/resume.md` when done and remove the "Next: race sounds" pointer.
