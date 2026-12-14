"""Score for the weekly AI-news short: a driving 118 bpm bed, a hit on every type slam, a riser into each story
and a tick run under every rolling number."""
import os

from sfx.score_kit import bed, chords, hz
from sfx.synth import blip, click, impact, kick, pop, riser, whoosh

TIMELINE = "timeline.json"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "ainews-score.wav")
TARGET_LUFS = -14.0
SEED = 3
HITS = [0.5, 1.3, 2.2, 4.0, 5.4, 8.6, 10.6, 12.2, 14.4, 16.2, 17.6, 20.4, 22.0, 23.0, 26.4]
STORIES = [2.2, 8.6, 14.4, 20.4]
ROLLS = [(4.4, 5.2), (22.0, 23.0)]


def score(mix, tl):
    ch = chords("Em9:E2 B2 D3 F#3 G3/E1", "Cmaj7:C3 E3 G3 B3/C2", "G6:G2 D3 E3 B3/G1", "D6sus:D3 G3 A3 B3/D2")
    l, r, low, dr = bed(tl["duration"], 118, ch, [(0.5, hz("B5")), (1.5, hz("D6")), (2.5, hz("A5"))],
                        kicks=(0, 1, 2, 3), snares=(1, 3), hats=8, swing=0.05, keys_vel=0.7, keys_lp=4200, drums_from=0)
    mix.put_stereo(0, l, r, 0.10)
    mix.put(0, low, 0.11)
    mix.put(0, dr, 0.06)
    for h in HITS:
        mix.put(h, kick(1.0), 0.20)
        mix.put(h, pop(700, 1300, 0.12), 0.07)
    for s in STORIES:
        mix.put(s - 0.6, riser(0.6, 600, 5200), 0.06)
        mix.put(s, whoosh(0.5, 2400, 300, 0.3), 0.10)
    for a, b in ROLLS:
        n = int((b - a) / 0.045)
        for k in range(n):
            mix.put(a + k * 0.045, click(2200 + 30 * k, 0.015), 0.05)
        mix.put(b, blip(hz("E6"), 0.4, 0.15), 0.12)
    mix.put(26.4, impact(1.2), 0.18)
