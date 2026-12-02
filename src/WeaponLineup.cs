using System;
using System.Collections.Generic;
using System.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace LotrNpcs
{
    /// <summary>
    /// 1.0.16 (owner, 2026-11-30: "do a check for all held weapon positions for all units"): /recruits weaponlineup, a
    /// testing command (DebugCommands), spawns one NPC for every body model and every weapon or shield its types can
    /// hold, each forced to that item, in rows in front of the admin (one row per model, column 1 on the left), standing
    /// still with their AI off so the factions don't fight, riders on foot. Each one's name tag (aim at it) reads
    /// "row.column item", and a legend in chat names every row. /recruits weaponlineup clear removes them.
    /// tools/preview/weaponcheck.py renders the same pairs offline.
    /// 1.0.21 (owner, 2026-12-02: "add riders to the recruit lineup command"): /recruits weaponlineup riders stands
    /// every rider type on its mount instead, one row per rider type and one column per weapon or shield it can hold,
    /// so grips can be checked from the saddle. Their mounts go with them on clear.
    /// </summary>
    public class WeaponLineupSystem : ModSystem
    {
        public const string LineupAttr = "lotrnpcsLineup";
        const double Across = 2.5, Between = 8, Ahead = 6; // room to stand between rows
        const double MountedAcross = 4.5; // a mount is longer than a man is wide

        ICoreServerAPI sapi;

        public override bool ShouldLoad(EnumAppSide forSide) => forSide == EnumAppSide.Server;

        public override void StartServerSide(ICoreServerAPI api)
        {
            sapi = api;
            ModCommands.RootOf(api)
                .BeginSubCommand("weaponlineup")
                .WithDescription("Admins, testing: one standing NPC for every body model and every weapon or shield it can hold, in rows in front of you, with a legend in chat. weaponlineup riders: every rider type on its mount with each of its weapons and shields instead. weaponlineup clear removes them.")
                .RequiresPrivilege(Privilege.controlserver)
                .RequiresPlayer()
                .WithArgs(api.ChatCommands.Parsers.OptionalWord("riders|clear"))
                .HandleWith(ModCommands.DebugOnly(api, OnLineup))
                .EndSubCommand();
        }

        /// <summary>True for a lineup NPC: its AI tasks never start (EntityBehaviorFactionMember.AllowTask).</summary>
        public static bool InLineup(Entity e) => e?.Attributes?.GetBool(LineupAttr) == true;

        /// <summary>One pair to show: an NPC type, the item it is forced to hold, and whether that is a shield.</summary>
        public sealed class Pair
        {
            public EntityProperties Type;
            public string Model, Item;
            public bool Shield;
        }

        /// <summary>Every (model, item) pair once, in model order, from the NPC types' own behaviour settings. With
        /// riders, instead every rider type with each of its items, the row being the rider type.</summary>
        public static List<Pair> Pairs(IEnumerable<EntityProperties> types, bool riders = false)
        {
            List<Pair> pairs = new List<Pair>();
            HashSet<string> seen = new HashSet<string>();
            foreach (EntityProperties type in types.Where(t => t.Code?.Domain == "lotrnpcs").OrderBy(t => t.Code.Path))
            {
                if (type.Attributes?["inCreativeInventory"].AsBool(true) == false) continue;
                JsonObject[] behaviors = type.Server?.BehaviorsAsJsonObj ?? Array.Empty<JsonObject>();
                if (riders && !behaviors.Any(b => b["code"].AsString() == "lotrnpcs:rider")) continue;
                JsonObject held = behaviors.FirstOrDefault(b => b["code"].AsString() == "lotrnpcs:heldweapon");
                JsonObject preset = behaviors.FirstOrDefault(b => b["code"].AsString() == "lotrnpcs:presetskinmodel");
                if (held == null) continue;
                string[] models = preset?["skinModels"].AsArray<string>() ?? new[] { preset?["skinModel"].AsString() ?? "?" };
                string model = riders ? type.Code.Path : string.Join("/", models.Distinct());
                IEnumerable<(string, bool)> items = EntityBehaviorHeldWeapon.ReadWeapons(held["weapons"]).Select(w => (w.Item, false))
                    .Concat((held["shields"].AsArray<string>() ?? Array.Empty<string>()).Select(s => (s.Contains(':') ? s : "lotrnpcs:" + s, true)));
                foreach ((string item, bool shield) in items)
                {
                    if (seen.Add(model + "|" + item)) pairs.Add(new Pair { Type = type, Model = model, Item = item, Shield = shield });
                }
            }
            return pairs;
        }

        TextCommandResult OnLineup(TextCommandCallingArgs args)
        {
            if (!(args.Caller.Player is IServerPlayer player) || player.Entity == null) return TextCommandResult.Error("Only a player in the world can use this.");
            string arg = (args[0] as string)?.Trim().ToLowerInvariant();
            if (arg == "clear") return TextCommandResult.Success("Removed " + Clear() + " lineup NPCs.");
            if (arg != null && arg != "riders") return TextCommandResult.Error("Use weaponlineup, weaponlineup riders or weaponlineup clear.");
            bool riders = arg == "riders";
            Clear();

            // Rider types without a mount mod installed stay out (they would stand on foot).
            List<Pair> pairs = Pairs(sapi.World.EntityTypes, riders).Where(p => !riders || Riders.CanHaveMount(sapi.World, p.Type)).ToList();
            if (pairs.Count == 0) return TextCommandResult.Error(riders ? "No rider type has a mount: install a mount mod (Feverstone horses, dire wolves, Teapot's giant boars)." : "No NPC types to line up.");
            double spacing = riders ? MountedAcross : Across;
            List<string> models = pairs.Select(p => p.Model).Distinct().ToList();
            EntityPos me = player.Entity.Pos;
            Vec3f view = me.GetViewVector();
            double len = Math.Sqrt(view.X * view.X + view.Z * view.Z);
            double fx = len > 1e-6 ? view.X / len : 0, fz = len > 1e-6 ? view.Z / len : 1;
            // Straight rows along the nearest compass direction, so they are easy to walk along.
            if (Math.Abs(fx) >= Math.Abs(fz)) { fx = Math.Sign(fx); fz = 0; } else { fz = Math.Sign(fz); fx = 0; }
            List<string> legend = new List<string>();
            for (int row = 0; row < models.Count; row++)
            {
                List<Pair> inRow = pairs.Where(p => p.Model == models[row]).ToList();
                legend.Add($"Row {row + 1} ({models[row]}, {inRow[0].Type.Code.Path}): " + string.Join(", ", inRow.Select((p, i) => $"{i + 1} {p.Item.Split(':')[1]}{(p.Shield ? " (shield)" : "")}")));
                for (int col = 0; col < inRow.Count; col++)
                {
                    // Along the admin's left: column 1 leftmost.
                    double across = ((inRow.Count - 1) / 2.0 - col) * spacing, ahead = Ahead + row * Between;
                    double x = me.X + fx * ahead + fz * across, z = me.Z + fz * ahead - fx * across;
                    Spawn(inRow[col], x, z, me, $"{row + 1}.{col + 1} {inRow[col].Item.Split(':')[1]}", riders);
                }
            }
            foreach (string line in legend) player.SendMessage(GlobalConstants.GeneralChatGroup, line, EnumChatType.Notification);
            return TextCommandResult.Success($"Spawned {pairs.Count} {(riders ? "riders (they mount in a moment)" : "NPCs")} in {models.Count} rows, row 1 nearest, column 1 on your left; aim at one for its row, column and item. weaponlineup clear removes them{(riders ? " and their mounts" : "")}.");
        }

        void Spawn(Pair pair, double x, double z, EntityPos facing, string label, bool mounted)
        {
            Entity e = sapi.World.ClassRegistry.CreateEntity(pair.Type);
            int y = sapi.World.BlockAccessor.GetRainMapHeightAt((int)Math.Floor(x), (int)Math.Floor(z)) + 1;
            e.Pos.SetPosWithDimension(new Vec3d(x, y + 0.01, z));
            // Facing the admin (forward is sin/cos of yaw).
            e.Pos.Yaw = (float)Math.Atan2(facing.X - x, facing.Z - z);
            e.PositionBeforeFalling.Set(e.Pos.X, e.Pos.Y, e.Pos.Z);
            e.Attributes.SetBool(LineupAttr, true);
            // In the foot lineup riders stand on foot. Mounted, the rider behaviour spawns and seats the mount as for any
            // new rider; with the rider's AI off it keeps the mount standing (EntityBehaviorRider.Steer).
            if (!mounted) e.WatchedAttributes.SetBool(Riders.MountLostAttr, true);
            // The behaviour keeps a weapon that its type lists and decides the shield only once, so these hold.
            if (pair.Shield)
            {
                e.WatchedAttributes.SetString(EntityBehaviorHeldWeapon.ShieldItemAttr, pair.Item);
                e.WatchedAttributes.SetString(EntityBehaviorHeldWeapon.ShieldAttr, "on");
                // No weapon: a two-handed one would hide the shield.
                e.WatchedAttributes.SetString(EntityBehaviorHeldWeapon.WeaponAttr, Looks.NoWeapon);
            }
            else
            {
                e.WatchedAttributes.SetString(EntityBehaviorHeldWeapon.WeaponAttr, pair.Item);
                e.WatchedAttributes.SetString(EntityBehaviorHeldWeapon.ShieldAttr, "off");
            }
            sapi.World.SpawnEntity(e);
            Looks.SetName(e, label);
        }

        int Clear()
        {
            List<Entity> lineup = new List<Entity>();
            foreach (KeyValuePair<long, Entity> pair in sapi.World.LoadedEntities)
                if (InLineup(pair.Value)) lineup.Add(pair.Value);
            // Mounts too: a tame dire wolf left behind attacks the AI-off NPCs of the next lineup.
            foreach (Entity e in lineup)
            {
                long mountId = e.WatchedAttributes.GetLong(Riders.MountIdAttr);
                Entity mount = mountId == 0 ? null : sapi.World.GetEntityById(mountId);
                if (mount != null && mount.Alive) sapi.World.DespawnEntity(mount, new EntityDespawnData { Reason = EnumDespawnReason.Removed });
            }
            foreach (Entity e in lineup) sapi.World.DespawnEntity(e, new EntityDespawnData { Reason = EnumDespawnReason.Removed });
            return lineup.Count;
        }
    }
}
