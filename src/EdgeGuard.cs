using System;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace LotrNpcs
{
    /// <summary>
    /// Keeps NPCs from walking off drops deeper than MaxSafeDrop.
    ///
    /// The game's pathfinder plans no fall deeper than about 4 blocks, but several moves skip the plan: when no path
    /// is found, the follow task and vanilla seek's repath walk straight at their goal; vanilla seek (and our battle
    /// places) point the last stretch of a path straight at a moving target every tick; archers step back in a
    /// straight line. So instead of fixing each, this checks every step: on the server, right after the AI has set
    /// where the NPC walks this tick (the behavior is listed after "taskai"), it looks EdgeLookAhead blocks ahead
    /// along that walk; if the ground there is more than MaxSafeDrop blocks down (or lava), the walk stops: the path
    /// is dropped and the walk and outward motion are zeroed. The task then ends and picks again; standing at the
    /// edge is the safe outcome. Water below counts as a safe landing; a wall or step ahead is not a drop. Not while
    /// airborne, swimming or mounted.
    /// </summary>
    public class EntityBehaviorEdgeGuard : EntityBehavior
    {
        /// <summary>The deepest drop an NPC walks off: the pathfinder's own limit for walking NPCs.</summary>
        public const int MaxSafeDrop = 4;
        /// <summary>How far ahead of its middle the ground is checked: half the NPC's width and a step.</summary>
        public const double EdgeLookAhead = 0.6;
        /// <summary>Archers step down at most this far while fighting, so they stay up on walls and hills instead of
        /// jumping down into melee (out of a fight they follow their leader down like anyone).</summary>
        public const int ArcherMaxDrop = 1;
        int archer = -1;
        EntityBehaviorFactionMember member;

        public EntityBehaviorEdgeGuard(Entity entity) : base(entity) { }

        public override string PropertyName() => "lotrnpcs:edgeguard";

        /// <summary>What a block cell holds, for the drop check.</summary>
        public enum Cell { Air, Solid, Water, Lava }

        /// <summary>
        /// Is stepping into column (x, z) at feet level y unsafe? A solid block at feet level is a wall or a step (not a
        /// drop); otherwise the first solid block or water below must be at most maxDrop blocks down; lava, or nothing
        /// within reach, is unsafe.
        /// </summary>
        public static bool Unsafe(System.Func<int, int, int, Cell> cell, int x, int y, int z, int maxDrop)
        {
            if (cell(x, y, z) == Cell.Solid) return false;
            for (int fall = 0; fall <= maxDrop; fall++)
            {
                switch (cell(x, y - 1 - fall, z))
                {
                    case Cell.Solid: case Cell.Water: return false;
                    case Cell.Lava: return true;
                }
            }
            return true;
        }

        /// <summary>Does a walk from (x, z) at feet level y in the unit direction (ux, uz) step into an unsafe column
        /// EdgeLookAhead ahead? The NPC's own column never counts.</summary>
        public static bool StepUnsafe(System.Func<int, int, int, Cell> cell, double x, int y, double z, double ux, double uz, int maxDrop)
        {
            int bx = (int)Math.Floor(x + ux * EdgeLookAhead), bz = (int)Math.Floor(z + uz * EdgeLookAhead);
            if (bx == (int)Math.Floor(x) && bz == (int)Math.Floor(z)) return false;
            return Unsafe(cell, bx, y, bz, maxDrop);
        }

        /// <summary>1.0.45: is the straight line from (x0, z0) to (x1, z1) at feet level y free of unsafe columns
        /// (checked every half block)? Longer than MaxLineCheck counts as not safe, so the caller plans a path.</summary>
        public static bool LineSafe(System.Func<int, int, int, Cell> cell, double x0, double z0, double x1, double z1, int y, int maxDrop)
        {
            double dx = x1 - x0, dz = z1 - z0, d = Math.Sqrt(dx * dx + dz * dz);
            if (d > MaxLineCheck) return false;
            int steps = (int)Math.Ceiling(d / 0.5);
            for (int i = 1; i <= steps; i++)
                if (Unsafe(cell, (int)Math.Floor(x0 + dx * i / steps), y, (int)Math.Floor(z0 + dz * i / steps), maxDrop)) return false;
            return true;
        }
        public const double MaxLineCheck = 32;

        /// <summary>The block cells of an entity's world, for Unsafe and LineSafe.</summary>
        public static System.Func<int, int, int, Cell> Cells(Entity e)
        {
            BlockPos pos = new BlockPos(e.Pos.Dimension);
            return (x, y, z) => { pos.Set(x, y, z); return CellAt(e.World.BlockAccessor, pos); };
        }

        public static Cell CellAt(IBlockAccessor blocks, BlockPos pos)
        {
            Block fluid = blocks.GetBlock(pos, BlockLayersAccess.Fluid);
            if (fluid != null && fluid.IsLiquid()) return fluid.LiquidCode == "lava" || fluid.Code?.Path.Contains("lava") == true ? Cell.Lava : Cell.Water;
            Cuboidf[] boxes = blocks.GetBlock(pos, BlockLayersAccess.Solid).GetCollisionBoxes(blocks, pos);
            return boxes != null && boxes.Length > 0 ? Cell.Solid : Cell.Air;
        }

        // The waypoint the path traverser walks to now (PathTraverserBase.target, protected).
        static readonly System.Reflection.FieldInfo WaypointField = typeof(PathTraverserBase).GetField("target", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
        readonly BlockPos tmp = new BlockPos(0);
        System.Func<int, int, int, Cell> cellFn;

        public override void OnGameTick(float deltaTime)
        {
            if (entity.Api.Side != EnumAppSide.Server || !entity.Alive || !(entity is EntityAgent agent)) return;
            if (!entity.OnGround || entity.Swimming || entity.FeetInLiquid || agent.MountedOn != null) return;
            Vec3d walk = agent.Controls.WalkVector;
            double wx = walk.X, wz = walk.Z;
            double len = Math.Sqrt(wx * wx + wz * wz);
            if (len < 1e-5) return;
            double px = entity.Pos.X, pz = entity.Pos.Z;
            int by = (int)Math.Floor(entity.Pos.InternalY + 0.01);
            // Still on its own block: nothing new underfoot.
            if ((int)Math.Floor(px + wx / len * EdgeLookAhead) == (int)Math.Floor(px) && (int)Math.Floor(pz + wz / len * EdgeLookAhead) == (int)Math.Floor(pz)) return;
            tmp.dimension = entity.Pos.Dimension;
            cellFn ??= (x, y, z) => { tmp.Set(x, y, z); return CellAt(entity.World.BlockAccessor, tmp); };
            if (archer < 0) { archer = Recruit.IsArcher(entity) ? 1 : 0; member = entity.GetBehavior<EntityBehaviorFactionMember>(); }
            int maxDrop = archer == 1 && member != null && member.Fighting(entity.World.ElapsedMilliseconds) ? ArcherMaxDrop : MaxSafeDrop;
            if (!StepUnsafe(cellFn, px, by, pz, wx / len, wz / len, maxDrop)) return;

            // 1.0.45: the game turns an NPC gradually and walks it the way it faces, so turning onto a narrow bridge
            // from beside it cut the corner over the drop and the guard stopped it there for good (check 88.1). Walk
            // straight at the path's next waypoint instead when that step is safe.
            PathTraverserBase path = entity.GetBehavior<EntityBehaviorTaskAI>()?.PathTraverser;
            if (path != null && path.Active && WaypointField?.GetValue(path) is Vec3d wp)
            {
                double dx = wp.X - px, dz = wp.Z - pz, d = Math.Sqrt(dx * dx + dz * dz);
                if (d > 0.1 && !StepUnsafe(cellFn, px, by, pz, dx / d, dz / d, maxDrop))
                {
                    agent.Controls.WalkVector.Set(dx / d * len, walk.Y, dz / d * len);
                    return;
                }
            }

            path?.Stop();
            agent.Controls.WalkVector.Set(0, 0, 0);
            agent.Controls.Forward = false;
            agent.ServerControls.Forward = false;
            // Momentum toward the edge goes too; motion along it or away stays.
            double ux = wx / len, uz = wz / len;
            double toward = entity.Pos.Motion.X * ux + entity.Pos.Motion.Z * uz;
            if (toward > 0)
            {
                entity.Pos.Motion.X -= ux * toward;
                entity.Pos.Motion.Z -= uz * toward;
            }
        }
    }
}
