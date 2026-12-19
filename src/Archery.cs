using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace LotrNpcs
{
    /// <summary>
    /// Archers: an additional unit without ranks. Shared pieces of the shooting task, the arrow and the seek task's
    /// stand-off. Pure math is static so the tests can check it without a world.
    /// </summary>
    public static class Archery
    {
        /// <summary>How close to the line of fire a friend may stand for FriendInLine (blocks from the arrow's path
        /// to the friend's middle). Unused in game: archers no longer hold their shot for friends.</summary>
        public const double FriendClearance = 0.75;

        public static Vec3d Eye(Entity e) => new Vec3d(e.Pos.X, e.Pos.InternalY + e.LocalEyePos.Y, e.Pos.Z);

        /// <summary>Where an archer aims: the chest (no head shots), a little above the middle of the body.</summary>
        public static Vec3d Chest(Entity e) => new Vec3d(e.Pos.X, e.Pos.InternalY + (e.SelectionBox?.Y2 ?? 1.8f) * 0.62, e.Pos.Z);

        /// <summary>Shortest distance from point p to the segment a-b, and where along it (0 at a, 1 at b).</summary>
        public static double DistanceToSegment(double ax, double ay, double az, double bx, double by, double bz, double px, double py, double pz, out double t)
        {
            double dx = bx - ax, dy = by - ay, dz = bz - az;
            double len2 = dx * dx + dy * dy + dz * dz;
            t = len2 <= 1e-9 ? 0 : ((px - ax) * dx + (py - ay) * dy + (pz - az) * dz) / len2;
            double tc = Math.Clamp(t, 0, 1);
            double cx = ax + dx * tc - px, cy = ay + dy * tc - py, cz = az + dz * tc - pz;
            return Math.Sqrt(cx * cx + cy * cy + cz * cz);
        }

        /// <summary>True when one of the given friends stands in the line of fire from 'from' to 'to' (between the two,
        /// within FriendClearance of the path). Each friend is (x, middle y, z).</summary>
        public static bool FriendInLine(Vec3d from, Vec3d to, IEnumerable<Vec3d> friends)
        {
            foreach (Vec3d f in friends)
            {
                double d = DistanceToSegment(from.X, from.Y, from.Z, to.X, to.Y, to.Z, f.X, f.Y, f.Z, out double t);
                if (t > 0.02 && t < 1.02 && d < FriendClearance) return true;
            }
            return false;
        }

        /// <summary>
        /// The launch velocity (blocks per tick, as Pos.Motion) for a low arc from start to target at the given speed
        /// (blocks per second) under the given gravity (blocks per second squared). Vanilla's AiTaskShootAtEntityR math
        /// without OpenTK. False when the target is out of reach at that speed. high: the steep lob instead (1.0.37),
        /// for shooting over a wall or a hill.
        /// </summary>
        public static bool SolveArc(Vec3d start, Vec3d target, double speedPerSecond, double gravityPerSecond2, out Vec3d velocity, bool high = false, double dragPerTick = 0)
        {
            if (dragPerTick > 1e-9) return SolveArcWithDrag(start, target, speedPerSecond, gravityPerSecond2, out velocity, high, dragPerTick);
            velocity = new Vec3d();
            // Per "minute" units as vanilla: speed / 60 per tick, gravity / 60 per tick.
            double speed = speedPerSecond / 60.0;
            double g = gravityPerSecond2 / 60.0;
            double dx = target.X - start.X, dy = target.Y - start.Y, dz = target.Z - start.Z;
            double horizontal = Math.Sqrt(dx * dx + dz * dz);
            if (horizontal < 1e-6) { velocity.Set(0, Math.Sign(dy) * speed, 0); return true; }
            double s2 = speed * speed;
            double disc = s2 * s2 - g * (g * horizontal * horizontal + 2 * dy * s2);
            if (disc < 0) return false;
            double angle = Math.Atan2(s2 + (high ? 1 : -1) * Math.Sqrt(disc), g * horizontal);
            double h = speed * Math.Cos(angle);
            velocity.Set(dx / horizontal * h, speed * Math.Sin(angle), dz / horizontal * h);
            return true;
        }

        /// <summary>1.0.39 (check 196.1, lobs fell 5 blocks short): the arrow's air drag per tick (1/60 s) as the game
        /// applies it. EntityBehaviorPassivePhysics scales the motion by AirDragValue^(33 dt) every step (dt in seconds,
        /// ten steps per 1/30 s physics tick while it flies fast), AirDragValue = 1 - (1 - AirDragAlways) * airDragFactor;
        /// gravity takes GravityPerSecond * gravityFactor * dt off Motion.Y each step. The arcs used to ignore the drag,
        /// which a lob's long flight (2 to 4 s) can't.</summary>
        public static double DragPerTick(double airDragFactor) => -33.0 / 60.0 * Math.Log(1 - (1 - GlobalConstants.AirDragAlways) * airDragFactor);

        /// <summary>Ticks until a flight with this horizontal speed (blocks per tick) covers horizontal blocks; infinity
        /// when the drag stops it short.</summary>
        public static double FlightTicks(double horizontal, double horizontalSpeed, double dragPerTick)
        {
            if (dragPerTick < 1e-9) return horizontal / horizontalSpeed;
            double left = 1 - horizontal * dragPerTick / horizontalSpeed;
            return left <= 0 ? double.PositiveInfinity : -Math.Log(left) / dragPerTick;
        }

        /// <summary>Where a flight launched at velocity (blocks per tick) is after ticks, under gravity and drag (the
        /// closed form of the game's steps).</summary>
        public static Vec3d FlightPoint(Vec3d start, Vec3d velocity, double gravityPerSecond2, double dragPerTick, double ticks)
        {
            double g = gravityPerSecond2 / 60.0;
            if (dragPerTick < 1e-9) return new Vec3d(start.X + velocity.X * ticks, start.Y + velocity.Y * ticks - 0.5 * g * ticks * ticks, start.Z + velocity.Z * ticks);
            double f = (1 - Math.Exp(-dragPerTick * ticks)) / dragPerTick;
            return new Vec3d(start.X + velocity.X * f, start.Y + (velocity.Y + g / dragPerTick) * f - g * ticks / dragPerTick, start.Z + velocity.Z * f);
        }

        // SolveArc under drag: the height at the target's distance first rises with the pitch, then falls (and the
        // steepest shots never get there), so find the pitch that reaches highest, then bisect for the low or the high one.
        static bool SolveArcWithDrag(Vec3d start, Vec3d target, double speedPerSecond, double gravityPerSecond2, out Vec3d velocity, bool high, double drag)
        {
            velocity = new Vec3d();
            double speed = speedPerSecond / 60.0;
            double dx = target.X - start.X, dy = target.Y - start.Y, dz = target.Z - start.Z;
            double horizontal = Math.Sqrt(dx * dx + dz * dz);
            if (horizontal < 1e-6) { velocity.Set(0, Math.Sign(dy) * speed, 0); return true; }
            double Above(double pitch)
            {
                double t = FlightTicks(horizontal, speed * Math.Cos(pitch), drag);
                return double.IsInfinity(t) ? double.NegativeInfinity : FlightPoint(start, new Vec3d(0, speed * Math.Sin(pitch), 0), gravityPerSecond2, drag, t).Y - target.Y;
            }
            const double Steepest = 1.56;
            double top = 0, best = double.NegativeInfinity;
            for (double p = -Steepest; p <= Steepest; p += 0.02)
            {
                double h = Above(p);
                if (h > best) { best = h; top = p; }
            }
            if (best < 0) return false;
            // Bisect between the top (at or above the target) and the low or steep end (below it).
            double lo = high ? top : -Steepest, hi = high ? Steepest : top;
            if (!high && Above(lo) >= 0) hi = lo;
            for (int i = 0; i < 50; i++)
            {
                double mid = (lo + hi) / 2;
                if ((Above(mid) >= 0) == high) lo = mid; else hi = mid;
            }
            double angle = (lo + hi) / 2, h2 = speed * Math.Cos(angle);
            velocity.Set(dx / horizontal * h2, speed * Math.Sin(angle), dz / horizontal * h2);
            return true;
        }

        /// <summary>Nothing solid along the flight from start to target at this launch velocity (as SolveArc gives it,
        /// blocks per tick), traced as segments straight lines along the curve.</summary>
        public static bool ArcClear(IWorldAccessor world, IWorldIntersectionSupplier blocks, Vec3d start, Vec3d target, Vec3d velocity, double gravityPerSecond2, int segments, double dragPerTick = 0)
            => ArcClear(start, target, velocity, gravityPerSecond2, segments, (a, b) => Sight.Clear(world, blocks, a, b), dragPerTick);

        /// <summary>ArcClear with the straight-line check given (the tests pass a wall).</summary>
        public static bool ArcClear(Vec3d start, Vec3d target, Vec3d velocity, double gravityPerSecond2, int segments, System.Func<Vec3d, Vec3d, bool> clear, double dragPerTick = 0)
        {
            double dx = target.X - start.X, dz = target.Z - start.Z;
            double hv = Math.Sqrt(velocity.X * velocity.X + velocity.Z * velocity.Z);
            if (hv < 1e-9) return clear(start, target);
            double flight = FlightTicks(Math.Sqrt(dx * dx + dz * dz), hv, dragPerTick);
            if (double.IsInfinity(flight)) return false;
            Vec3d prev = start;
            for (int i = 1; i <= segments; i++)
            {
                Vec3d p = i == segments ? target : FlightPoint(start, velocity, gravityPerSecond2, dragPerTick, flight * i / segments);
                if (!clear(prev, p)) return false;
                prev = p;
            }
            return true;
        }

        /// <summary>1.0.41 (check 196.3): where the arrow starts, ArrowAhead in front of the eye toward the target. The
        /// clear-shot check and Shoot both use it. Up to 1.0.40 Shoot spawned the arrow with Vec3d.Ahead, which goes
        /// backwards for an entity's yaw (it subtracts sin/cos), so the arrow left 0.4 behind the eye while the check
        /// judged from 0.4 in front.</summary>
        public static Vec3d ShotStart(Vec3d eye, double targetX, double targetZ) => Sight.Toward(eye, targetX, targetZ, Sight.ArrowAhead);

        /// <summary>1.0.41 (check 196.3): the shot an archer may loose from 'from' at 'to': the straight line clear
        /// (high false), or, 8+ blocks away horizontally, the lob whose whole curve (with drag) is clear (high true).
        /// False when neither is: the archer holds fire. Up to 1.0.40 Shoot picked between the two again from its own
        /// start point and, with both blocked there, fell back to the low shot straight into the wall.</summary>
        public static bool PickShot(Vec3d from, Vec3d to, double speed, double gravity, double drag, System.Func<Vec3d, Vec3d, bool> clear, out bool high)
        {
            high = false;
            if (clear(from, to)) return true;
            double dx = to.X - from.X, dz = to.Z - from.Z;
            if (dx * dx + dz * dz < AiTaskFactionShoot.LobMinDistance * AiTaskFactionShoot.LobMinDistance) return false;
            high = SolveArc(from, to, speed, gravity, out Vec3d v, true, drag) && ArcClear(from, to, v, gravity, AiTaskFactionShoot.LobSegments, clear, drag);
            return high;
        }

        /// <summary>1.0.38 (check 196.1): the shoot task's turn speed. It borrows the path traverser's, but vanilla sets
        /// that only when the NPC starts walking (WaypointsTraverser.BeginGo), so an archer that saw its target behind a
        /// wall before it ever walked (wander is off in a fight) had 0, never faced the target and never loosed.
        /// Then vanilla's default (250 to 450 degrees, mid-way, times its 0.87266463 scale) is used.</summary>
        public const float DefaultTurnRadPerSec = 350 * 0.87266463f;
        public static float TurnRadPerSec(float traverser) => traverser > 0 ? traverser : DefaultTurnRadPerSec;

        /// <summary>Turns a velocity by random small angles (degrees), keeping its speed.</summary>
        public static Vec3d Scatter(Vec3d v, double yawDeg, double pitchDeg)
        {
            double speed = v.Length();
            if (speed < 1e-9) return v;
            double yaw = Math.Atan2(v.X, v.Z) + yawDeg * GameMath.DEG2RAD;
            double pitch = Math.Asin(Math.Clamp(v.Y / speed, -1, 1)) + pitchDeg * GameMath.DEG2RAD;
            double h = Math.Cos(pitch) * speed;
            return new Vec3d(Math.Sin(yaw) * h, Math.Sin(pitch) * speed, Math.Cos(yaw) * h);
        }

        /// <summary>
        /// Who an archer must never hit: players and faction NPCs it doesn't want to fight (its own side, allies,
        /// neutral factions, its owner's people). Arrows fly through them, so the archer doesn't hold its shot while
        /// one stands in the way. Animals and monsters aren't friends.
        /// </summary>
        public static bool IsFriend(FactionSystem factions, Entity shooter, Entity other)
        {
            if (factions == null || shooter == null || other == null || other == shooter || !other.Alive) return false;
            if (!(other is EntityPlayer) && FactionSystem.FactionOf(other) == null && Recruit.OwnerUidOf(other) == null) return false;
            if (Recruit.OwnerUidOf(shooter) is string owner) return Recruit.IsTeam(other, owner) || !factions.RecruitWantsToAttack(shooter, owner, other);
            string faction = FactionSystem.FactionOf(shooter);
            return faction != null && !factions.WantsToAttack(faction, other);
        }

        /// <summary>A spot about 'distance' blocks straight away from the threat, or null.</summary>
        public static Vec3d AwayFrom(Vec3d me, Vec3d threat, double distance)
        {
            double dx = me.X - threat.X, dz = me.Z - threat.Z;
            double len = Math.Sqrt(dx * dx + dz * dz);
            if (len < 1e-3) return null;
            return new Vec3d(me.X + dx / len * distance, me.Y, me.Z + dz / len * distance);
        }
    }

    /// <summary>
    /// An archer's shot (lotrnpcs:shootattack). Targets are chosen by faction exactly as the melee and seek tasks
    /// choose them (recruits by their owner's rules, guards inside their area). The archer stops, turns, draws for
    /// drawMs, and looses one arrow aimed at the chest if the target is still in sight (friends in the way don't stop
    /// it: the arrow flies through them); it steps back from an enemy that gets closer than minRange and lets the
    /// melee task fight when cornered.
    /// </summary>
    public class AiTaskFactionShoot : AiTaskBaseTargetable
    {
        readonly FactionSystem factions;
        readonly string faction, rank;
        readonly float range, verticalRange, minRange, damage, dispersionDeg;
        readonly int damageTier, drawMs, releaseMs, searchWaitMs;
        readonly EnumDamageType damageType;
        readonly double arrowSpeed, gravityFactor, drag;
        readonly AssetLocation projectileCode, shootSound;
        readonly string releaseAnimation;
        long lastSearchMs;
        long shotAtMs;
        bool retreating;
        // After stepping back once, the archer stands and shoots (at closer range) for a while instead of backing off
        // again, so a faster chaser can't keep it walking backwards forever.
        long standUntilMs;
        const int StandMs = 4000;
        const double CloseShotRange = 1.8;
        // Closer than this the archer fights where it stands instead of stepping back (with minRange 2 blocks, more
        // would leave almost no room to step back).
        const double TooCloseToStep = 1.0;
        float curTurnRadPerSec;
        EntityBehaviorHeldWeapon weapon;
        EntityBehaviorFactionMember member;
        bool lookedUp;
        static bool warnedNoProjectile;

        public AiTaskFactionShoot(EntityAgent entity, JsonObject taskConfig, JsonObject aiConfig) : base(entity, taskConfig, aiConfig)
        {
            factions = entity.Api.ModLoader.GetModSystem<FactionSystem>();
            faction = FactionSystem.FactionOf(entity);
            rank = EntityBehaviorFactionMember.RankOf(entity);
            range = taskConfig["range"].AsFloat(24);
            // How far above or below a target may be (20 blocks by default).
            verticalRange = taskConfig["verticalRange"].AsFloat(20);
            minRange = taskConfig["minRange"].AsFloat(2);
            damage = taskConfig["damage"].AsFloat(3);
            damageTier = taskConfig["damageTier"].AsInt(8);
            string type = taskConfig["damageType"].AsString("PiercingAttack");
            damageType = Enum.TryParse(type, true, out EnumDamageType parsed) ? parsed : EnumDamageType.PiercingAttack;
            drawMs = taskConfig["drawMs"].AsInt(1200);
            releaseMs = taskConfig["releaseMs"].AsInt(450);
            searchWaitMs = taskConfig["searchWaitMs"].AsInt(750);
            arrowSpeed = taskConfig["arrowSpeed"].AsDouble(28);
            gravityFactor = taskConfig["gravityFactor"].AsDouble(0.75);
            // As the arrow's passivephysics (npcarrow.json): the aim flies the curve the game will fly.
            drag = Archery.DragPerTick(taskConfig["airDragFactor"].AsDouble(0.25));
            dispersionDeg = taskConfig["dispersionDeg"].AsFloat(2.5f);
            projectileCode = new AssetLocation(taskConfig["projectileCode"].AsString("lotrnpcs:npcarrow"));
            string soundCode = taskConfig["shootSound"].AsString("game:sounds/bow-release");
            shootSound = string.IsNullOrEmpty(soundCode) ? null : new AssetLocation(soundCode);
            releaseAnimation = taskConfig["releaseAnimation"].AsString(null)?.ToLowerInvariant();
        }

        void LookUp()
        {
            if (lookedUp) return;
            weapon = entity.GetBehavior<EntityBehaviorHeldWeapon>();
            member = entity.GetBehavior<EntityBehaviorFactionMember>();
            lookedUp = true;
        }

        public override bool IsTargetableEntity(Entity e, float range)
        {
            if (factions == null) return faction == null && base.IsTargetableEntity(e, range);
            if (!e.Alive || !CanSense(e, range)) return false;
            if (Recruit.OwnerUidOf(entity) is string owner)
                return factions.RecruitWantsToAttack(entity, owner, e)
                    && !(Recruit.OrderOf(entity) == Recruit.Guard && !factions.InGuardArea(entity, e, FactionSystem.GuardLeash));
            return faction != null && factions.WantsToAttack(faction, e);
        }

        // Straight-line distance to the farthest target in range (24 out and 20 up is 31 blocks), for the sensing check.
        float Reach => (float)Math.Sqrt(range * range + verticalRange * verticalRange);

        double HorizontalDistance(Entity e)
        {
            double dx = e.Pos.X - entity.Pos.X, dz = e.Pos.Z - entity.Pos.Z;
            return Math.Sqrt(dx * dx + dz * dz);
        }

        /// <summary>True when the archer can see the target's chest with nothing solid in between. Friends in the way
        /// don't stop the shot: our arrows fly through the archer's friends without hurting them
        /// (LotrNpcsArrow.CanHitTarget), so holding would only cost damage. Archery.FriendInLine is kept for the
        /// tests and in case the rule comes back.</summary>
        public bool ClearShot(Entity target) => target.Pos.Dimension == entity.Pos.Dimension && PickShot(target, Archery.Chest(target), out _, out _);

        // Judged from where the arrow starts (Archery.ShotStart), the same point Shoot spawns it at. From the eye itself,
        // a steep line down from just behind a ledge clipped the ledge, so an archer on a cliff's edge never picked a
        // target below.
        bool PickShot(Entity target, Vec3d to, out Vec3d from, out bool high)
        {
            from = Archery.ShotStart(Archery.Eye(entity), target.Pos.X, target.Pos.Z);
            return Archery.PickShot(from, to, arrowSpeed, gravityFactor * GlobalConstants.GravityPerSecond, drag, (a, b) => Sight.Clear(entity.World, this, a, b), out high);
        }

        /// <summary>1.0.37 (owner's feature list, arcing shots): when the straight line is blocked, a target at least
        /// LobMinDistance away may still be hit with the steep lob over the wall or hill, if its whole curve is clear
        /// (LobSegments traces, only tried after the straight line failed).</summary>
        public const double LobMinDistance = 8;
        public const int LobSegments = 8;

        /// <summary>In range with a clear shot (an archer that can shoot back at its attacker doesn't
        /// hide).</summary>
        public bool CanShootAt(Entity target) => target != null && target.Alive && InShootingRange(target) && ClearShot(target);

        bool InShootingRange(Entity e)
        {
            double d = HorizontalDistance(e);
            double nearest = entity.World.ElapsedMilliseconds < standUntilMs ? CloseShotRange : minRange;
            return d >= nearest && d <= range && Math.Abs(e.Pos.Y - entity.Pos.Y) <= verticalRange;
        }

        public override bool ShouldExecute()
        {
            long now = entity.World.ElapsedMilliseconds;
            if (IsOnCooldown() || !PreconditionsSatisfied()) return false;
            if (now - lastSearchMs < searchWaitMs) return false;
            lastSearchMs = now;
            Vec3d eye = Archery.Eye(entity);
            // An enemy too close: step back from it first (melee takes over if the archer is cornered).
            Entity close = now < standUntilMs ? null : entity.World.GetNearestEntity(eye, minRange, 2, e => e != entity && IsTargetableEntity(e, minRange));
            if (close != null)
            {
                targetEntity = close;
                retreating = HorizontalDistance(close) > TooCloseToStep && RetreatSpot(close) != null;
                return retreating;
            }
            retreating = false;
            Entity attacker = RecentlyAttacked ? attackedByEntity : null;
            if (attacker != null && attacker.Alive && InShootingRange(attacker) && !IgnoreDamageFrom(attacker) && ClearShot(attacker)) targetEntity = attacker;
            else targetEntity = entity.World.GetNearestEntity(eye, range, verticalRange, e => e != entity && InShootingRange(e) && IsTargetableEntity(e, Reach) && ClearShot(e));
            return targetEntity != null;
        }

        Vec3d RetreatSpot(Entity threat)
        {
            Vec3d away = Archery.AwayFrom(entity.Pos.XYZ, threat.Pos.XYZ, minRange + 2);
            if (away == null) return null;
            // The first step has to be possible, otherwise the archer is cornered.
            Vec3d first = Archery.AwayFrom(entity.Pos.XYZ, threat.Pos.XYZ, 1.2);
            if (!EntityBehaviorFactionMember.CanStepTo(entity.World.BlockAccessor, first.X, entity.Pos.InternalY, first.Z)) return null;
            return away;
        }

        public override void StartExecute()
        {
            LookUp();
            long now = entity.World.ElapsedMilliseconds;
            member?.MarkFighting(now);
            shotAtMs = 0;
            curTurnRadPerSec = Archery.TurnRadPerSec(entity.GetBehavior<EntityBehaviorTaskAI>().PathTraverser.curTurnRadPerSec);
            if (retreating)
            {
                Vec3d spot = RetreatSpot(targetEntity);
                AnimationMetaData keep = animMeta;
                animMeta = null;
                base.StartExecute();
                animMeta = keep;
                if (spot == null || !pathTraverser.WalkTowards(spot, 0.035f, 0.5f, () => { }, () => { })) retreating = false;
                return;
            }
            pathTraverser.Stop();
            weapon?.Lower();
            base.StartExecute();
        }

        public override bool ContinueExecute(float dt)
        {
            if (targetEntity == null || !targetEntity.Alive || targetEntity.Pos.Dimension != entity.Pos.Dimension) return false;
            long now = entity.World.ElapsedMilliseconds;
            member?.MarkFighting(now);
            long elapsed = now - ExecutionStartTimeMs;
            if (retreating) return elapsed < 2000 && pathTraverser.Active && HorizontalDistance(targetEntity) < minRange + 1.5;

            float desiredYaw = (float)Math.Atan2(targetEntity.Pos.X - entity.Pos.X, targetEntity.Pos.Z - entity.Pos.Z);
            float yawDist = GameMath.AngleRadDistance(entity.Pos.Yaw, desiredYaw);
            float turn = curTurnRadPerSec * dt * GlobalConstants.OverallSpeedMultiplier;
            entity.Pos.Yaw = (entity.Pos.Yaw + GameMath.Clamp(yawDist, -turn, turn)) % GameMath.TWOPI;

            if (shotAtMs == 0 && elapsed >= drawMs)
            {
                bool facing = Math.Abs(yawDist) < 20 * GameMath.DEG2RAD;
                // Shoot checks the line from where it stands now and doesn't loose without a clear one (1.0.41).
                if (facing && InShootingRange(targetEntity) && Shoot(targetEntity)) shotAtMs = now;
                // The target ducked away or behind a block: give up after a moment and look again.
                else if (elapsed > drawMs + 1500) return false;
            }
            return shotAtMs == 0 || now - shotAtMs < releaseMs;
        }

        public override void FinishExecute(bool cancelled)
        {
            if (retreating)
            {
                pathTraverser.Stop();
                // Ready to shoot again straight away, and it holds its ground for a while.
                cooldownUntilMs = entity.World.ElapsedMilliseconds + 200;
                standUntilMs = entity.World.ElapsedMilliseconds + StandMs;
                retreating = false;
                return;
            }
            base.FinishExecute(cancelled);
            // 1.0.39 (check 196.1): still fighting until the next shot can start. The cooldown (2 to 2.8 s) plus a
            // failed search (searchWaitMs) outlast FightingMs (3 s), and an archer that stopped fighting for a moment
            // was free to wander off, out of range of an enemy behind a wall it can't walk back to.
            long nextSearch = cooldownUntilMs + searchWaitMs;
            if (member != null && !member.Fighting(nextSearch)) member.MarkFighting(nextSearch - EntityBehaviorFactionMember.FightingMs);
            if (releaseAnimation != null) entity.AnimManager?.StopAnimation(releaseAnimation);
            weapon?.Raise();
        }

        /// <summary>Looses one arrow at the target; false (nothing loosed) when neither the straight line nor the
        /// lob is clear from where the archer stands now.</summary>
        bool Shoot(Entity target)
        {
            EntityProperties type = entity.World.GetEntityType(projectileCode);
            if (type == null)
            {
                if (!warnedNoProjectile) entity.World.Logger.Warning("[lotrnpcs] Archer {0}: projectile {1} does not exist.", entity.Code, projectileCode);
                warnedNoProjectile = true;
                return false;
            }
            Vec3d to = Archery.Chest(target);
            double gravity = gravityFactor * GlobalConstants.GravityPerSecond;
            // The low shot when the straight line is clear, the lob when only its curve is; else hold fire.
            if (!PickShot(target, to, out Vec3d from, out bool high)) return false;
            // Lead a moving target by its motion over the flight time, as vanilla does (a lob flies longer).
            double flight = from.DistanceTo(to) / arrowSpeed * 60;
            if (Archery.SolveArc(from, to, arrowSpeed, gravity, out Vec3d first, high, drag))
            {
                double dx = to.X - from.X, dz = to.Z - from.Z, hv = Math.Sqrt(first.X * first.X + first.Z * first.Z);
                if (hv > 1e-9) flight = Math.Min(flight * 10, Archery.FlightTicks(Math.Sqrt(dx * dx + dz * dz), hv, drag));
            }
            to.Add(target.Pos.Motion.X * flight, 0, target.Pos.Motion.Z * flight);
            double speed = arrowSpeed;
            Vec3d velocity = null;
            for (int i = 0; i < 10 && !Archery.SolveArc(from, to, speed, gravity, out velocity, high, drag); i++) speed *= 1.1;
            if (velocity == null || velocity.Length() < 1e-6) return false;
            // A lob grazes the wall top: its curve to the led aim point has to be clear too.
            if (high && !Archery.ArcClear(entity.World, this, from, to, velocity, gravity, LobSegments, drag)) return false;
            Entity arrow = entity.World.ClassRegistry.CreateEntity(type);
            if (!(arrow is IProjectile projectile)) return false;
            double spread = dispersionDeg;
            velocity = Archery.Scatter(velocity, (entity.World.Rand.NextDouble() * 2 - 1) * spread, (entity.World.Rand.NextDouble() * 2 - 1) * spread);

            projectile.FiredBy = entity;
            if (arrow is EntityNpcArrow npcArrow) npcArrow.AimedAt = target;
            factions?.Log.Attacked(entity, entity.World.ElapsedMilliseconds);
            // The faction's archer damage, varied by DamageSpread, read at each shot (the tier stays).
            FactionConfig config = factions?.Config;
            projectile.Damage = FactionTiers.Spread(config?.DamageFor(faction, rank) ?? damage, config?.Spread ?? 0, entity.World.Rand.NextDouble()) * Riders.CaptainNpcFight(rank, NpcTypeInfo.Of(target)?.Rank, target is EntityPlayer) * (config?.HitScaleFor(target) ?? 1); // captains tougher against NPCs; NpcVsNpcDamageMultiplier
            projectile.DamageTier = damageTier;
            projectile.DamageType = damageType;
            projectile.DropOnImpactChance = 0;
            projectile.IgnoreInvFrames = false;
            arrow.Pos.SetPosWithDimension(from);
            arrow.Pos.Motion.Set(velocity.X, velocity.Y, velocity.Z);
            arrow.World = entity.World;
            projectile.PreInitialize();
            // Arrows can't be picked up, so archers can't be farmed for them.
            projectile.Collectible = false;
            entity.World.SpawnPriorityEntity(arrow);
            if (shootSound != null) entity.World.PlaySoundAt(shootSound, entity, null, true, 24);
            if (releaseAnimation != null)
            {
                AnimationMetaData meta = Array.Find(entity.Properties.Client?.Animations ?? Array.Empty<AnimationMetaData>(), a => a.Code == releaseAnimation);
                if (animMeta != null) entity.AnimManager?.StopAnimation(animMeta.Code);
                if (meta != null) entity.AnimManager?.StartAnimation(meta);
            }
            return true;
        }
    }

    /// <summary>
    /// An archer's arrow (entity class LotrNpcsArrow). A vanilla arrow, except that it never hits its archer's friends
    /// (it flies past them), and a player it hits is struck in the chest under Combat Overhaul, as the melee attack is.
    /// It can't be picked up and it disappears soon after landing (the despawn behavior).
    /// </summary>
    public class EntityNpcArrow : EntityProjectile
    {
        FactionSystem factions;
        /// <summary>Who the archer aimed at, for the battle log's misses (server only, not saved).</summary>
        public Entity AimedAt;
        bool logged;

        public override void Initialize(EntityProperties properties, ICoreAPI api, long InChunkIndex3d)
        {
            base.Initialize(properties, api, InChunkIndex3d);
            factions = api.ModLoader.GetModSystem<FactionSystem>();
            Collectible = false;
        }

        // 1.0.39: an arrow that comes to rest without hitting anyone is a miss in the battle log, with how far from
        // the chest it was aimed at it landed.
        public override void OnGameTick(float dt)
        {
            base.OnGameTick(dt);
            if (logged || !Stuck || EntityHit || AimedAt == null || FiredBy == null || Api?.Side != EnumAppSide.Server) return;
            logged = true;
            if (factions?.Log.On == true) factions.Log.Missed(FiredBy, AimedAt, (float)Pos.XYZ.DistanceTo(Archery.Chest(AimedAt)), World.ElapsedMilliseconds);
        }

        protected override bool CanHitTarget(Entity target)
        {
            if (!base.CanHitTarget(target)) return false;
            if (FiredBy == null) return true;
            if (target.EntityId == FiredBy.EntityId) return false;
            // The client doesn't know the factions' relations: there an arrow flies on past anyone with a side and the
            // server's position update settles it.
            if (Api?.Side == EnumAppSide.Client) return !(target is EntityPlayer) && FactionSystem.FactionOf(target) == null;
            return !Archery.IsFriend(factions, FiredBy, target);
        }

        protected override bool DealDamage(Entity target)
        {
            // Like melee, an arrow skips the hurt window of anything but a player with NpcHitsIgnoreHurtWindow on,
            // and the battle log hears how it went.
            if (target != null && !(target is EntityPlayer)) IgnoreInvFrames = factions?.Config.NpcHitsIgnoreHurtWindow == true;
            bool alive = target?.Alive == true;
            bool window = target?.IsActivityRunning("invulnerable") == true && !IgnoreInvFrames;
            bool received = Hit(target);
            logged = true;
            if (factions?.Log.On == true && FiredBy != null && target != null)
                factions.Log.Attack(FiredBy, target, true, Damage, BattleLog.Classify(received, alive, window), alive && !target.Alive, target.World.ElapsedMilliseconds);
            return received;
        }

        bool Hit(Entity target)
        {
            if (!(target is EntityPlayer) || !ChestHitDamage.Available) return base.DealDamage(target);
            float amount = Damage;
            ApplyModifiers(ref amount, target);
            DamageSource source = ChestHitDamage.Create(DamageType, DamageTier);
            source.Source = EnumDamageSource.Entity;
            source.SourceEntity = this;
            source.CauseEntity = FiredBy;
            source.IgnoreInvFrames = IgnoreInvFrames;
            source.KnockbackStrength = Weight * (float)Pos.Motion.Length() * knockbackFactor;
            return target.ReceiveDamage(source, amount);
        }
    }
}
