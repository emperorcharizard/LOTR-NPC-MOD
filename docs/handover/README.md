# Handover files (2026-11-13)

Copies of things that normally live only on the owner's PC, so another Claude account (or a different computer) has them.

## battle-logs/
Every non-empty battle log so far (`/recruits battlelog on|off` writes them to `%APPDATA%\VintagestoryData\Logs`). Columns: `ms,event,attacker,attackerFaction,attackerRank,target,targetFaction,targetRank,damage,result,targetHealth`. Events: `melee`, `arrow`, `death`, `idle` (one row per idle NPC-second; `result` = why, `damage` = distance to its target, -1 for none). What each run was is in `docs/notes/lotrnpcs-0109.md` and `lotrnpcs-0113.md`. The latest:
- `20261113-015951`: 0.0.117, 38 orcs v 26 Dunlendings, scattered spawn, Synergy stall (Dunlendings won 35-8).
- `20261113-095243` / `-095825`: 0.0.118, mixed spawn (orcs 26-18) and 70 blocks apart (waves).
- `20261113-102538`: 0.0.118, staged in columns 40 apart (24 of 64 never fought).
- `20261113-104001` / `-104613`: 0.0.119 first builds, both armies stalled in forming lines (the bugs fixed before release).
- `20261113-105114`: 0.0.119 release, whole armies in lines, orcs 24-4.
- `20261113-171020`: 0.0.120 staged, 36 orcs (35 + 1 leftover, 8747) v 26 Dunlendings in batches of 5, last orc batches spawned after contact; Dunlendings won 27-7.
- `20261113-172106`: 0.0.121, 38 goblin warriors v 26 Dunlendings, both staged in lines; 28 orcs fought, 10 never appear; Dunlendings won 28-0.
- `20261113-173336`: 0.0.122, wild NPCs without battle lines (WildBattleLines false), MaxAttackersPerTarget 4; Dunlendings won 24-7.
- `20261113-174429`: 0.0.123 (call for help), same staging; 27 of 38 orcs appear, Dunlendings won 26-10.
- `20261113-175145`: 0.0.124 (JoinFightRange 32), same staging; Dunlendings won 24-2.
- `20261113-180516` / `-180644`: 0.0.125 rider tests (3 Rohan riders v 3 goblin warriors; the second log is empty).

## game-config/
The owner's `%APPDATA%\VintagestoryData\ModConfig` files as of 2026-11-13:
- `lotrnpcs-factions.json`: has `"DebugCommands": true` (needed for `/recruits battlelog`, `xp`, `bench`, `zone spawnnow`). Copy it into ModConfig, then `/recruits faction reload` in game (or restart).
- `lotrnpcs-spawning.json`, `lotrnpcs-client.json`: the mod's other configs.
- `Synergy.json`: `EntityActivationRangeEnabled` is true (the normal setting). Set it to false only for a battle test, and back afterwards.

## Starting on a new account (2026-12-18)
- **Source of truth:** this repo. The claude.ai project "Vintage story NPC mod" still holds the old handoff (claude/HANDOFF.md, claude/THREADS.md, lotrnpcs-handoff.zip), which stops at 0.0.97: ignore it.
- **First message to a new session:** "Continue the LOTR NPC mod. Read CLAUDE.md and docs/notes/resume.md in the repo." Paste the same line into the project's instructions so every chat starts there.
- **Building:** a claude.ai cloud machine may be unable to download the .NET SDK (seen on the newest account). Then install the .NET 10 SDK on the Windows PC from Microsoft's site and link `Documents\GitHub\LOTR-NPC-MOD` to the chat in the Claude desktop app (+ menu, Add folder), so builds run on the PC against the real game files. Computer use also works but is slow; don't use it for building.
- **GitHub:** link GitHub at claude.ai Settings > Connectors, then attach `emperorcharizard/LOTR-NPC-MOD` with push access.

## Permissions the next account needs
Claude Code doesn't let Claude write its own permission files, so the owner sets these:

1. **Permission mode:** the sessions here ran in auto mode. Pick it in the Code tab's mode menu.
2. **Computer use:** approve "Vintage Story" when the session asks (it's asked once per session; driving the game needs it).
3. **Fewer prompts (optional):** save this as `.claude/settings.json` in the repo (or `.claude/settings.local.json` to keep it on this PC only):

```json
{
  "permissions": {
    "allow": [
      "PowerShell(& \"C:\\Users\\Mason\\Documents\\GitHub\\LOTR-NPC-MOD\\tools\\game\\*)",
      "PowerShell(& .\\tools\\game\\*)",
      "Bash(python tools/build.py)",
      "Bash(git status *)",
      "Bash(git log *)",
      "Bash(git diff *)",
      "Bash(git add *)",
      "Bash(git commit *)",
      "Bash(git push)",
      "Bash(git push -q)",
      "Bash(gh release view *)",
      "Bash(gh release list *)",
      "Read(~/AppData/Roaming/VintagestoryData/**)",
      "Edit(~/AppData/Roaming/VintagestoryData/ModConfig/**)",
      "Edit(~/AppData/Roaming/VintagestoryData/Mods/**)"
    ],
    "ask": [
      "Bash(python tools/build.py --publish*)",
      "Bash(gh release create *)",
      "Bash(git push --force*)"
    ]
  }
}
```

4. **GitHub:** `gh auth login` once on the PC for releases (already done for this Windows user).

## screenshots/
From above the 38 v 26 battles: 0.0.118 staged (partial lines before contact), 0.0.119 (both whole armies in long lines before contact, then the blob ~10 s after they meet: the open 110.1 problem).
