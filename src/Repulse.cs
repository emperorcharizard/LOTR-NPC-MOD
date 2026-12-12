using System;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace LotrNpcs
{
    /// <summary>
    /// The game's repulse behavior with its own rule for this mod's NPCs (lotrnpcs:repulseagents, in place of
    /// repulseagents). Every tick the game walks the entities touching a creature and, for one whose repulse
    /// behavior is an ICustomRepulseBehavior, asks it how to push the walker. Our NPCs answer:
    /// - another of our NPCs on foot (server): hard bodies, the walker steps out of half the overlap (the other
    ///   half on the neighbour's own tick), never into a wall or off a ledge, and no soft shove, so men in a
    ///   formation or a line don't jostle each other. This replaces the old KeepApart contact scan in
    ///   FactionMember, using the neighbour search the game makes anyway.
    /// - players, animals, mounts and riders, and everything on the client: the game's own soft push.
    /// </summary>
    public class EntityBehaviorNpcRepulse : EntityBehaviorRepulseAgents, ICustomRepulseBehavior
    {
        public EntityBehaviorNpcRepulse(Entity entity) : base(entity) { }

        public bool Repulse(Entity walker, Vec3d push)
        {
            if (!(walker.BHRepulseAgents is EntityBehaviorRepulseAgents other)) return true;
            if (walker.World.Side == EnumAppSide.Server && Ours(walker) && Ours(entity) && Math.Abs(walker.Pos.InternalY - entity.Pos.InternalY) <= 1.5)
            {
                if (walker.Alive && entity.Alive && BattleSpacing.ContactShift(walker.Pos.X - entity.Pos.X, walker.Pos.Z - entity.Pos.Z, walker.EntityId, out double sx, out double sz)
                    && EntityBehaviorFactionMember.CanStepTo(walker.World.BlockAccessor, walker.Pos.X + sx, walker.Pos.InternalY, walker.Pos.Z + sz))
                {
                    walker.Pos.X += sx;
                    walker.Pos.Z += sz;
                }
                return true;
            }
            // The game's own push (EntityBehaviorRepulseAgents.WalkEntity), seen from the walker.
            double dx = other.ownPosRepulseX - ownPosRepulseX, dy = other.ownPosRepulseY - ownPosRepulseY, dz = other.ownPosRepulseZ - ownPosRepulseZ;
            double d2 = dx * dx + dy * dy + dz * dz, touch = walker.touchDistanceSq + entity.touchDistanceSq;
            if (d2 >= touch) return true;
            double k = (1.0 - d2 / touch) / Math.Max(0.001f, GameMath.Sqrt(d2));
            float size = GameMath.Clamp(entity.SelectionBox.Length * entity.SelectionBox.Height / Math.Max(0.001f, other.mySize), 0f, 1f);
            if (walker.OnGround) size *= 3f;
            push.Add(dx * k * size, dy * k * size * 0.75, dz * k * size);
            return true;
        }

        /// <summary>One of this mod's NPCs, on foot (a rider sits inside its mount).</summary>
        static bool Ours(Entity e) => e.BHRepulseAgents is EntityBehaviorNpcRepulse && (e as EntityAgent)?.MountedOn == null;

        public override string PropertyName() => "lotrnpcs:repulseagents";
    }
}
