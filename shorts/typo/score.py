"""Score for the weekly AI-news short: a driving 118 bpm bed, a hit on every type slam, a riser into each story
and a tick run under every rolling number."""
import os

from sfx.score_kit import bed, chords, hz
from sfx.synth import blip, click, impact, kick, pop, riser, whoosh

TIMELINE = "timeline.json"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "typo-score.wav")
TARGET_LUFS = -14.0
SEED = 3
HITS = [1.2, 2.1, 4.4, 8.0, 11.0, 12.2, 17.6, 20.6, 22.2, 23.6, 26.0]
STORIES = [3.5, 6.4, 12.2, 19.6]
ROLLS = [(1.2, 2.1), (3.7, 4.4), (8.0, 10.6), (17.6, 17.9)]


def score(mix, tl):
    ch = chords("Am9:A2 E3 G3 B3 C4/A1", "Fmaj7:F2 C3 E3 A3/F1", "Dm9:D3 F3 A3 C4 E4/D2", "Em7:E2 B2 D3 G3/E1")
    l, r, low, dr = bed(tl["duration"], 92, ch, [(0.5, hz("B5")), (1.5, hz("D6")), (2.5, hz("A5"))],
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
