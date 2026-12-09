"""Original score for The 2050 Institute: synthesized from code, no samples.

Atmospheric and futuristic, building toward an emotional, human ending (script direction).
96 bpm, D minor resolving to F major. Cues follow the picture edit (see CUES).

usage: python score.py <out.wav> [vo_a.wav vo_b.wav]  -> writes the dry mix, and ducked
versions when the narration stems are given.
"""

import sys

import numpy as np
import soundfile as sf
from pedalboard import Chorus, Compressor, HighpassFilter, LadderFilter, Limiter, LowpassFilter, Pedalboard
from scipy.signal import fftconvolve

SR = 48000
DUR = 124.0
N = int(SR * DUR)
BPM = 96
BEAT = 60 / BPM
BAR = 4 * BEAT
rng = np.random.default_rng(2050)

# ---------------------------------------------------------------- notes

NAMES = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6,
         "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def hz(n):
    """'A4' -> 440."""
    name, octv = n[:-1], int(n[-1])
    midi = 12 * (octv + 1) + NAMES[name]
    return 440.0 * 2 ** ((midi - 69) / 12)


CHORDS = {
    "Dm9": ["D3", "A3", "C4", "F4", "E4"],
    "Bbmaj7": ["Bb2", "F3", "A3", "D4", "F4"],
    "Fadd9": ["F2", "C3", "A3", "G4", "C4"],
    "C6sus": ["C3", "G3", "D4", "F4", "A3"],
    "Gm9": ["G2", "D3", "Bb3", "F4", "A4"],
    "A7sus": ["A2", "E3", "G3", "D4", "E4"],
    "Dm": ["D3", "A3", "D4", "F4", "A4"],
    "Bb": ["Bb2", "F3", "Bb3", "D4", "F4"],
    "F": ["F2", "C3", "F3", "A3", "C4"],
    "C": ["C3", "G3", "C4", "E4", "G4"],
    "F/A": ["A2", "F3", "A3", "C4", "F4"],
    "Bbmaj9": ["Bb2", "F3", "A3", "C4", "D4"],
    "Csus": ["C3", "G3", "C4", "F4", "G4"],
    "Fmaj9": ["F2", "C3", "E3", "G3", "A3", "C4", "E4"],
}

# (start time, chord) for the harmony bed. Times follow the edit.
HARMONY = []


def seq(t0, t1, chords, length=BAR):
    t, i = t0, 0
    while t < t1 - 0.01:
        HARMONY.append((t, min(t + length, t1), chords[i % len(chords)]))
        t += length
        i += 1


seq(0.0, 12.0, ["Dm9"], 12.0)
seq(12.0, 43.0, ["Dm9", "Bbmaj7", "Fadd9", "C6sus"])
seq(43.0, 50.0, ["Gm9", "A7sus"], 3.5)
seq(50.0, 83.0, ["Dm", "Bb", "F", "C"])
seq(83.0, 105.0, ["Bb", "C", "Dm", "F/A", "Gm9", "Bb", "Csus", "C"], 22.0 / 8)
seq(105.0, 113.4, ["Bbmaj9", "F/A", "Gm9", "Csus"], 8.4 / 4)
seq(113.4, DUR, ["Fmaj9"], DUR - 113.4)

# ---------------------------------------------------------------- oscillators


def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def polyblep_saw(freq, dur, phase0=0.0):
    t = t_axis(dur)
    dt = freq / SR
    ph = (phase0 + freq * t) % 1.0
    y = 2 * ph - 1
    # polyBLEP correction around the discontinuity
    m = ph < dt
    x = ph[m] / dt
    y[m] -= x + x - x * x - 1
    m = ph > 1 - dt
    x = (ph[m] - 1) / dt
    y[m] -= x * x + x + x + 1
    return y


def env_adsr(n, a, d, s, r, sr=SR):
    e = np.full(n, s, dtype=np.float64)
    na, nd, nr = int(a * sr), int(d * sr), int(r * sr)
    na = min(na, n)
    e[:na] = np.linspace(0, 1, na, endpoint=False) ** 1.6
    nd = min(nd, n - na)
    e[na : na + nd] = np.linspace(1, s, nd)
    nr = min(nr, n)
    if nr:
        e[n - nr :] *= np.linspace(1, 0, nr) ** 1.5
    return e


def place(buf, sig, t, gain=1.0):
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    if sig.ndim == 1 and buf.ndim == 2:
        buf[i:j] += (sig[: j - i] * gain)[:, None]
    else:
        buf[i:j] += sig[: j - i] * gain


def pan(sig, p):
    """p in [-1, 1], equal power."""
    a = (p + 1) * np.pi / 4
    return np.stack([sig * np.cos(a), sig * np.sin(a)], axis=1)


# ---------------------------------------------------------------- instruments


