using System;
using System.Reflection;
using HarmonyLib;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.GameContent;

namespace LotrNpcs
{
    /// <summary>
    /// 1.0.22 (owner, 2026-12-02, mounted lineup: "The vanilla spear is held too far down the shaft, which makes it look
    /// huge"; "Off the horse, they still hold spears too far down the shaft, a bit down the midpoint is ideal"): Combat
    /// Overhaul redefines the game's spears (game:spear-*) with a hand transform that puts the hand at the butt (x -2.5,
    /// no rotation; its models run x -40 to 20, the scrap spear -45 to 21). For this mod's NPCs only, the client draws
    /// those spears gripped 43% up from the butt, where our own spears are held. Players keep Combat Overhaul's grip,
    /// and without Combat Overhaul (the game's own spears are gripped nearer the middle already) nothing changes.
    /// Harmony prefix and postfix on EntityShapeRenderer.RenderItem, swapping the transform for that one draw.
    /// </summary>
    public static class SpearGrip
    {
        const string HarmonyId = "lotrnpcs.speargrip";
        // 43% up from the butt, in blocks: generic spears (-40 + 0.43 * 60) / 16, scrap (-45 + 0.43 * 66) / 16.
        public const float GenericGripX = -0.8875f, ScrapGripX = -1.039f;
        static Harmony harmony;

        public static void Apply(ICoreClientAPI api)
        {
            if (harmony != null) return;
            MethodInfo render = AccessTools.Method(typeof(EntityShapeRenderer), "RenderItem");
            if (render == null) { api.Logger.Warning("[lotrnpcs] EntityShapeRenderer.RenderItem not found; NPCs hold the game's spears by Combat Overhaul's grip."); return; }
            harmony = new Harmony(HarmonyId);
            harmony.Patch(render, new HarmonyMethod(typeof(SpearGrip).GetMethod(nameof(Prefix), BindingFlags.Static | BindingFlags.NonPublic)),
                new HarmonyMethod(typeof(SpearGrip).GetMethod(nameof(Postfix), BindingFlags.Static | BindingFlags.NonPublic)));
        }

        public static void Remove()
        {
            harmony?.UnpatchAll(HarmonyId);
            harmony = null;
        }

        /// <summary>The grip x for an item and its hand transform, or null to keep it: only the game's spears held at
        /// the butt with no rotation (Combat Overhaul's transform).</summary>
        public static float? GripFor(string domain, string path, float translationX, float rx, float ry, float rz)
        {
            if (domain != "game" || path == null || !path.StartsWith("spear-")) return null;
            if (translationX > -2f || Math.Abs(rx) > 0.01f || Math.Abs(ry) > 0.01f || Math.Abs(rz) > 0.01f) return null;
            return path == "spear-scrap-scrap" ? ScrapGripX : GenericGripX;
        }

        static void Prefix(EntityAgent ___eagent, ItemStack __2, ItemRenderInfo __4, out ModelTransform __state)
        {
            __state = null;
            ModelTransform tf = __4?.Transform;
            AssetLocation code = __2?.Collectible?.Code;
            if (tf == null || code == null || ___eagent?.Code?.Domain != "lotrnpcs") return;
            float? x = GripFor(code.Domain, code.Path, tf.Translation.X, tf.Rotation.X, tf.Rotation.Y, tf.Rotation.Z);
            if (x == null) return;
            __state = tf;
            ModelTransform moved = tf.Clone();
            moved.Translation.X = x.Value;
            __4.Transform = moved;
        }

        static void Postfix(ItemRenderInfo __4, ModelTransform __state)
        {
            if (__state != null && __4 != null) __4.Transform = __state;
        }
    }
}
