"""1.0.9: makes the NPCs' hurt and death sounds (tools/sounds/creature/<set>/hurt1..3.ogg, death1..2.ogg).

Owner, 2026-11-29: five shared sets (orc for orcs, goblins and Uruk-hai; men for every race of Men; dwarf; elf;
hobbit), made by us rather than taken from another mod. They are synthesized here, no recordings: a buzzing voice
source (harmonics of a pitch that rises and falls) shaped by vowel formants, with breath noise, and for the rougher
races growl (period doubling), rasp and soft clipping. Each set is the same few shapes of cry with its own pitch,
vocal tract size and roughness.

The .ogg files are committed, so the build doesn't need this script or its library. Run it only to change the sounds:
    python -m pip install --user soundfile      (once; libsndfile with Vorbis)
    python tools/make_sounds.py                 (rewrites tools/sounds/creature/*)
Vorbis files carry a random stream serial, so a rerun changes every file even with the same sound.
The game picks one of a numbered set at random from the code "lotrnpcs:creature/orc/hurt*" (vanilla convention,
e.g. game:creature/goat/hurt* with hurt1..3.ogg); races.json names the code per race.
"""
import os

import numpy as np
import soundfile as sf

SR = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds", "creature")

# Vowel formants (Hz, an average adult male voice) and their relative strengths.
VOWELS = {
    "a": (730, 1090, 2440),
    "u": (640, 1190, 2390),  # the "uh" in "hut"
    "o": (570, 840, 2410),
    "e": (530, 1840, 2480),
    "ae": (660, 1720, 2410),
}
BANDWIDTHS = np.array([90.0, 110.0, 170.0])
GAINS = np.array([1.0, 0.55, 0.28])

# f0: base pitch; tract: formant scale (lower = bigger throat); bw: formant bandwidth scale (wider = duller);
# drive: soft clipping; growl: period doubling; rough: fast random loudness flutter; jitter: pitch wobble;
# breath: breath noise.
SETS = {
    "orc":    dict(f0=84,  tract=0.82, bw=1.45, drive=3.2, growl=0.55, rough=0.35, jitter=0.045, breath=0.18),
    "men":    dict(f0=116, tract=1.00, bw=1.00, drive=1.4, growl=0.05, rough=0.08, jitter=0.015, breath=0.10),
    "dwarf":  dict(f0=97,  tract=0.92, bw=1.15, drive=1.9, growl=0.15, rough=0.18, jitter=0.025, breath=0.12),
    "elf":    dict(f0=150, tract=1.06, bw=0.85, drive=1.0, growl=0.00, rough=0.03, jitter=0.010, breath=0.22),
    "hobbit": dict(f0=205, tract=1.17, bw=0.95, drive=1.1, growl=0.00, rough=0.05, jitter=0.020, breath=0.14),
}

# Cries: duration (s), pitch keyframes (time 0..1, x base pitch), vowel keyframes, loudness peak time (0..1).
# A death cry with two parts is a short gasp, a gap, then the long fall.
HURT = [
    dict(dur=0.30, pitch=[(0, 1.20), (0.25, 1.30), (1, 0.82)], vowels=[(0, "u"), (0.5, "a"), (1, "u")], peak=0.12),
    dict(dur=0.38, pitch=[(0, 1.35), (0.15, 1.45), (1, 0.85)], vowels=[(0, "a"), (1, "a")], peak=0.10),
    dict(dur=0.24, pitch=[(0, 1.10), (0.4, 1.18), (1, 0.90)], vowels=[(0, "e"), (1, "u")], peak=0.18, breath=1.8),
]
DEATH = [
    [dict(dur=1.05, pitch=[(0, 1.30), (0.2, 1.38), (0.55, 1.05), (1, 0.62)], vowels=[(0, "a"), (0.5, "o"), (1, "u")],
          peak=0.10, release=2.2, fade_breath=True)],
    [dict(dur=0.22, pitch=[(0, 1.25), (1, 1.10)], vowels=[(0, "ae"), (1, "a")], peak=0.2, breath=1.5),
     0.07,
     dict(dur=0.85, pitch=[(0, 1.15), (0.3, 1.05), (1, 0.58)], vowels=[(0, "a"), (0.6, "o"), (1, "u")],
          peak=0.08, release=2.0, fade_breath=True)],
]


def smooth_noise(rng, n, rate):
    """Random values changing about `rate` times a second, joined smoothly; -1..1."""
    points = int(n / SR * rate) + 3
    return np.interp(np.arange(n) / SR * rate, np.arange(points), rng.uniform(-1, 1, points))