def pad_note(f, dur, bright=1.0):
    n = int(dur * SR)
    sig = np.zeros((n, 2))
    for v in range(6):
        cents = (v - 2.5) * 7.0
        ff = f * 2 ** (cents / 1200)
        s = polyblep_saw(ff, dur, rng.random())
        sig += pan(s, (v - 2.5) / 2.8)
    sig /= 6
    return sig


def pluck(f, dur=1.6, bright=1.0):
    t = t_axis(dur)
    y = np.zeros_like(t)
    for k in range(1, 11):
        amp = 1 / k**1.25
        dec = 2.6 * (1 + 0.55 * k) / bright
        y += amp * np.sin(2 * np.pi * f * k * (1 + 0.0007 * k * k) * t) * np.exp(-dec * t)
    att = np.minimum(1, t / 0.004)
    return y * att * 0.35


def bell(f, dur=4.0, index=3.0, ratio=3.5):
    t = t_axis(dur)
    I = index * np.exp(-t * 2.2) + 0.3
    y = np.sin(2 * np.pi * f * t + I * np.sin(2 * np.pi * f * ratio * t))
    y += 0.4 * np.sin(2 * np.pi * f * 2.001 * t) * np.exp(-t * 1.5)
    return y * np.exp(-t * 1.05) * np.minimum(1, t / 0.003) * 0.3


def sub_note(f, dur):
    t = t_axis(dur)
    y = np.sin(2 * np.pi * f * t) + 0.18 * np.sin(4 * np.pi * f * t)
    return np.tanh(1.4 * y) * env_adsr(len(t), 0.02, 0.3, 0.75, min(0.25, dur * 0.4))


def kick(gain=1.0):
    t = t_axis(0.6)
    f = 46 + 95 * np.exp(-t * 38)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-t * 6.5)
    y += rng.standard_normal(len(t)) * np.exp(-t * 400) * 0.25
    return np.tanh(1.6 * y) * gain


def tick(gain=1.0, length=0.05):
    t = t_axis(length)
    return rng.standard_normal(len(t)) * np.exp(-t * 90) * gain


def tom(f=90, gain=1.0):
    t = t_axis(0.8)
    fr = f * (1 + 0.6 * np.exp(-t * 20))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    return np.sin(ph) * np.exp(-t * 5) * gain


def riser(dur, f0=220, f1=1760):
    t = t_axis(dur)
    u = t / dur
    noise = rng.standard_normal(len(t))
    # sweep a band through the noise in short blocks
    out = np.zeros_like(noise)
    blk = 2048
    lp = LowpassFilter(cutoff_frequency_hz=400)
    hp = HighpassFilter(cutoff_frequency_hz=200)
    for i in range(0, len(t), blk):
        c = 300 * (40 ** (i / len(t)))
        lp.cutoff_frequency_hz = c * 1.6
        hp.cutoff_frequency_hz = c * 0.6
        out[i : i + blk] = hp(lp(noise[i : i + blk].astype(np.float32), SR, reset=False), SR, reset=False)
    fr = f0 * (f1 / f0) ** (u**1.5)
    tone = np.sin(2 * np.pi * np.cumsum(fr) / SR) * 0.25
    return (out * 0.6 + tone) * (u**2.2)


def impact():
    t = t_axis(5.0)
    y = np.sin(2 * np.pi * 42 * t * (1 + 0.4 * np.exp(-t * 8))) * np.exp(-t * 0.9)
    y += rng.standard_normal(len(t)) * np.exp(-t * 14) * 0.5
    return np.tanh(1.2 * y)


# ---------------------------------------------------------------- reverb


def make_ir(seconds=4.2, rt60=3.4, predelay=0.02):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    decay = np.exp(-6.91 * t / rt60)
    ir = rng.standard_normal((n, 2)) * decay[:, None]
    # darker tail: progressively low-passed by blending with a smoothed copy
    k = np.ones(48) / 48
    smooth = np.stack([np.convolve(ir[:, c], k, mode="same") for c in (0, 1)], axis=1)
    mix = np.clip(t / seconds * 1.6, 0, 1)[:, None]
    ir = ir * (1 - mix) + smooth * mix * 3.0
    ir[: int(predelay * SR)] = 0
    ir /= np.sqrt((ir**2).sum(axis=0, keepdims=True))
    return ir


IR = make_ir()


def reverb(x, wet=0.35, dry=1.0):
    y = np.stack([fftconvolve(x[:, c], IR[:, c])[: len(x)] for c in (0, 1)], axis=1)
    return x * dry + y * wet


def fx(x, board):
    return board(x.T.astype(np.float32), SR).T.astype(np.float64)


# ---------------------------------------------------------------- arrangement


