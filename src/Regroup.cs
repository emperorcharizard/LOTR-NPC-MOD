using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace LotrNpcs
{
    /// <summary>
    /// 1.0.40 (tester: wild NPCs always on the move, a dwarf 60 blocks off): the loaded members of each spawn group,
    /// by the game's own herd id (set at zone spawn, saved with the entity), so a group is found without scanning.
    /// </summary>
    public class HerdIndex
    {
        readonly Dictionary<long, List<Entity>> herds = new Dictionary<long, List<Entity>>();

        public void Add(Entity e, long herd)
        {
            if (herd == 0) return;
            if (!herds.TryGetValue(herd, out List<Entity> list)) herds[herd] = list = new List<Entity>();
            if (!list.Contains(e)) list.Add(e);
        }

        public void Remove(Entity e, long herd)
        {
            if (herd == 0 || !herds.TryGetValue(herd, out List<Entity> list)) return;
            list.Remove(e);
            if (list.Count == 0) herds.Remove(herd);
        }

        public List<Entity> Of(long herd) => herd != 0 && herds.TryGetValue(herd, out List<Entity> list) ? list : null;
    }

    public struct HerdMember
    {
        public long Id;
        public double X, Z;
        // Alive and wild (not hired); others are left out.
        public bool Counts;
        public HerdMember(long id, double x, double z, bool counts) { Id = id; X = x; Z = z; Counts = counts; }
    }

    /// <summary>
    /// A wild NPC more than JoinFightRange blocks from where most of its spawn group is walks back to that group's
    /// middle, then wanders as before. Recruits, riders and NPCs in a fight never regroup. Checked every 4 to 6 s.
    /// </summary>
    public class AiTaskRegroup : AiTaskBase
    {
        const int CheckMinMs = 4000, CheckMaxMs = 6000;
        // Back once this close to the group's middle (plus the NPC's own few-block offset).
        public const double ArriveWithin = 4;
        readonly float walkSpeed;
        long nextCheckMs;
        bool returning, stuck;
        Vec3d goal;
        float seconds;

        public AiTaskRegroup(EntityAgent entity, JsonObject taskConfig, JsonObject aiConfig) : base(entity, taskConfig, aiConfig)
        {
            walkSpeed = taskConfig["movespeed"].AsFloat(0.02f);
        }

        /// <summary>The NPC regroups only while wild, on foot and out of combat.</summary>
        public static bool Eligible(bool hired, bool riding, bool inCombat) => !hired && !riding && !inCombat;

        /// <summary>
        /// Where self's group is: the member with the most others within range (ties: the lowest id, so every member
        /// agrees) is the group's heart; the middle of the members within range of it (self left out) is where to go.
        /// strays: self is beyond range of the heart. False when self doesn't count or has no one counting with it.
        /// </summary>
        public static bool Centre(long selfId, IReadOnlyList<HerdMember> group, double range, out double gx, out double gz, out bool strays)
        {
            gx = gz = 0; strays = false;
            double r2 = range * range;
            int self = -1, heart = -1, best = -1, counting = 0;
            for (int i = 0; i < group.Count; i++)
            {
                if (!group[i].Counts) continue;
                counting++;
                if (group[i].Id == selfId) self = i;
                int near = 0;
                for (int j = 0; j < group.Count; j++)
                    if (j != i && group[j].Counts && D2(group[i], group[j]) <= r2) near++;
                if (near > best || (near == best && group[i].Id < group[heart].Id)) { best = near; heart = i; }
            }
            if (self < 0 || counting < 2) return false;
            strays = D2(group[self], group[heart]) > r2;
            int n = 0;
            for (int j = 0; j < group.Count; j++)
            {
                if (j == self || !group[j].Counts || D2(group[j], group[heart]) > r2) continue;
                gx += group[j].X; gz += group[j].Z; n++;
            }
            // No one near the heart but itself: self is the heart, so its group is where it stands.
            if (n == 0) { gx = group[heart].X; gz = group[heart].Z; }
            else { gx /= n; gz /= n; }
            return true;
        }

        static double D2(HerdMember a, HerdMember b) => (a.X - b.X) * (a.X - b.X) + (a.Z - b.Z) * (a.Z - b.Z);

        public override bool ShouldExecute()
        {
            long now = entity.World.ElapsedMilliseconds;
            if (now < nextCheckMs) return false;
            nextCheckMs = now + entity.World.Rand.Next(CheckMinMs, CheckMaxMs + 1);
            FactionSystem factions = entity.Api.ModLoader.GetModSystem<FactionSystem>();
            EntityBehaviorFactionMember member = entity.GetBehavior<EntityBehaviorFactionMember>();
            List<Entity> herd = factions?.Herds.Of(entity.HerdId);
            double range = factions?.Config.JoinFightRange ?? 0;
            if (herd == null || member == null || range <= 0 || WeaponLineupSystem.InLineup(entity)
                || !Eligible(Recruit.OwnerUidOf(entity) != null, entity.MountedOn != null, member.InCombat(now))) return returning = false;
            var group = new List<HerdMember>(herd.Count);
            foreach (Entity e in herd) group.Add(new HerdMember(e.EntityId, e.Pos.X, e.Pos.Z, e.Alive && Recruit.OwnerUidOf(e) == null));
            if (!Centre(entity.EntityId, group, range, out double cx, out double cz, out bool strays)) return returning = false;
            // A few blocks apart by entity, as on patrol, so they don't all walk into one spot.
            cx += entity.EntityId % 5 - 2; cz += entity.EntityId / 5 % 5 - 2;
            double dx = cx - entity.Pos.X, dz = cz - entity.Pos.Z, d = Math.Sqrt(dx * dx + dz * dz);
            if (!returning && !strays) return false;
            if (d <= ArriveWithin) return returning = false;
            returning = true;
            // One walk goes at most a patrol leg, so a far group doesn't need one long path search.
            if (d > AiTaskZonePatrol.Leg) { cx = entity.Pos.X + dx / d * AiTaskZonePatrol.Leg; cz = entity.Pos.Z + dz / d * AiTaskZonePatrol.Leg; }
            double y = Ground.StandHeight(entity.World.BlockAccessor, cx, entity.Pos.Y + 0.5, cz, entity.Pos.Dimension, 12) ?? entity.Pos.Y;
            goal = new Vec3d(cx, y, cz);
            return true;
        }

        public override void StartExecute()
        {
            base.StartExecute();
            seconds = 0;
            stuck = false;
            pathTraverser.NavigateTo_Async(goal.Clone(), walkSpeed, 1.5f, () => { }, () => stuck = true, null, 2000, 1);
        }

        public override bool CanContinueExecute() => pathTraverser.Ready;

        public override bool ContinueExecute(float dt)
        {
            seconds += dt;
            if (stuck || seconds > 40) return false;
            double dx = entity.Pos.X - goal.X, dz = entity.Pos.Z - goal.Z;
            if (dx * dx + dz * dz < 1.5 * 1.5) return false;
            return pathTraverser.Active || seconds < 2;
        }

        public override void FinishExecute(bool cancelled)
        {
            base.FinishExecute(cancelled);
            pathTraverser.Stop();
            long now = entity.World.ElapsedMilliseconds;
            // Next leg soon; after a failed path, wait as patrol does.
            nextCheckMs = now + (stuck ? 5000 : 500);
        }
    }
}
