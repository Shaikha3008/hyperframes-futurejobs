"""Futuristic score for the five-functions cut: synthesised from code, no samples.

Pulsing arpeggio, detuned pad with filter swells, sub drops and risers on every scene change,
glassy shimmer, digital blips on the interface reveals. Ducked under the narration.

usage: python score_fn.py <out.wav> <voice_dir>
"""

import os
import sys

import numpy as np
import soundfile as sf
from pedalboard import Chorus, Compressor, Delay, HighpassFilter, LadderFilter, Limiter, Pedalboard, Reverb

SR = 48000
DUR = 124.0
N = int(SR * DUR)
BPM = 100
BEAT = 60 / BPM
rng = np.random.default_rng(2050)

NAMES = {"C": 0, "C#": 1, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}


def hz(n):
    name, octv = n[:-1], int(n[-1])
    return 440.0 * 2 ** ((12 * (octv + 1) + NAMES[name] - 69) / 12)


# scene changes of the edit (seconds)
CUTS = [12.0, 25.0, 40.5, 52.5, 66.5, 82.5, 92.5, 105.0]
# chords: pad voicing, arp notes
CH = {
    "Dsus2": (["D2", "A2", "E3", "A3", "D4"], ["D4", "E4", "A4", "D5", "E5", "A4"]),
    "Bbmaj7": (["Bb1", "F2", "A3", "D4", "F4"], ["Bb3", "D4", "F4", "A4", "D5", "F4"]),
    "Fmaj9": (["F2", "C3", "E3", "G3", "A3"], ["F4", "A4", "C5", "E5", "G5", "C5"]),
    "Csus": (["C2", "G2", "D3", "G3", "C4"], ["C4", "D4", "G4", "C5", "D5", "G4"]),
    "Gm9": (["G1", "D2", "Bb3", "F4", "A4"], ["G4", "Bb4", "D5", "F5", "A5", "D5"]),
}
PROG = ["Dsus2", "Bbmaj7", "Fmaj9", "Csus"]
BAR = 4 * BEAT


