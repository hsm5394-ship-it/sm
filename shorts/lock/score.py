"""Score for the lock short: a light bed, a whoosh as the front half lifts away, pops for labels, metal scrape
while a key slides in, a rattle when the plug jams, a chime when all five pins line up and a solid click on the turn.
"""
import os

from sfx.score_kit import bed, chords, hz, rattle, thud, hiss, beep
from sfx.synth import chime, click, impact, pop, whoosh, blip

TIMELINE = "timeline.json"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "lock-score.wav")
TARGET_LUFS = -14.0
SEED = 9


def score(mix, tl):
    ch = chords("Dmaj9:D2 A2 C#3 E3 F#3/D1", "Bm9:B1 F#2 A2 C#3 D3/B0", "Gmaj7:G2 D3 F#3 B3/G1", "A6sus:A2 D3 E3 F#3 B3/A1")
    l, r, low, dr = bed(tl["duration"], 100, ch, [(0.5, hz("F#5")), (1.5, hz("A5")), (2.5, hz("E5"))],
                        kicks=(0, 2.5), snares=(), hats=8, swing=0.0, keys_vel=0.7, keys_lp=3800)
    mix.put_stereo(0, l, r, 0.11)
    mix.put(0, low, 0.10)
    mix.put(0, dr, 0.04)
    mix.put(tl["split"] - 0.1, whoosh(1.2, 260, 2600, 0.45), 0.14)
    mix.put(tl["split"] + 1.6, thud(90, 0.08, 0.4), 0.10)
    for k in range(5):
        mix.put(tl["labels"] + k * 0.3, pop(480 + 60 * k, 900 + 80 * k, 0.15), 0.13)
    for t0, dur in ((tl["jam1"], 1.3), (tl["badTry"], 1.6)):
        mix.put(t0, rattle(dur * 0.8, rate=16, f=2600, level=1.0), 0.16)
        mix.put(t0 + 0.05, beep(hz("D3"), 0.35, 0.8), 0.07)
    for a, b in ((tl["keyIn"], tl["keyHome"]), (tl["badIn"], tl["badHome"])):
        mix.put(a, hiss(b - a, 3800, 0.7), 0.035)
        n = 14
        for k in range(n):
            mix.put(a + (b - a) * (0.25 + 0.75 * k / n), click(2600 + 120 * (k % 5), 0.02), 0.05)
    mix.put(tl["keyHome"], click(1500, 0.04), 0.12)
    for k in range(5):
        mix.put(tl["aligned"] + k * 0.09, blip([hz(n) for n in ("D5", "F#5", "A5", "B5", "D6")][k], 0.3, 0.1), 0.09)
    mix.put(tl["aligned"] + 0.5, chime([hz("D5"), hz("F#5"), hz("A5")], 1.6, 0.6), 0.12)
    mix.put(tl["turn"], whoosh(0.9, 400, 1400, 0.6), 0.05)
    mix.put(tl["turned"], click(1200, 0.05), 0.22)
    mix.put(tl["turned"], thud(70, 0.06, 0.35), 0.16)
    mix.put(tl["back"] + 0.8, click(1400, 0.04), 0.12)
    for t in (tl["keyOut"], tl["outro"] + 0.4):
        mix.put(t, hiss(1.2, 4200, 0.6), 0.03)
    mix.put(tl["outro"], impact(1.4), 0.22)
    mix.put(tl["outro"] + 0.6, chime([hz("A5"), hz("D6"), hz("F#6")], 2.0, 0.8), 0.12)
