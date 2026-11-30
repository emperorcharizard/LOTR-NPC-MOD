using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.Server;

namespace LotrNpcs
{
    /// <summary>
    /// 1.0.11 (owner, 2026-11-29: "make the idle sounds sound like the races, and the lines in chat, for them to
    /// grumble a noise or something"): now and then an NPC that isn't fighting plays its race's "grumble" sound (the
    /// entity type's sounds, from tools/sounds via races.json "voice"), and players near it read a line in its voice
    /// in chat, "Mordor Orc Snaga Gorbag: *grumbles*". Lines are lang keys lotrnpcs:grumble-&lt;voice&gt;-1..8; the
    /// voice is the type's lotrnpcsVoice attribute. Not vanilla's "idle" sound, which plays about every 11 seconds.
    /// </summary>
    public static class Grumbles
    {
        public const int LinesPerVoice = 8;
        public const string VoiceAttr = "lotrnpcsVoice";
        // 1.0.13: no grumbling until this long after the NPC last fought (swung, shot, chased or was hit): the
        // "fighting" mark lasts only 3 s, so without it an NPC could grumble between two enemies.
        public const long CalmAfterFightMs = 30000;

        /// <summary>True once CalmAfterFightMs have passed since the NPC last fought. fightingUntil is its fighting
        /// mark, set FightingMs after that moment.</summary>
        public static bool Calm(long now, long fightingUntil) => now >= fightingUntil - EntityBehaviorFactionMember.FightingMs + CalmAfterFightMs;
        // When each player may next read a grumble line, so a camp of NPCs doesn't fill their chat.
        static readonly Dictionary<string, long> nextLineFor = new Dictionary<string, long>();

        /// <summary>The next grumble time: a random half to one and a half times the config's seconds from now.</summary>
        public static long Next(long now, double seconds, Random rand) => now + (long)(seconds * (0.5 + rand.NextDouble()) * 1000);

        /// <summary>Called once a second by lotrnpcs:factionmember. nextAt is the NPC's own timer (0 = not set);
        /// inCombat skips the grumble (EntityBehaviorFactionMember.InCombat).</summary>
        public static void Tick(Entity npc, FactionConfig config, ref long nextAt, bool inCombat)
        {
            double seconds = FactionConfig.ClampGrumbleSeconds(config.GrumbleSeconds);
            if (seconds <= 0) return;
            long now = npc.World.ElapsedMilliseconds;
            // The first one comes at a random time, so NPCs loaded together don't grumble together.
            if (nextAt == 0 || nextAt - now > seconds * 1500) { nextAt = now + (long)(seconds * npc.World.Rand.NextDouble() * 1500); return; }
            if (now < nextAt) return;
            nextAt = Next(now, seconds, npc.World.Rand);
            string voice = npc.Properties.Attributes?[VoiceAttr].AsString();
            if (inCombat || voice == null) return;
            npc.PlayEntitySound("grumble");
            Say(npc, voice, config, now);
        }

        static void Say(Entity npc, string voice, FactionConfig config, long now)
        {
            double range = config.GrumbleChatRange;
            if (!(range > 0)) return;
            long wait = (long)(Math.Max(0, config.GrumbleChatSeconds) * 1000);
            string line = $"lotrnpcs:grumble-{voice}-{npc.World.Rand.Next(LinesPerVoice) + 1}";
            foreach (IPlayer player in npc.World.AllOnlinePlayers)
            {
                if (!(player is IServerPlayer sp) || sp.ConnectionState != EnumClientState.Playing || sp.Entity == null) continue;
                if (sp.Entity.Pos.Dimension != npc.Pos.Dimension || sp.Entity.Pos.SquareDistanceTo(npc.Pos.XYZ) > range * range) continue;
                // A time further off than one wait is from an earlier world session (the clock restarts): ignore it.
                if (nextLineFor.TryGetValue(sp.PlayerUID, out long next) && now < next && next - now <= wait) continue;
                nextLineFor[sp.PlayerUID] = now + wait;
                string lc = sp.LanguageCode;
                sp.SendMessage(GlobalConstants.GeneralChatGroup, Lang.GetL(lc, "lotrnpcs:grumble-say", Recruit.Title(npc, lc), Lang.GetL(lc, line)), EnumChatType.Notification);
            }
        }
    }
}
