using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace LotrNpcs
{
    /// <summary>
    /// Camp life (1.0.35, owner's feature list): a wild NPC with nothing to do walks to a firepit within FireRange
    /// blocks, takes its own place on a ring around it, faces the fire and sits on the floor (or stands, one in
    /// three) for a while, then gets up and goes about. Fights come first (seek, melee, hide and follow are higher
    /// priority and cut it short); recruits, riders and lineup NPCs never camp. Fires are found from the block
    /// entities of the nearby chunks, never by scanning blocks, and only every few seconds.
    /// </summary>
    public class AiTaskCamp : AiTaskBase
    {
        public const int FireRange = 16, FireRangeY = 4;
        public const double RingRadius = 2.2;
        const int CheckMinMs = 4000, CheckMaxMs = 8000, StayMinMs = 30000, StayMaxMs = 90000, RestMinMs = 20000, RestMaxMs = 60000;
        // In the entity's animations (gen_testnpcs.py ANIMS), so clients know it by code.
        const string SitAnim = "lotrnpcs-campsit";

        readonly float walkSpeed;
        long nextCheckMs, stayUntilMs;
        Vec3d fire, goal;
        bool stuck, arrived, sit;
        float seconds;

        public AiTaskCamp(EntityAgent entity, JsonObject taskConfig, JsonObject aiConfig) : base(entity, taskConfig, aiConfig)
        {
            walkSpeed = taskConfig["movespeed"].AsFloat(0.015f);
        }

        /// <summary>A block that counts as a campfire: the game's firepit once built (not while being laid), or
        /// another mod's block with campfire in its code.</summary>
        public static bool IsFire(string path) =>
            path != null && ((path.StartsWith("firepit") && !path.StartsWith("firepit-construct")) || path.Contains("campfire"));

        /// <summary>The NPC's place around a fire at (fx, fz): one of 8 spots on the ring, picked by its id, so
        /// men at one fire sit side by side instead of in one spot.</summary>
        public static void RingSpot(double fx, double fz, long id, out double x, out double z)
        {
            double a = (id % 8) * Math.PI / 4;
            x = fx + Math.Sin(a) * RingRadius;
            z = fz + Math.Cos(a) * RingRadius;
        }

        /// <summary>Recruits, riders (Riders.IsRiding: also before they are first seated) and lineup NPCs never camp.</summary>
        public static bool MayCamp(bool hired, bool riding, bool inLineup) => !hired && !riding && !inLineup;

        public override bool ShouldExecute()
        {
            long now = entity.World.ElapsedMilliseconds;
            if (now < nextCheckMs) return false;
            nextCheckMs = now + entity.World.Rand.Next(CheckMinMs, CheckMaxMs + 1);
            if (!MayCamp(Recruit.OwnerUidOf(entity) != null, Riders.IsRiding(entity), WeaponLineupSystem.InLineup(entity))) return false;
            EntityBehaviorFactionMember member = entity.GetBehavior<EntityBehaviorFactionMember>();
            if (member == null || member.InCombat(now)) return false;
            fire = NearestFire();
            if (fire == null) return false;
            RingSpot(fire.X, fire.Z, entity.EntityId, out double gx, out double gz);
            double? y = Ground.StandHeight(entity.World.BlockAccessor, gx, fire.Y + 1, gz, entity.Pos.Dimension, FireRangeY);
            if (y == null) return false;
            goal = new Vec3d(gx, y.Value, gz);
            return true;
        }

        // The nearest fire within FireRange (horizontal) and FireRangeY (vertical), from the block entities of the
        // chunks around the NPC.
        Vec3d NearestFire()
        {
            if (entity.Pos.Dimension != 0) return null;
            IBlockAccessor blocks = entity.World.BlockAccessor;
            int size = GlobalConstants.ChunkSize, px = (int)entity.Pos.X, py = (int)entity.Pos.Y, pz = (int)entity.Pos.Z;
            BlockPos best = null;
            double bestD2 = FireRange * FireRange + 1;
            var seen = new HashSet<long>();
            for (int cx = (px - FireRange) / size; cx <= (px + FireRange) / size; cx++)
                for (int cz = (pz - FireRange) / size; cz <= (pz + FireRange) / size; cz++)
                    for (int cy = (py - FireRangeY) / size; cy <= (py + FireRangeY) / size; cy++)
                    {
                        if (!seen.Add(((long)cx << 40) ^ ((long)cy << 20) ^ cz)) continue;
                        Dictionary<BlockPos, BlockEntity> entities = blocks.GetChunk(cx, cy, cz)?.BlockEntities;
                        if (entities == null) continue;
                        foreach (KeyValuePair<BlockPos, BlockEntity> pair in entities)
                        {
                            BlockPos p = pair.Key;
                            if (Math.Abs(p.Y - py) > FireRangeY) continue;
                            double dx = p.X + 0.5 - entity.Pos.X, dz = p.Z + 0.5 - entity.Pos.Z, d2 = dx * dx + dz * dz;
                            if (d2 >= bestD2 || !IsFire(pair.Value?.Block?.Code?.Path)) continue;
                            best = p; bestD2 = d2;
                        }
                    }
            return best == null ? null : new Vec3d(best.X + 0.5, best.Y, best.Z + 0.5);
        }

        public override void StartExecute()
        {
            base.StartExecute();
            seconds = 0;
            stuck = arrived = false;
            sit = entity.World.Rand.Next(3) != 0;
            pathTraverser.NavigateTo_Async(goal.Clone(), walkSpeed, 0.6f, () => { }, () => stuck = true, null, 2000, 1);
        }

        public override bool ContinueExecute(float dt)
        {
            seconds += dt;
            if (Riders.IsRiding(entity)) return false;
            long now = entity.World.ElapsedMilliseconds;
            if (!arrived)
            {
                if (stuck || seconds > 40) return false;
                double dx = entity.Pos.X - goal.X, dz = entity.Pos.Z - goal.Z;
                if (dx * dx + dz * dz > 0.8 * 0.8 && (pathTraverser.Active || seconds < 2)) return true;
                if (dx * dx + dz * dz > 1.5 * 1.5) return false;
                arrived = true;
                pathTraverser.Stop();
                stayUntilMs = now + entity.World.Rand.Next(StayMinMs, StayMaxMs + 1);
                if (sit) entity.AnimManager?.StartAnimation(SitAnim);
            }
            // Faces the fire, turning a little each tick.
            float desired = (float)Math.Atan2(fire.X - entity.Pos.X, fire.Z - entity.Pos.Z);
            float diff = GameMath.AngleRadDistance(entity.Pos.Yaw, desired);
            entity.Pos.Yaw = (entity.Pos.Yaw + GameMath.Clamp(diff, -4 * dt, 4 * dt)) % GameMath.TWOPI;
            entity.BodyYaw = entity.Pos.Yaw;
            return now < stayUntilMs && !entity.GetBehavior<EntityBehaviorFactionMember>().InCombat(now);
        }

        public override void FinishExecute(bool cancelled)
        {
            base.FinishExecute(cancelled);
            pathTraverser.Stop();
            entity.AnimManager?.StopAnimation(SitAnim);
            long now = entity.World.ElapsedMilliseconds;
            nextCheckMs = now + (arrived ? entity.World.Rand.Next(RestMinMs, RestMaxMs + 1) : stuck ? 15000 : CheckMinMs);
        }
    }
}
