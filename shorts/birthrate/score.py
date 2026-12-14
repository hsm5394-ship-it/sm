"""Score for the birth-rate short: a low minor bed that falls with the line, one note per year pitched by the
fertility rate (a sonified chart), a hit on each record, a riser into the twist and a brighter bed for the rebound.

    python run_sfx.py shorts/birthrate/score.py
"""
import os

from sfx.score_kit import bed, chords, hz
from sfx.synth import blip, chime, impact, pop, riser, whoosh

TIMELINE = "timeline.json"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "birthrate-score.wav")
TARGET_LUFS = -14.0
SEED = 5

TFR = {1970:4.53,1971:4.54,1972:4.12,1973:4.07,1974:3.77,1975:3.43,1976:3.00,1977:2.99,1978:2.64,1979:2.90,
1980:2.82,1981:2.57,1982:2.39,1983:2.06,1984:1.74,1985:1.66,1986:1.58,1987:1.53,1988:1.55,1989:1.56,1990:1.57,
1991:1.71,1992:1.76,1993:1.654,1994:1.656,1995:1.634,1996:1.574,1997:1.537,1998:1.464,1999:1.425,2000:1.480,
2001:1.309,2002:1.178,2003:1.191,2004:1.164,2005:1.085,2006:1.132,2007:1.259,2008:1.192,2009:1.149,2010:1.226,
2011:1.244,2012:1.297,2013:1.187,2014:1.205,2015:1.239,2016:1.172,2017:1.052,2018:0.977,2019:0.918,2020:0.837,
2021:0.808,2022:0.778,2023:0.721,2024:0.748,2025:0.800}
# same keyframes as index.html yearAt()
YK = [(2.6,1970),(6.2,1983),(7.1,1983),(9.4,2002),(10.3,2002),(12.8,2018),(13.7,2018),(15.4,2023)]
SCALE = [hz(n) for n in "A3 C4 D4 E4 G4 A4 C5 D5 E5 G5 A5".split()]  # A minor pentatonic


def year_at(t):
    if t <= YK[0][0]:
        return YK[0][1]
    for (t0, y0), (t1, y1) in zip(YK, YK[1:]):
        if t <= t1:
            x = (t - t0) / (t1 - t0)
            e = 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
            return y0 + (y1 - y0) * e
    return YK[-1][1]


def note_for(v):
    i = round((v - 0.7) / (4.6 - 0.7) * (len(SCALE) - 1))
    return SCALE[max(0, min(len(SCALE) - 1, i))]


def score(mix, tl):
    sad = chords("Am9:A2 E3 G3 B3 C4/A1", "Fmaj7:F2 C3 E3 A3/F1", "Dm9:D3 F3 A3 C4 E4/D2", "Em7:E2 B2 D3 G3/E1")
    hope = chords("Cmaj9:C3 E3 G3 B3 D4/C2", "G6:G2 D3 E3 B3/G1", "Am9:A2 E3 G3 B3 C4/A1", "Fmaj9:F2 C3 E3 G3 A3/F1")
    l, r, low, dr = bed(21.6, 84, sad, kicks=(0,), snares=(), hats=0, keys_vel=0.6, keys_lp=2600)
    mix.put_stereo(0, l, r, 0.13)
    mix.put(0, low, 0.11)
    l, r, low, dr = bed(8.9, 92, hope, kicks=(0, 2.5), snares=(2,), hats=8, keys_vel=0.75, keys_lp=4200, drums_from=0)
    mix.put_stereo(21.2, l, r, 0.13)
    mix.put(21.2, low, 0.11)
    mix.put(21.2, dr, 0.05)

    # one note per year as the line passes it
    t, prev = 2.6, 1970
    mix.put(2.6, blip(note_for(TFR[1970]), 0.3, 0.1), 0.12)
    while t < 15.45:
        y = int(year_at(t))
        if y > prev:
            mix.put(t, blip(note_for(TFR[y]), 0.26, 0.09), 0.09)
            prev = y
        t += 1 / 240
    for name, at in tl["beats"].items():
        mix.put(at, pop(500, 900, 0.16), 0.16)
    mix.put(tl["beats"]["y2023"], impact(1.4), 0.32)
    mix.put(tl["dots"] - 0.15, whoosh(0.6, 300, 2400, 0.5), 0.12)
    for k in range(10):
        mix.put(tl["dots"] + 0.2 + k * 0.08, blip(SCALE[k % 6 + 3], 0.18, 0.06), 0.05)
    mix.put(tl["dots_2023"] + 0.2, blip(SCALE[0], 0.4, 0.15), 0.12)
    mix.put(tl["ratio"], pop(300, 600, 0.18), 0.16)
    mix.put(tl["twist"] - 1.4, riser(1.4, 260, 4200), 0.10)
    mix.put(tl["rebound"]["y2024"], chime([hz("E5"), hz("G5"), hz("C6")], 1.6, 0.6), 0.14)
    mix.put(tl["rebound"]["y2025"], chime([hz("G5"), hz("B5"), hz("D6")], 1.8, 0.7), 0.16)
    mix.put(tl["outro"], whoosh(0.5, 2000, 400, 0.4), 0.08)
