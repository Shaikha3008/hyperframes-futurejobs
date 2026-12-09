"""Trailer score for the dramatic cut, synthesised from code, mixed with the narration.

usage: python trailer_score.py <vo_dir> <out_mix.wav>
"""
import sys

import numpy as np
import soundfile as sf
from pedalboard import Chorus, Compressor, Delay, Distortion, HighpassFilter, LadderFilter, Limiter, Pedalboard, Reverb

SR = 48000
DUR = 101.6
N = int(SR * DUR)
rng = np.random.default_rng(7)
tt = np.arange(N) / SR
NAMES = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}


def hz(n):
    return 440.0 * 2 ** ((12 * (int(n[-1]) + 1) + NAMES[n[:-1]] - 69) / 12)


def saw(f, n, ph=0.0):
    return 2 * ((f * np.arange(n) / SR + ph) % 1.0) - 1


def fx(sig, board):
    if sig.ndim == 1:
        sig = np.stack([sig, sig], 1)
    return board(sig.T.astype(np.float32), SR).T


out = np.zeros((N, 2))


def place(sig, t0, g=1.0):
    if sig.ndim == 1:
        sig = np.stack([sig, sig], 1)
    i = int(t0 * SR)
    j = min(N, i + len(sig))
    if j > i:
        out[i:j] += sig[: j - i] * g


def env(n, a, r, hold_exp=None):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na) ** 2
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 1.5
    return e


# ---------------------------------------------------------------- braam: low brass-like swell
def braam(t0, root="D1", length=4.5, g=1.0):
    n = int(length * SR)
    s = np.zeros(n)
    for note, amp in ((root, 1.0), (root[:-1] + str(int(root[-1]) + 1), 0.7), ("A" + str(int(root[-1]) + 1), 0.45)):
        f = hz(note) if note[0] != "A" or root[0] == "D" else hz(note)
        for det in (-0.25, 0.0, 0.3):
            s += saw(f * (1 + det / 100), n, rng.random()) * amp
    s *= env(n, 0.35, length * 0.7)
    s = fx(s * 0.12, Pedalboard([Distortion(drive_db=14), LadderFilter(mode=LadderFilter.Mode.LPF24, cutoff_hz=520, resonance=0.3),
                                 Reverb(room_size=0.95, wet_level=0.45, dry_level=0.75, width=1.0)]))
    # sub weight and a hit on the front
    x = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(hz(root) * 0.5 * (1 + 1.5 * np.exp(-x / 0.08))) / SR) * np.exp(-x / 1.6) * 0.5
    place(s, t0, g)
    place(sub, t0, g)
    hit(t0, g * 0.9)


def hit(t0, g=1.0):
    n = int(2.4 * SR)
    x = np.arange(n) / SR
    body = np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-x / 0.05)) / SR) * np.exp(-x / 0.55) * 0.7
    noise = rng.standard_normal(n) * np.exp(-x / 0.12) * 0.25
    noise = fx(noise, Pedalboard([LadderFilter(mode=LadderFilter.Mode.LPF12, cutoff_hz=2500), Reverb(room_size=0.9, wet_level=0.6)]))
    place(body, t0, g)
    place(noise, t0, g)


def riser(t1, length=2.2, g=1.0):
    n = int(length * SR)
    x = np.arange(n) / n
    nz = rng.standard_normal(n) * x**2.4 * 0.16
    nz = fx(nz, Pedalboard([HighpassFilter(cutoff_frequency_hz=1200), Reverb(room_size=0.8, wet_level=0.4)]))
    sw = np.sin(2 * np.pi * np.cumsum(180 + 1600 * x**2.2) / SR) * x**3 * 0.06
    place(nz, t1 - length, g)
    place(sw, t1 - length, g)


def reverse_swell(t1, note="D4", length=1.8, g=1.0):
    n = int(length * SR)
    x = np.arange(n) / SR
    s = (saw(hz(note), n) + saw(hz(note) * 1.5, n) * 0.5) * (x / length) ** 3 * 0.06
    place(fx(s, Pedalboard([LadderFilter(mode=LadderFilter.Mode.LPF12, cutoff_hz=1800), Reverb(room_size=0.9, wet_level=0.5)])), t1 - length, g)


# ---------------------------------------------------------------- cold open and tension (0 - 24)
braam(0.25, "D1", 5.0, 1.0)
# dark pad drone
n = int(24.5 * SR)
dr = np.zeros(n)
for note in ("D2", "A2", "F3", "C4"):
    for det in (-0.12, 0.1):
        dr += saw(hz(note) * (1 + det / 100), n, rng.random())
dr *= env(n, 4.0, 2.0) * 0.035
dr = fx(dr, Pedalboard([LadderFilter(mode=LadderFilter.Mode.LPF24, cutoff_hz=700, resonance=0.2), Chorus(rate_hz=0.2, mix=0.4),
                        Reverb(room_size=0.95, wet_level=0.5, dry_level=0.6)]))
