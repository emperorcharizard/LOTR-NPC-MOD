"""1.0.10: makes the NPCs' hurt and death sounds (tools/sounds/creature/<set>/hurt1-4.ogg, death1-2.ogg) from CC0
recordings; 1.0.11 adds the idle grumbles (grumble1-4.ogg, played now and then by src/Grumbles.cs). 1.0.9's were synthesized; the owner asked for something more lore-accurate ("do the hybrid"):

- orc (orcs, goblins, Uruk-hai): Tolkien gives orcs harsh, hideous voices. Hurt and death: a man's rough yells
  (HaelDB's vocalist 3), 3 semitones down with a clipped rasp; 1.0.12 (owner: "get rid of the animal hurt sound
  effects") replaced the monster-pack growls there. The growls stay as their idle grumbles.
- men (every race of Men): one man's pain and death grunts, as recorded.
- dwarf: other takes of the same man, pitched down 3 semitones (deeper, a bigger chest).
- hobbit: other takes of the same man, pitched up 4 semitones (lighter, a smaller frame).
- elf: a second, clearer voice's yelps and cries, pitched down 2 semitones so they aren't shrill.

Sources, all CC0 on opengameart.org (credited in tools/CREDITS.txt). Download them (the zips unzipped) into one
folder; files are found by name anywhere under it:
    monster_sfx_pack.zip          Ogrebane          https://opengameart.org/content/monster-sound-effects-pack
    80-CC0-creature-SFX_0.zip     rubberduck        https://opengameart.org/node/85621
    80-CC0-creature-sfx-2.zip     rubberduck        https://opengameart.org/node/86875
    death pain grunts.wav         thebardofblasphemy https://opengameart.org/comment/3008
    yelling sounds.zip            HaelDB (CC0 of its CC0/OGA-BY dual license)
                                                    https://opengameart.org/content/male-gruntyelling-sounds

    python -m pip install --user soundfile           (once; libsndfile with Vorbis)
    python tools/make_sounds.py <folder>             (rewrites tools/sounds/creature/*)

The .ogg files are committed, so the build needs neither this script nor the sources. Vorbis files carry a random
stream serial, so a rerun changes every file even with the same sound. The game picks one of a numbered set at random
from "lotrnpcs:creature/orc/hurt*" (vanilla convention, e.g. game:creature/goat/hurt* with hurt1-3.ogg); races.json
names the code per race.
"""
import os
import sys

import numpy as np
import soundfile as sf

SR = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds", "creature")
MAN = "death pain grunts.wav"  # 50 s of separate cries; clips name the seconds they take

# set -> (semitones, {kind: [(file, start s, end s), ...]}); None = the whole file.
SETS = {
    "orc": (-3, {
        "hurt": [("3yell3.wav", None, None), ("3yell4.wav", None, None), ("3yell12.wav", 0, 0.55),
                 ("3yell15.wav", 0, 0.6)],
        "death": [("3yell10.wav", None, None), ("3yell11.wav", None, None)],
        "grumble": [("grunt_01.ogg", None, None), ("grunt_04.ogg", None, None), ("burp_01.ogg", None, None),
                    ("monster-10.wav", None, None)],
    }),
    "men": (0, {
        "hurt": [(MAN, 6.9, 7.4), (MAN, 8.3, 9.1), (MAN, 29.8, 30.3), (MAN, 40.35, 41.05)],
        "death": [(MAN, 20.35, 21.6), (MAN, 0.45, 1.85)],
        "grumble": [("3grunt3.wav", None, None), ("3grunt5.wav", None, None), ("cough_01.ogg", None, None)],
    }),
    "dwarf": (-3, {
        "hurt": [(MAN, 38.8, 39.35), (MAN, 27.5, 28.3), (MAN, 31.5, 32.3), (MAN, 44.9, 45.7)],
        "death": [(MAN, 35.9, 37.3), (MAN, 23.8, 25.3)],
        "grumble": [("3grunt2.wav", None, None), ("3grunt4.wav", None, None), ("3grunt6.wav", None, None)],
    }),
    "hobbit": (4, {
        "hurt": [(MAN, 17.4, 18.4), (MAN, 33.6, 34.5), (MAN, 14.4, 15.2), (MAN, 47.35, 48.2)],
        "death": [(MAN, 3.9, 5.9), (MAN, 10.25, 12.0)],
        "grumble": [("ooh.ogg", None, None), ("3grunt1.wav", None, None)],
    }),
    "elf": (-2, {
        "hurt": [("2yell1.wav", None, None), ("2yell10.wav", None, None), ("2yell9.wav", None, None),
                 ("2yell3.wav", None, None)],
        "death": [("2yell2.wav", None, None), ("2yell8.wav", None, None)],
        # Elves don't grumble: a soft breath or sigh.
        "grumble": [("breath.ogg", None, None), ("breath_02.ogg", None, None)],
    }),
}