def build():
    pad = np.zeros((N, 2))
    strings = np.zeros((N, 2))
    arp = np.zeros((N, 2))
    bells = np.zeros((N, 2))
    sub = np.zeros((N, 2))
    drums = np.zeros((N, 2))
    fxb = np.zeros((N, 2))

    # pad bed with section-dependent level
    def pad_level(t):
        if t < 12:
            return 0.55
        if t < 43:
            return 0.5
        if t < 50:
            return 0.62
        if t < 83:
            return 0.42
        if t < 105:
            return 0.5
        return 0.7

    for (t0, t1, ch) in HARMONY:
        dur = t1 - t0 + 1.6
        for i, nn in enumerate(CHORDS[ch]):
            f = hz(nn)
            s = pad_note(f, dur)
            a = 2.5 if t0 < 1 else 0.9
            e = env_adsr(len(s), a, 0.5, 0.85, 1.6)
            place(pad, s * e[:, None], max(0.0, t0 - 0.15), 0.11 * pad_level(t0))
        # string ensemble an octave up from the build onward
        if t0 >= 83:
            for nn in CHORDS[ch][1:]:
                f = hz(nn) * 2
                s = pad_note(f, dur)
                e = env_adsr(len(s), 1.4 if t0 < 105 else 2.0, 0.5, 0.9, 1.8)
                lvl = 0.05 + 0.05 * min(1, (t0 - 83) / 22)
                if t0 >= 105:
                    lvl = 0.11
                place(strings, s * e[:, None], t0, lvl)

    # arpeggio: 8ths, from the gallery onward, thinned for the choice
    def arp_section(t0, t1, gain, bright=1.0, pattern=(0, 2, 3, 4, 3, 2, 1, 3)):
        t = t0
        k = 0
        while t < t1:
            ch = next((c for (a, b, c) in HARMONY if a <= t < b), "Dm9")
            notes = CHORDS[ch]
            idx = pattern[k % len(pattern)] % len(notes)
            f = hz(notes[idx]) * (2 if idx < 2 else 1) * 2
            p = pluck(f, 1.4, bright)
            accent = 1.0 if k % 4 == 0 else 0.72
            place(arp, pan(p, 0.35 * np.sin(k * 0.9)), t, gain * accent)
            t += BEAT / 2
            k += 1

    arp_section(13.0, 43.0, 0.32, 0.9)
    arp_section(50.0, 83.0, 0.36, 1.15)
    arp_section(83.0, 104.6, 0.4, 1.3, (0, 2, 4, 3, 1, 3, 4, 2))
    # sparse glass plucks in the arrival
    for i, (t, nn) in enumerate([(1.6, "A5"), (3.4, "E5"), (5.9, "F5"), (7.6, "C6"), (9.2, "E5")]):
        place(arp, pan(pluck(hz(nn), 2.2, 0.7), (-0.5, 0.5)[i % 2]), t, 0.3)

    # bells: the human motif, in the closing
    motif = [(105.6, "A5"), (106.85, "C6"), (108.1, "G5"), (109.4, "F5"), (110.7, "E5"), (111.95, "C5"),
             (113.5, "A5"), (114.1, "C6"), (114.7, "E6"), (116.0, "G5"), (117.3, "A5"), (118.9, "F5")]
    for i, (t, nn) in enumerate(motif):
        place(bells, pan(bell(hz(nn), 4.5), (-0.4, 0.4)[i % 2]), t, 0.32)
    # bell accents marking the intelligence engine
    for t, nn in [(28.2, "D6"), (33.2, "F6"), (38.2, "A5")]:
        place(bells, pan(bell(hz(nn), 3.0, 2.0, 1.4), 0.0), t, 0.14)

    # sub bass: quarter pulse in intel and branch, long notes elsewhere
    for (t0, t1, ch) in HARMONY:
        root = hz(CHORDS[ch][0]) / 2
        if 27 <= t0 < 43 or 50 <= t0 < 105:
            t = t0
            while t < t1 - 0.01:
                place(sub, pan(sub_note(root, BEAT * 0.9), 0), t, 0.2)
                t += BEAT
        elif t0 >= 105 or t0 < 12:
            s = sub_note(root, t1 - t0 + 0.8) * env_adsr(int((t1 - t0 + 0.8) * SR), 1.2, 0.2, 1, 1.0)
            place(sub, pan(s, 0), t0, 0.09 if t0 >= 105 else 0.05)

    # drums
    def groove(t0, t1, kick_g, tick_g, half=False, toms=False):
        t = t0
        b = 0
        while t < t1 - 0.01:
            if b % 4 == 0 or (not half and b % 4 == 2):
                place(drums, pan(kick(), 0), t, kick_g)
            for s16 in range(4):
                g = tick_g * (1.0 if s16 == 2 else 0.45)
                place(drums, pan(tick(), 0.25 if s16 % 2 else -0.2), t + s16 * BEAT / 4, g)
            if toms and b % 8 == 7:
                for j, ff in enumerate((120, 100, 82)):
                    place(drums, pan(tom(ff), (-0.4, 0, 0.4)[j]), t + j * BEAT / 3, 0.35)
            t += BEAT
            b += 1

    groove(27.0, 43.0, 0.0, 0.045)
    # heartbeat under the choice
    for t in np.arange(43.4, 49.6, BEAT * 2):
        place(drums, pan(kick(0.8), 0), t, 0.45)
        place(drums, pan(kick(0.5), 0), t + 0.22, 0.25)
    groove(50.0, 83.0, 0.42, 0.06, half=True)
    groove(83.0, 104.6, 0.55, 0.08, toms=True)

    # transitions
    place(fxb, pan(riser(4.2, 180, 1200), 0), 6.4, 0.16)
    place(fxb, pan(riser(5.5, 200, 1500), 0), 44.6, 0.2)
    place(fxb, pan(riser(5.0, 220, 1760), 0), 100.0, 0.24)
    place(fxb, pan(riser(4.0, 220, 1500), 0), 109.6, 0.18)
    place(fxb, pan(impact(), 0), 50.0, 0.35)
    place(fxb, pan(impact(), 0), 113.4, 0.5)
    place(fxb, pan(impact(), 0), 12.0, 0.22)

    # processing per bus
    pad = fx(pad, Pedalboard([LadderFilter(mode=LadderFilter.Mode.LPF24, cutoff_hz=2200, resonance=0.1), Chorus(rate_hz=0.25, depth=0.35, mix=0.4)]))
    strings = fx(strings, Pedalboard([LowpassFilter(cutoff_frequency_hz=5200), HighpassFilter(cutoff_frequency_hz=220), Chorus(rate_hz=0.4, depth=0.3, mix=0.35)]))
    arp = fx(arp, Pedalboard([HighpassFilter(cutoff_frequency_hz=250)]))
    # tempo-synced dotted-8th echo for the arp, done by hand so it stays exact
    d = int(BEAT * 0.75 * SR)
    echo = np.zeros_like(arp)
    src = arp.copy()
    for k in range(1, 5):
        g = 0.38**k
        sh = np.zeros_like(arp)
        sh[d * k :] = src[: -d * k]
        if k % 2:
            sh = sh[:, ::-1]
        echo += sh * g
    arp = arp + echo * 0.8
    drums = fx(drums, Pedalboard([Compressor(threshold_db=-14, ratio=3, attack_ms=5, release_ms=120)]))
    tick_hp = fx(drums, Pedalboard([HighpassFilter(cutoff_frequency_hz=30)]))
    drums = tick_hp

    mix = (
        reverb(pad, 0.45)
        + reverb(strings, 0.55)
        + reverb(arp, 0.4)
        + reverb(bells, 0.6)
        + sub
        + reverb(drums, 0.12)
        + reverb(fxb, 0.5)
    )
    # fade in and the final tail
    t = np.arange(N) / SR
    fade = np.clip(t / 1.5, 0, 1) * np.clip((DUR - t) / 3.2, 0, 1)
    mix *= fade[:, None]
    mix = fx(mix, Pedalboard([HighpassFilter(cutoff_frequency_hz=28), Compressor(threshold_db=-16, ratio=2, attack_ms=30, release_ms=300), Limiter(threshold_db=-1.5, release_ms=200)]))
    mix /= np.max(np.abs(mix)) / 0.89
    return mix


def duck(music, vo_path, depth_db=-7.0):
    vo, sr = sf.read(vo_path, always_2d=True)
    assert sr == SR, sr
    v = np.abs(vo).mean(axis=1)
    v = np.pad(v, (0, max(0, N - len(v))))[:N]
    win = int(0.05 * SR)
    rms = np.sqrt(np.convolve(v**2, np.ones(win) / win, mode="same"))
    active = (rms > 0.01).astype(np.float64)
    # hold over short gaps between words, then smooth the edges
    hold = int(0.35 * SR)
    active = np.convolve(active, np.ones(hold), mode="same") > 0
    sm = int(0.25 * SR)
    g = np.convolve(active.astype(np.float64), np.ones(sm) / sm, mode="same")
    gain = 10 ** (depth_db * g / 20)
    return music * gain[:, None]


if __name__ == "__main__":
    out = sys.argv[1]
    m = build()
    sf.write(out, m.astype(np.float32), SR, subtype="PCM_16")
    for vo in sys.argv[2:]:
        tag = vo.rsplit("_", 1)[-1].split(".")[0]
        sf.write(out.replace(".wav", f"-{tag}.wav"), duck(m, vo).astype(np.float32), SR, subtype="PCM_16")
    print("ok", out)