place(dr, 1.0)
# ticking clock, accelerating, from 4.6 to 22
t = 4.6
k = 0
while t < 22.0:
    period = 1.0 - 0.5 * (t - 4.6) / 17.4
    nn = int(0.03 * SR)
    x = np.arange(nn) / SR
    tick = np.sin(2 * np.pi * (3200 if k % 2 else 2600) * x) * np.exp(-x / 0.006) * 0.12
    pan = 0.3 if k % 2 else -0.3
    place(np.stack([tick * (1 - pan), tick * (1 + pan)], 1), t)
    # heartbeat pulse on every other tick
    if k % 2 == 0:
        nh = int(0.5 * SR)
        xh = np.arange(nh) / SR
        place(np.sin(2 * np.pi * 52 * xh) * np.exp(-xh / 0.14) * 0.35, t)
    t += period
    k += 1
for c in (11.4, 17.8):
    hit(c, 0.45)
riser(22.0, 3.0, 1.0)
braam(22.0, "D1", 3.2, 1.1)  # "Will we be ready?" then silence until the proposal
reverse_swell(27.6, "D4", 2.0, 1.0)
braam(27.6, "F1", 4.5, 1.2)  # The 2050 Institute

# ---------------------------------------------------------------- the drive through the functions (30.4 - 83.5)
BPM = 108
B = 60 / BPM
t0, t1 = 30.4, 83.4
prog = [("D", ["D3", "A3", "D4", "F4", "A4", "D4", "F4", "A3"]), ("Bb", ["Bb2", "F3", "Bb3", "D4", "F4", "D4", "Bb3", "F3"]),
        ("F", ["F3", "C4", "F4", "A4", "C5", "A4", "F4", "C4"]), ("C", ["C3", "G3", "C4", "E4", "G4", "E4", "C4", "G3"])]