def chord_at(t):
    if t >= 113.7:
        return "Fmaj9"
    if 105 <= t < 113.7:
        return "Gm9" if t < 109.5 else "Csus"
    return PROG[int(t // (2 * BAR)) % 4]


def env_adsr(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def saw(f, n, phase=0.0):
    t = np.arange(n) / SR
    return 2 * ((f * t + phase) % 1.0) - 1


out = np.zeros((N, 2))


def place(sig, t0, gain=1.0):
    i = int(t0 * SR)
    if sig.ndim == 1:
        sig = np.stack([sig, sig], 1)
    j = min(N, i + len(sig))
    if j > i:
        out[i:j] += sig[: j - i] * gain


# ---------------------------------------------------------------- pad (detuned saws, slow filter)
pad = np.zeros((N, 2))
seg = 2 * BAR
t = 0.0
while t < DUR:
    name = chord_at(t + 0.01)
    length = min(seg, DUR - t)
    if 105 <= t < 113.7:
        length = min(length, (109.5 if t < 109.5 else 113.7) - t)
    if t >= 113.7:
        length = DUR - t
    n = int((length + 1.5) * SR)
    s = np.zeros((n, 2))
    for note in CH[name][0]:
        f = hz(note)
        for k, det in enumerate((-0.11, -0.04, 0.0, 0.05, 0.12)):
            ph = rng.random()
            v = saw(f * (1 + det / 100 * 6), n, ph) * 0.06
            pan = (k - 2) / 2.5
            s[:, 0] += v * (1 - pan) / 2
            s[:, 1] += v * (1 + pan) / 2
    s *= env_adsr(n, 1.2, 1.5)[:, None]
    i = int(t * SR)
    j = min(N, i + n)
    pad[i:j] += s[: j - i]
    t += length
pad_fx = Pedalboard([LadderFilter(mode=LadderFilter.Mode.LPF24, cutoff_hz=1100, resonance=0.25), Chorus(rate_hz=0.3, depth=0.4, mix=0.4),
                     Reverb(room_size=0.9, wet_level=0.45, dry_level=0.6, width=1.0)])
pad = pad_fx(pad.T.astype(np.float32), SR).T
# swells: open into each scene, breathe with the beat (sidechain-like pump)
tt = np.arange(N) / SR
pump = 1 - 0.35 * np.exp(-((tt % BEAT) / 0.12))
pump[tt < 12] = 1.0
pump[(tt > 105) & (tt < 113.7)] = 1.0
swell = 0.55 + 0.45 * np.clip((tt - 0) / 10, 0, 1)
out += pad * (pump * swell)[:, None] * 0.9

# ---------------------------------------------------------------- arpeggio (16ths, pluck, ping-pong delay)
arp = np.zeros((N, 2))
step = BEAT / 4
k = 0
t = 12.0
while t < 104.6:
    name = chord_at(t)
    notes = CH[name][1]
    f = hz(notes[k % len(notes)]) * (2 if (k // 16) % 4 == 3 and k % 4 == 2 else 1)
    n = int(0.32 * SR)
    v = (np.sign(np.sin(2 * np.pi * f * np.arange(n) / SR)) * 0.5 + saw(f * 1.003, n) * 0.5)
    v *= np.exp(-np.arange(n) / SR / 0.07)
    acc = 1.0 if k % 4 == 0 else 0.62
    pan = 0.35 * np.sin(k * 0.7)
    seg_ = np.stack([v * (1 - pan), v * (1 + pan)], 1) * 0.06 * acc
    i = int(t * SR)
    j = min(N, i + n)
    arp[i:j] += seg_[: j - i]
    k += 1
    t += step
# arp also returns softly under the end card
t, k = 113.7, 0
while t < 122.0:
    notes = CH["Fmaj9"][1]
    f = hz(notes[k % len(notes)])
    n = int(0.4 * SR)
    v = np.sin(2 * np.pi * f * np.arange(n) / SR) * np.exp(-np.arange(n) / SR / 0.12)
    place_i = int(t * SR)
    arp[place_i:place_i + n] += np.stack([v, v], 1)[: max(0, min(n, N - place_i))] * 0.05
    k += 1
    t += BEAT / 2
arp_fx = Pedalboard([LadderFilter(mode=LadderFilter.Mode.LPF12, cutoff_hz=2600, resonance=0.35),
                     Delay(delay_seconds=BEAT * 0.75, feedback=0.38, mix=0.32), Reverb(room_size=0.6, wet_level=0.25, dry_level=0.8)])
arp = arp_fx(arp.T.astype(np.float32), SR).T
# arp density builds through the film
arp_gain = np.clip((tt - 12) / 30, 0, 1) * 0.7 + 0.3
out += arp * arp_gain[:, None]

# ---------------------------------------------------------------- sub drops, risers and booms on the cuts
for c in CUTS:
    # riser: filtered noise + rising sine, 1.6 s before the cut
    n = int(1.6 * SR)
    x = np.arange(n) / n
    noise = rng.standard_normal(n) * x**2.2 * 0.12
    noise = Pedalboard([HighpassFilter(cutoff_frequency_hz=1800)])(noise.astype(np.float32)[None, :], SR)[0]
    fsw = 300 + 1500 * x**2
    sine = np.sin(2 * np.pi * np.cumsum(fsw) / SR) * x**3 * 0.05
    place(noise + sine, c - 1.6, 0.9)
    # boom: pitch-dropping sine with a soft click
    n = int(2.2 * SR)
    x = np.arange(n) / SR
    f = 34 + 52 * np.exp(-x / 0.09)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x / 0.7) * 0.55
    boom[: int(0.004 * SR)] += rng.standard_normal(int(0.004 * SR)) * 0.2
    place(boom, c, 0.8 if c != 105.0 else 1.0)

# big end swell into the lockup
n = int(3.5 * SR)
x = np.arange(n) / n
noise = rng.standard_normal(n) * x**2.5 * 0.1
noise = Pedalboard([HighpassFilter(cutoff_frequency_hz=900), Reverb(room_size=0.95, wet_level=0.5)])(noise.astype(np.float32)[None, :], SR)[0]
place(noise, 113.7 - 3.5)
n = int(5 * SR)
x = np.arange(n) / SR
boom = np.sin(2 * np.pi * np.cumsum(30 + 40 * np.exp(-x / 0.12)) / SR) * np.exp(-x / 1.4) * 0.6
place(boom, 113.7)

# ---------------------------------------------------------------- shimmer bells (FM, glassy) and digital blips
bell = np.zeros((N, 2))
bells = [(13.0, "A5"), (16.0, "E6"), (25.4, "D6"), (29.0, "A5"), (40.8, "F6"), (44.0, "C6"), (52.8, "A5"), (56.0, "E6"),
         (66.8, "G5"), (70.0, "D6"), (82.8, "E6"), (86.0, "A5"), (92.8, "C6"), (105.3, "D6"), (113.9, "C6"), (114.3, "F6"),
         (115.9, "A5"), (117.4, "C6"), (119.0, "F5")]
for (t0, note) in bells:
    f = hz(note)
    n = int(3.0 * SR)
    x = np.arange(n) / SR
    mod = np.sin(2 * np.pi * f * 3.5 * x) * 2.2 * np.exp(-x / 0.4)
    v = np.sin(2 * np.pi * f * x + mod) * np.exp(-x / 0.9) * 0.05
    pan = rng.uniform(-0.6, 0.6)
    i = int(t0 * SR)
    j = min(N, i + n)
    bell[i:j] += np.stack([v * (1 - pan), v * (1 + pan)], 1)[: j - i]
bell = Pedalboard([Delay(delay_seconds=BEAT / 2, feedback=0.3, mix=0.25), Reverb(room_size=0.95, wet_level=0.55, dry_level=0.5)])(
    bell.T.astype(np.float32), SR).T
out += bell

blips = [2.6, 3.3, 4.1, 4.9, 5.7]  # (local to the functions scene: added at +12 below)
ui = [14.4 + i * 0.7 for i in range(5)] + [26.4 + i * 0.35 for i in range(7)] + [32.2, 33.6, 34.9, 36.6,
      41.8, 42.7, 43.6, 45.6, 47.6, 54.0, 56.5, 57.0, 57.5, 58.0, 61.8, 62.6, 68.4, 70.0, 72.2, 74.6, 84.0, 85.0, 85.4,
      93.0, 97.6, 99.2, 101.6, 106.4, 108.4]
for i, t0 in enumerate(ui):
    n = int(0.09 * SR)
    x = np.arange(n) / SR
    f0 = 1800 + (i % 5) * 320
    v = np.sin(2 * np.pi * (f0 * x + 2400 * x * x)) * np.exp(-x / 0.025) * 0.045
    pan = 0.5 * np.sin(i * 1.3)
    place(np.stack([v * (1 - pan), v * (1 + pan)], 1), t0)
    # a softer echo, as if a display answered
    place(np.stack([v * (1 + pan), v * (1 - pan)], 1) * 0.4, t0 + BEAT / 2)

# ---------------------------------------------------------------- low drone under the opening and the observatory
n = int(40 * SR)
x = np.arange(n) / SR
drone = (saw(hz("D1"), n) + saw(hz("D1") * 1.004, n)) * 0.05
drone = Pedalboard([LadderFilter(mode=LadderFilter.Mode.LPF24, cutoff_hz=220, resonance=0.4)])(drone.astype(np.float32)[None, :], SR)[0]
drone *= env_adsr(n, 3.0, 6.0)
place(drone, 0.0, 1.0)

# ---------------------------------------------------------------- duck under the narration, master
vdir = sys.argv[2]
starts = {"o1": 1.2, "n2": 12.6, "n3": 25.4, "n4": 40.6, "n5": 52.7, "n6": 66.6, "n7": 82.6, "n8": 105.6, "n10": 114.0}
vo = np.zeros(N)
for k_, t0 in starts.items():
    p = os.path.join(vdir, k_ + ".wav")
    a, sr = sf.read(p)
    if a.ndim > 1:
        a = a.mean(1)
    if sr != SR:
        a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
    i = int(t0 * SR)
    vo[i:i + len(a)] += a[: max(0, N - i)]
win = int(0.25 * SR)
envv = np.sqrt(np.convolve(vo**2, np.ones(win) / win, mode="same"))
envv = np.clip(envv / (envv.max() * 0.25 + 1e-9), 0, 1)
k_ = int(0.15 * SR)
envv = np.convolve(envv, np.ones(k_) / k_, mode="same")
duck = 1 - 0.5 * envv
out *= duck[:, None]
out *= env_adsr(N, 0.4, 3.5)[:, None]
master = Pedalboard([Compressor(threshold_db=-18, ratio=2.5, attack_ms=20, release_ms=250), Limiter(threshold_db=-1.5)])
out = master(out.T.astype(np.float32), SR).T
peak = np.abs(out).max()
out = out / peak * 0.89
sf.write(sys.argv[1], out, SR)
print("score written", sys.argv[1], round(float(peak), 3))