def find(folder, name):
    for root, _, files in os.walk(folder):
        if name in files and "__MACOSX" not in root:
            return os.path.join(root, name)
    sys.exit(f"{name} not found under {folder} (see the sources at the top of tools/make_sounds.py)")


def lowpass(y, sr, cutoff):
    spec = np.fft.rfft(y)
    spec[np.fft.rfftfreq(len(y), 1 / sr) > cutoff] = 0
    return np.fft.irfft(spec, len(y))


# Rasp: soft clipping of the voice (tanh, this much drive) and a 5 kHz low-pass to take the fizz off it.
RASP = {"orc": 2.5}


def clip(folder, name, start, end, semitones, rms, rasp=0):
    y, sr = sf.read(find(folder, name), always_2d=True)
    y = y.mean(axis=1)
    if start is not None:
        y = y[int(start * sr):int(end * sr)]
    # Cut silence at both ends (10 ms frames under 3% of the loudest), keeping 20 ms.
    frame = int(0.01 * sr)
    level = np.array([np.abs(y[i:i + frame]).max() for i in range(0, len(y) - frame, frame)])
    loud = np.nonzero(level > 0.03 * level.max())[0]
    y = y[max(0, (loud[0] - 2) * frame):(loud[-1] + 3) * frame]
    # Pitch by playing faster or slower (formants move with it, which is what makes a voice sound smaller or
    # bigger), then down to SR. The low-pass keeps what is left under the new Nyquist.
    factor = 2 ** (semitones / 12)
    y = lowpass(y, sr, min(sr / 2, SR / 2 / factor) * 0.95)
    n = int(len(y) / factor * SR / sr)
    y = np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y)
    if rasp:
        y = lowpass(np.tanh(rasp * y / np.abs(y).max()), SR, 5000)
    # No rumble under 80 Hz; 10 ms fade in, 60 ms out (clips cut from a longer cry end mid-sound).
    spec = np.fft.rfft(y)
    spec[np.fft.rfftfreq(len(y), 1 / SR) < 80] = 0
    y = np.fft.irfft(spec, len(y))
    y[:int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))
    y[-int(0.06 * SR):] *= np.linspace(1, 0, int(0.06 * SR))
    return level_out(y, rms)


# Loudness by kind (RMS over the loud half). The vanilla player grunts (game:player/hurt1-4) measure 0.024-0.144,
# most near 0.03. 1.0.12 (owner: hurt sounds "a bit quieter in general since it would get annoying"): hurt 0.03
# (was 0.05), death 0.04 (once per NPC), grumbles 0.025 (background noise in a camp; was 0.035).
RMS = {"hurt": 0.03, "death": 0.04, "grumble": 0.025}


def level_out(y, rms):
    """The same loudness for every file of a kind; peaks kept under 0.95."""
    loud = np.sort(np.abs(y))[len(y) // 2:]
    y = y * rms / np.sqrt(np.mean(loud ** 2))
    return y * min(1.0, 0.95 / np.abs(y).max())


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    total = count = 0
    for name, (semitones, kinds) in SETS.items():
        folder = os.path.join(OUT, name)
        os.makedirs(folder, exist_ok=True)
        for old in os.listdir(folder):
            os.remove(os.path.join(folder, old))
        for kind, clips in kinds.items():
            for i, (file, start, end) in enumerate(clips):
                path = os.path.join(folder, f"{kind}{i + 1}.ogg")
                y = clip(sys.argv[1], file, start, end, semitones, RMS[kind], RASP.get(name, 0))
                sf.write(path, y.astype(np.float32), SR, format="OGG", subtype="VORBIS", compression_level=0.6)
                total += os.path.getsize(path)
                count += 1
    print(f"sounds: {count} files, {total // 1024} KB in {OUT}")


if __name__ == "__main__":
    main()
