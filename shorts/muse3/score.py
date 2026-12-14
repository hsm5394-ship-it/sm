"""Score for the Muse short: a 128 bpm four-on-the-floor bed, a hit on every cut, a whoosh through each wipe,
an impact on the five hero words and a quick tick run under the verb list and the app chips."""
import os

from sfx.score_kit import bed, chords, hz
from sfx.synth import blip, click, impact, kick, pop, riser, whoosh

TIMELINE = "timeline.json"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "muse3-score.wav")
TARGET_LUFS = -14.0
SEED = 21
B = 60 / 128
CUTS = [1, 2, 7, 8, 10.5, 15, 16, 22, 23, 31, 32, 36, 37, 40, 42, 47, 51, 54, 55, 57] + [11 + i * 0.55 for i in range(5)] + [25 + i * 0.5 for i in range(7)]
WIPES = [7, 22, 40, 54]
HERO = [1, 10.5, 37, 42.4, 55]


def score(mix, tl):
    ch = chords("Fm9:F2 C3 Eb3 G3 Ab3/F1", "Dbmaj7:Db3 F3 Ab3 C4/Db2", "Ab6:Ab2 Eb3 F3 C4/Ab1", "Eb6sus:Eb3 Ab3 Bb3 C4/Eb2")
    l, r, low, dr = bed(tl["duration"], 128, ch, [(0.5, hz("C6")), (1.5, hz("Eb6")), (2.5, hz("Bb5"))],
                        kicks=(0, 1, 2, 3), snares=(1, 3), hats=8, swing=0.0, keys_vel=0.65, keys_lp=4600, drums_from=0)
    mix.put_stereo(0, l, r, 0.09)
    mix.put(0, low, 0.12)
    mix.put(0, dr, 0.07)
    for n in CUTS:
        mix.put(n * B, pop(800, 1500, 0.1), 0.06)
    for n in WIPES:
        mix.put(n * B - 0.25, whoosh(0.45, 300, 3600, 0.6), 0.14)
    for n in HERO:
        mix.put(n * B, impact(0.9), 0.20)
        mix.put(n * B, kick(1.0), 0.22)
    mix.put(7 * B - 1.0, riser(1.0, 400, 5000), 0.07)
    for k in range(5):
        mix.put((11 + k * 0.55) * B, blip(hz(("F5", "Ab5", "C6", "Eb6", "F6")[k]), 0.25, 0.08), 0.10)
    for k in range(7):
        mix.put((25 + k * 0.5) * B + 0.3, click(2400 + 150 * k, 0.02), 0.08)
    for k in range(5):
        mix.put((48 + k) * B, click(2000 + 200 * k, 0.02), 0.08)
    mix.put(42.4 * B + 0.1, blip(hz("C6"), 0.5, 0.2), 0.10)
    mix.put(21 * B, blip(hz("F6"), 0.4, 0.15), 0.10)
    mix.put(34.2 * B, blip(hz("Eb6"), 0.3, 0.1), 0.10)