ost = np.zeros((N, 2))
step = B / 4
k = 0
t = t0
while t < t1:
    bar = int((t - t0) / (4 * B))
    name, notes = prog[(bar // 2) % 4]
    f = hz(notes[k % 8])
    nn = int(0.22 * SR)
    v = (saw(f, nn) * 0.6 + np.sign(np.sin(2 * np.pi * f * 0.5 * np.arange(nn) / SR)) * 0.4) * np.exp(-np.arange(nn) / SR / 0.06)
    acc = 1.0 if k % 4 == 0 else 0.6
    i = int(t * SR)
    ost[i:i + nn, 0] += v * 0.05 * acc
    ost[i:i + nn, 1] += v * 0.05 * acc
    k += 1
    t += step
ost = fx(ost, Pedalboard([LadderFilter(mode=LadderFilter.Mode.LPF24, cutoff_hz=1700, resonance=0.4), Delay(delay_seconds=B * 0.75, feedback=0.3, mix=0.25),
                          Reverb(room_size=0.6, wet_level=0.2, dry_level=0.85)]))
build = np.clip((tt - t0) / (t1 - t0), 0, 1)
gate = ((tt >= t0) & (tt < t1)).astype(float)
out += ost * ((0.45 + 0.75 * build) * gate)[:, None]
# low string-like pad under the drive
pad = np.zeros(N)
t = t0
while t < t1:
    bar = int((t - t0) / (4 * B))
    name, _ = prog[(bar // 2) % 4]
    root = {"D": "D2", "Bb": "Bb1", "F": "F2", "C": "C2"}[name]
    nn = int(8 * B * SR)
    s = np.zeros(nn)
    for mult in (1, 1.5, 2, 2.5 if name in ("F", "C") else 2.4):
        for det in (-0.15, 0.12):
            s += saw(hz(root) * mult * (1 + det / 100), nn, rng.random())
    s *= env(nn, 0.6, 0.6)
    i = int(t * SR)
    j = min(N, i + nn)
    pad[i:j] += s[: j - i] * 0.03
    t += 8 * B
pad = fx(pad, Pedalboard([LadderFilter(mode=LadderFilter.Mode.LPF24, cutoff_hz=900, resonance=0.2), Chorus(rate_hz=0.3, mix=0.5),
                          Reverb(room_size=0.9, wet_level=0.45, dry_level=0.7)]))
out += pad * (0.7 + 0.5 * build)[:, None]
# drums: kick from 38.4, snare-ish noise on 2 and 4 from 56
t = 38.43
k = 0
while t < t1:
    nn = int(0.4 * SR)
    x = np.arange(nn) / SR
    kick = np.sin(2 * np.pi * np.cumsum(48 + 110 * np.exp(-x / 0.03)) / SR) * np.exp(-x / 0.18) * 0.5
    place(kick, t, 0.8 + 0.3 * (t - 38.4) / 45)
    if t >= 56.0 and k % 2 == 1:
        nz = rng.standard_normal(int(0.25 * SR)) * np.exp(-np.arange(int(0.25 * SR)) / SR / 0.05) * 0.18
        place(fx(nz, Pedalboard([HighpassFilter(cutoff_frequency_hz=900), Reverb(room_size=0.5, wet_level=0.35)])), t, 0.9)
    t += B
    k += 1
for c in (33.23, 38.43, 50.23, 56.03, 64.03, 70.33, 78.73):
    hit(c, 0.6)
    riser(c, 1.2, 0.45)

# ---------------------------------------------------------------- the turn and the finale
braam(83.53, "D1", 3.0, 1.15)  # "The future will not wait."
reverse_swell(86.43, "A3", 2.4, 1.0)
# rising pad under the dusk shot
n = int(4.6 * SR)
s = np.zeros(n)
for note in ("F2", "C3", "A3", "E4", "G4"):
    for det in (-0.12, 0.14):
        s += saw(hz(note) * (1 + det / 100), n, rng.random())
s *= np.linspace(0.2, 1, n) ** 2 * 0.035
place(fx(s, Pedalboard([LadderFilter(mode=LadderFilter.Mode.LPF24, cutoff_hz=1400), Reverb(room_size=0.95, wet_level=0.5)])), 86.43)
riser(90.93, 3.0, 1.2)
braam(90.93, "F1", 6.0, 1.3)
# final chord, bright, ringing out
n = int(10.6 * SR)
s = np.zeros(n)
for note in ("F2", "C3", "F3", "A3", "C4", "E4", "G4", "A4", "C5"):
    for det in (-0.1, 0.0, 0.12):
        s += saw(hz(note) * (1 + det / 100), n, rng.random())
s *= env(n, 0.8, 5.0) * 0.022
place(fx(s, Pedalboard([LadderFilter(mode=LadderFilter.Mode.LPF24, cutoff_hz=2600, resonance=0.15), Chorus(rate_hz=0.25, mix=0.5),
                        Reverb(room_size=0.97, wet_level=0.55, dry_level=0.6, width=1.0)])), 90.93)
# glass bells on the tagline
for t, note in ((91.2, "C6"), (93.3, "F6"), (94.8, "A5"), (96.4, "C6"), (96.9, "F6")):
    nn = int(3 * SR)
    x = np.arange(nn) / SR
    v = np.sin(2 * np.pi * hz(note) * x + 2.0 * np.sin(2 * np.pi * hz(note) * 3.5 * x) * np.exp(-x / 0.4)) * np.exp(-x / 1.0) * 0.06
    place(fx(v, Pedalboard([Reverb(room_size=0.95, wet_level=0.55)])), t)

# ---------------------------------------------------------------- narration, ducking, master
VO = {"L01": 1.7, "L02": 4.8, "L03": 8.0, "L04": 11.5, "L05": 17.9, "L06": 22.4, "L07": 25.8, "L08": 27.95, "L09": 33.4,
      "L10": 38.7, "L11": 47.45, "L12": 50.5, "L13": 56.3, "L14": 64.3, "L15": 70.6, "L16": 78.95, "L17": 83.75,
      "L18": 87.0, "L19": 91.5}
vo = np.zeros(N)
for k_, t in VO.items():
    a, sr = sf.read(f"{sys.argv[1]}/{k_}.wav")
    if a.ndim > 1:
        a = a.mean(1)
    if sr != SR:
        a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
    i = int(t * SR)
    vo[i:i + len(a)] += a[: max(0, N - i)]
win = int(0.2 * SR)
ev = np.sqrt(np.convolve(vo**2, np.ones(win) / win, mode="same"))
ev = np.clip(ev / (ev.max() * 0.25), 0, 1)
ev = np.convolve(ev, np.ones(int(0.2 * SR)) / int(0.2 * SR), mode="same")
music = out * (1 - 0.45 * ev)[:, None]
music *= np.where(tt > DUR - 3, np.clip((DUR - tt) / 3, 0, 1), 1)[:, None]
music = Pedalboard([Compressor(threshold_db=-16, ratio=2.5, attack_ms=15, release_ms=200), Limiter(threshold_db=-2)])(music.T.astype(np.float32), SR).T
music = music / (np.abs(music).max() + 1e-9) * 0.5
voice = vo / (np.abs(vo).max() + 1e-9) * 0.62
voice = Pedalboard([HighpassFilter(cutoff_frequency_hz=70), Compressor(threshold_db=-20, ratio=3, attack_ms=5, release_ms=120),
                    Reverb(room_size=0.35, wet_level=0.08, dry_level=1.0)])(np.stack([voice, voice]).astype(np.float32), SR).T
mix = music + voice
mix = Limiter(threshold_db=-1.2)(mix.T.astype(np.float32), SR).T
sf.write(sys.argv[2], mix, SR)
sf.write(sys.argv[2].replace(".wav", "_music.wav"), music, SR)
print("written", sys.argv[2], round(float(np.abs(mix).max()), 3))