def keyframes(u, frames):
    return np.interp(u, [t for t, _ in frames], [v for _, v in frames])


def formant_gain(f, formants, bws):
    """Loudness of frequency f (per sample) through the vowel formants (per sample, n x 3)."""
    g = np.full_like(f, 0.015)
    for i in range(3):
        g += GAINS[i] / np.sqrt(1 + ((f - formants[:, i]) / (bws[i] / 2)) ** 2)
    return g


def cry(shape, p, rng):
    n = int(shape["dur"] * SR * rng.uniform(0.93, 1.07))
    u = np.linspace(0, 1, n)
    f0 = p["f0"] * rng.uniform(0.95, 1.05) * keyframes(u, shape["pitch"]) * (1 + p["jitter"] * smooth_noise(rng, n, 25))
    phase = 2 * np.pi * np.cumsum(f0) / SR

    # Formants move from vowel to vowel.
    times = [t for t, _ in shape["vowels"]]
    formants = np.stack([np.interp(u, times, [VOWELS[v][i] for _, v in shape["vowels"]]) for i in range(3)], axis=1)
    formants *= p["tract"]
    bws = BANDWIDTHS * p["bw"]

    voice = np.zeros(n)
    for k in range(1, int(5500 / f0.min()) + 1):
        fk = k * f0
        voice += np.where(fk < SR / 2 - 400, formant_gain(fk, formants, bws) / k, 0) * np.sin(k * phase)
    # Growl: every other pulse louder, which adds the half-pitch undertone of a rough throat.
    voice *= 1 + p["growl"] * np.sin(phase / 2)
    voice *= 1 + p["rough"] * smooth_noise(rng, n, 70)

    # Breath noise through the middle vowel, puffing with the pitch.
    noise = np.fft.rfft(rng.standard_normal(n))
    freqs = np.fft.rfftfreq(n, 1 / SR)
    mid = formants[n // 2][None, :].repeat(len(freqs), axis=0)
    noise = np.fft.irfft(noise * formant_gain(freqs, mid, bws * 2.5), n)
    breath = p["breath"] * shape.get("breath", 1.0) * (0.6 + 0.4 * np.cos(phase))
    if shape.get("fade_breath"):
        breath = breath * (1 + 2 * u ** 2)  # the last of a dying breath is mostly air
    # Rasp: the voice alone is clipped (both are first brought to the same RMS, so breath is its level below the voice).
    voice = np.tanh(0.35 * p["drive"] * voice / rms(voice))
    y = voice / rms(voice) + noise / rms(noise) * breath

    pk = shape["peak"]
    env = np.where(u < pk, (u / pk) ** 0.7, ((1 - u) / (1 - pk)) ** shape.get("release", 1.4))
    return y * env


def rms(y):
    return np.sqrt(np.mean(y ** 2)) + 1e-9


def finish(y):
    """No rumble below 80 Hz, short fades, and the same loudness for every file: RMS 0.05 over the loud half, about
    the vanilla player grunts' (game:player/hurt1-4 measure 0.024-0.144, most near 0.03), so a battle of 30 NPCs
    isn't louder than 30 players."""
    spec = np.fft.rfft(y)
    spec[np.fft.rfftfreq(len(y), 1 / SR) < 80] = 0
    y = np.fft.irfft(spec, len(y))
    fade = int(0.005 * SR)
    y[:fade] *= np.linspace(0, 1, fade)
    y[-fade:] *= np.linspace(1, 0, fade)
    loud = np.sort(np.abs(y))[int(len(y) * 0.5):]
    y *= 0.05 / np.sqrt(np.mean(loud ** 2))
    return np.clip(y, -0.97, 0.97)


def main():
    total = 0
    for name, p in SETS.items():
        rng = np.random.default_rng(sum(map(ord, name)))
        folder = os.path.join(OUT, name)
        os.makedirs(folder, exist_ok=True)
        clips = [(f"hurt{i + 1}", cry(s, p, rng)) for i, s in enumerate(HURT)]
        for i, parts in enumerate(DEATH):
            clips.append((f"death{i + 1}", np.concatenate(
                [np.zeros(int(x * SR)) if isinstance(x, float) else cry(x, p, rng) for x in parts])))
        for file, y in clips:
            path = os.path.join(folder, file + ".ogg")
            sf.write(path, finish(y).astype(np.float32), SR, format="OGG", subtype="VORBIS", compression_level=0.6)
            total += os.path.getsize(path)
    print(f"sounds: {sum(1 for _ in SETS) * (len(HURT) + len(DEATH))} files, {total // 1024} KB in {OUT}")


if __name__ == "__main__":
    main()
