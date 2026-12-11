"""Synthesizes Starlight Studio's music loops and sound effects (no samples, no downloads).

python3 tools/make_audio.py game/audio
Writes short WAV effects and two seamless OGG music loops (needs ffmpeg with libvorbis).
"""
import os
import subprocess
import sys
import wave

import numpy as np
from scipy.signal import butter, lfilter, sosfilt

SR = 44100
RNG = np.random.default_rng(7)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12.0)


def t_axis(dur, sr=SR):
    return np.arange(int(dur * sr)) / sr


def env_exp(n, sr, attack, tau):
    t = np.arange(n) / sr
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return a * np.exp(-t / tau)


def lowpass(x, fc, sr=SR, order=2):
    sos = butter(order, min(fc, sr * 0.45), 'low', fs=sr, output='sos')
    return sosfilt(sos, x)


def highpass(x, fc, sr=SR, order=2):
    sos = butter(order, fc, 'high', fs=sr, output='sos')
    return sosfilt(sos, x)


def bandpass(x, lo, hi, sr=SR, order=2):
    sos = butter(order, [lo, min(hi, sr * 0.45)], 'band', fs=sr, output='sos')
    return sosfilt(sos, x)


# ------------------------------------------------------------------ instruments
def epiano(f, dur, vel=1.0, sr=SR):
    """Electric piano: two FM pairs (body and a short tine), soft release."""
    tau = 1.5 * (220.0 / max(f, 110.0)) ** 0.35
    n = int((dur + 0.25 + 3.0 * tau * 0.25) * sr)
    t = np.arange(n) / sr
    idx = 1.6 * vel * np.exp(-t / 0.55) + 0.25
    body = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    tine = np.sin(2 * np.pi * f * t + 2.2 * np.exp(-t / 0.05) * np.sin(2 * np.pi * f * 14.0 * t)) * np.exp(-t / 0.08)
    amp = env_exp(n, sr, 0.003, tau)
    rel = np.clip((dur + 0.25 - t) / 0.25, 0, 1)       # damper after the note
    after = np.exp(-np.maximum(0, t - dur - 0.25) / 0.18)  # a soft ring-out
    y = (body * 0.85 + tine * 0.25 * vel) * amp * (0.2 * after + 0.8 * rel)
    return y * vel


def bell(f, dur, vel=1.0, sr=SR, ratio=3.5, index=2.0, tau=0.9):
    n = int((dur + 4.0 * tau) * sr)
    t = np.arange(n) / sr
    idx = index * np.exp(-t / 0.35)
    y = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * ratio * t))
    y += 0.25 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t / (tau * 0.5))
    return y * env_exp(n, sr, 0.002, tau) * vel


def pluck(f, dur, vel=1.0, sr=SR, bright=0.5):
    """Karplus-Strong string: a harp-like pluck."""
    n = int((dur + 1.0) * sr)
    period = max(2, int(round(sr / f)))
    buf = RNG.uniform(-1, 1, period)
    buf = lfilter([1 - bright, bright], [1], buf)
    out = np.zeros(n)
    decay = 0.996
    for i in range(n):
        v = buf[i % period]
        out[i] = v
        buf[i % period] = decay * 0.5 * (v + buf[(i + 1) % period])
    return lowpass(out, 6000, sr) * vel


def saw_voice(f, dur, sr=SR, harm=24):
    n = int(dur * sr)
    t = np.arange(n) / sr
    y = np.zeros(n)
    for k in range(1, harm + 1):
        if f * k > sr * 0.42:
            break
        y += np.sin(2 * np.pi * f * k * t) / k
    return y * 0.6


def pad(freqs, dur, sr=SR, fc=1400):
    n = int(dur * sr)
    y = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.11):
            y += saw_voice(f * 2 ** (det / 12), dur, sr, harm=14)
    y = lowpass(y, fc, sr)
    t = np.arange(n) / sr
    env = np.clip(t / 0.9, 0, 1) * np.clip((dur - t) / 0.9, 0, 1)
    return y * env / max(1, len(freqs) * 3)


def bass_note(f, dur, sr=SR, tone=0.25):
    n = int((dur + 0.15) * sr)
    t = np.arange(n) / sr
    y = np.sin(2 * np.pi * f * t) + tone * np.sin(4 * np.pi * f * t) + 0.08 * np.sin(6 * np.pi * f * t)
    env = np.clip(t / 0.006, 0, 1) * np.exp(-t / 0.9) * np.clip((dur + 0.08 - t) / 0.08, 0, 1)
    return y * env


def kick(sr=SR, punch=1.0):
    t = t_axis(0.42, sr)
    f = 46 + 95 * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / sr
    y = np.sin(ph) * np.exp(-t / 0.2) * punch
    y += 0.25 * RNG.standard_normal(len(t)) * np.exp(-t / 0.004)
    return lowpass(y, 5000, sr)


def snare_hit(sr=SR, dur=0.22, tone=180.0, bright=4500):
    t = t_axis(dur, sr)
    noise = bandpass(RNG.standard_normal(len(t)), 900, bright, sr)
    y = noise * np.exp(-t / 0.06) + 0.4 * np.sin(2 * np.pi * tone * t) * np.exp(-t / 0.04)
    return y


def clap(sr=SR):
    t = t_axis(0.3, sr)
    noise = bandpass(RNG.standard_normal(len(t)), 900, 3800, sr)
    env = np.zeros(len(t))
    for k, off in enumerate((0.0, 0.011, 0.022)):
        env += np.where(t >= off, np.exp(-(t - off) / 0.008), 0) * (0.8 if k < 2 else 1.0)
    env += np.exp(-t / 0.09) * 0.5
    return noise * env


def hat(sr=SR, open_=False):
    dur = 0.3 if open_ else 0.06
    t = t_axis(dur, sr)
    y = highpass(RNG.standard_normal(len(t)), 7000, sr)
    return y * np.exp(-t / (0.09 if open_ else 0.014))


def shaker(sr=SR):
    t = t_axis(0.09, sr)
    y = bandpass(RNG.standard_normal(len(t)), 4500, 12000, sr)
    env = np.clip(t / 0.012, 0, 1) * np.exp(-t / 0.03)
    return y * env


# ------------------------------------------------------------------ mixing helpers
def fade_end(x, sr=SR, sec=0.05):
    m = min(len(x), int(sec * sr))
    if m > 1:
        x = x.copy()
        x[-m:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, m))
    return x


def put(buf, x, start, gain=1.0, pan=0.0):
    """Adds mono x into the stereo buffer at sample start (equal-power pan)."""
    if start >= buf.shape[0]:
        return
    x = fade_end(x)
    x = x[:buf.shape[0] - start]
    l = np.cos((pan + 1) * np.pi / 4)
    r = np.sin((pan + 1) * np.pi / 4)
    buf[start:start + len(x), 0] += x * gain * l
    buf[start:start + len(x), 1] += x * gain * r


def comb(x, d, g):
    a = np.zeros(d + 1)
    a[0] = 1.0
    a[d] = -g
    return lfilter([1.0], a, x)


def allpass(x, d, g):
    b = np.zeros(d + 1)
    a = np.zeros(d + 1)
    b[0] = -g
    b[d] = 1.0
    a[0] = 1.0
    a[d] = -g
    return lfilter(b, a, x)


def reverb(stereo, mix=0.22, room=0.82, damp=5500, sr=SR):
    out = np.zeros_like(stereo)
    for ch, spread in ((0, 0), (1, 23)):
        x = lowpass(stereo[:, ch], damp, sr, 1)
        acc = np.zeros(len(x))
        for d in (1116, 1188, 1277, 1356):
            acc += comb(x, int((d + spread) * sr / 44100), room)
        acc /= 4.0
        for d in (556, 441):
            acc = allpass(acc, int((d + spread) * sr / 44100), 0.5)
        out[:, ch] = acc
    return stereo * (1 - mix * 0.4) + out * mix


def delay(stereo, seconds, feedback=0.35, mix=0.25, sr=SR):
    d = int(seconds * sr)
    out = stereo.copy()
    echo = np.zeros_like(stereo)
    echo[d:] = stereo[:-d]
    acc = np.zeros_like(stereo)
    g = 1.0
    shift = 0
    for k in range(4):
        shift += d
        if shift >= len(stereo):
            break
        tmp = np.zeros_like(stereo)
        tmp[shift:] = stereo[:-shift]
        # ping-pong
        if k % 2 == 1:
            tmp = tmp[:, ::-1]
        acc += tmp * g
        g *= feedback
    return out + acc * mix


def add(*arrs):
    """Sums mono signals of different lengths (zero-padded)."""
    n = max(len(a) for a in arrs)
    out = np.zeros(n)
    for a in arrs:
        out[:len(a)] += a
    return out


def finish(stereo, peak=0.89):
    y = np.tanh(stereo * 1.1) / np.tanh(1.1)
    m = np.max(np.abs(y)) + 1e-9
    return y * (peak / m)


def loop_wrap(buf, loop_len):
    """Folds the tail after the loop point back onto the start: seamless loop."""
    body = buf[:loop_len].copy()
    tail = buf[loop_len:]
    body[:len(tail)] += tail[:loop_len]
    return body


def write_wav(path, mono, sr=SR):
    y = np.clip(mono, -1, 1)
    data = (y * 32767).astype('<i2').tobytes()
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data)


def write_ogg(path, stereo, sr=SR):
    tmp = path + '.tmp.wav'
    y = np.clip(stereo, -1, 1)
    data = (y * 32767).astype('<i2').tobytes()
    with wave.open(tmp, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-c:a', 'libvorbis', '-q:a', '4', path], check=True)
    os.remove(tmp)


# ------------------------------------------------------------------ music
def chord_notes(root, kind):
    shapes = {'maj9': [0, 4, 7, 11, 14], 'm7': [0, 3, 7, 10], 'm9': [0, 3, 7, 10, 14], 'maj7': [0, 4, 7, 11],
              '9sus': [0, 5, 7, 10, 14], '7': [0, 4, 7, 10], '6': [0, 4, 7, 9], '6/9': [0, 4, 7, 9, 14]}
    return [root + i for i in shapes[kind]]


def voice(notes, lo=53, hi=72):
    """Keeps a chord in a compact middle register."""
    out = []
    for n in notes:
        while n < lo:
            n += 12
        while n > hi:
            n -= 12
        out.append(n)
    return sorted(set(out))


def atelier_music():
    bpm = 88.0
    beat = 60.0 / bpm
    bars = 16
    loop = int(bars * 4 * beat * SR)
    buf = np.zeros((loop + 4 * SR, 2))
    prog = [(53, 'maj9'), (57, 'm7'), (58, 'maj7'), (48, '9sus'), (50, 'm9'), (55, 'm7'), (58, 'maj7'), (48, '7')]
    prog = prog + prog
    for b in range(bars):
        root, kind = prog[b]
        t0 = b * 4 * beat
        notes = voice(chord_notes(root, kind))
        # Rhodes comping: a long chord on 1, a short push on the "and" of 2, a light touch on 4.
        for (pos, length, vel) in ((0.0, 1.6, 0.9), (1.5, 0.4, 0.55), (3.0, 0.8, 0.45)):
            for k, n in enumerate(notes):
                s = int((t0 + pos * beat + 0.008 * k) * SR)
                put(buf, epiano(midi(n), length * beat, vel), s, 0.085, pan=-0.25 + 0.5 * k / max(1, len(notes) - 1))
        # Pad under everything, very soft.
        put(buf, pad([midi(n) for n in notes], 4 * beat + 0.3, fc=1100), int(t0 * SR), 0.10, 0.0)
        # Bass: root, fifth, approach.
        bass_root = root - 12 if root >= 48 else root
        for (pos, off, ln) in ((0.0, 0, 1.4), (1.5, 7, 0.45), (2.5, 0, 0.9), (3.5, 12 if b % 2 else 10, 0.4)):
            put(buf, bass_note(midi(bass_root + off - 12), ln * beat), int((t0 + pos * beat) * SR), 0.20, 0.0)
        # Brushed groove: soft kick, rimshot on 2 and 4, swung shaker.
        for pos in (0.0, 2.0, 2.75 if b % 4 == 3 else None):
            if pos is not None:
                put(buf, kick(punch=0.7), int((t0 + pos * beat) * SR), 0.33, 0.0)
        for pos in (1.0, 3.0):
            put(buf, snare_hit(dur=0.12, tone=330, bright=7000), int((t0 + pos * beat) * SR), 0.07, 0.15)
        for k in range(8):
            swing = 0.08 if k % 2 else 0.0
            put(buf, shaker(), int((t0 + (k * 0.5 + swing) * beat) * SR), 0.05 if k % 2 else 0.032, 0.35)
    # Vibraphone melody over the second half of each 8 bars (F major pentatonic).
    motif = [(0.0, 77, 1.0), (1.0, 76, 0.5), (1.5, 72, 1.5), (4.0, 74, 1.0), (5.0, 72, 0.5), (5.5, 69, 2.0),
             (8.0, 77, 0.5), (8.5, 79, 0.5), (9.0, 81, 1.5), (11.0, 79, 1.0), (12.0, 77, 1.0), (13.0, 76, 0.5), (13.5, 72, 2.5)]
    for half in (4, 12):
        for (pos, n, ln) in motif:
            s = int((half * 4 * beat + pos * beat) * SR)
            put(buf, bell(midi(n), ln * beat, 0.9, ratio=4.0, index=1.2, tau=1.1), s, 0.075, 0.2)
    wet = delay(buf, beat * 0.75, 0.32, 0.18)
    wet = reverb(wet, 0.28, 0.84)
    return finish(loop_wrap(wet, loop), 0.85)


def runway_music():
    bpm = 120.0
    beat = 60.0 / bpm
    bars = 16
    loop = int(bars * 4 * beat * SR)
    buf = np.zeros((loop + 3 * SR, 2))
    prog = [(57, 'm9'), (53, 'maj7'), (48, 'maj7'), (55, '6')] * 4
    k_samp = kick(punch=1.0)
    c_samp = clap()
    for b in range(bars):
        root, kind = prog[b]
        t0 = b * 4 * beat
        notes = voice(chord_notes(root, kind), 57, 76)
        intro = b < 2
        for q in range(4):
            put(buf, k_samp, int((t0 + q * beat) * SR), 0.0 if intro and q % 2 else 0.5, 0.0)
            put(buf, hat(open_=True), int((t0 + (q + 0.5) * beat) * SR), 0.07, 0.25)
            for sx in range(4):
                put(buf, hat(), int((t0 + (q + sx * 0.25) * beat) * SR), 0.025 if sx % 2 else 0.04, -0.3)
        for q in (1, 3):
            put(buf, c_samp, int((t0 + q * beat) * SR), 0.0 if intro else 0.28, 0.0)
        # Off-beat chord stabs, pumping against the kick.
        for q in range(4):
            s = int((t0 + (q + 0.5) * beat) * SR)
            stab = np.zeros(int(0.32 * SR))
            for n in notes:
                v = saw_voice(midi(n), 0.32, harm=18)
                stab[:len(v)] += v
            tt = np.arange(len(stab)) / SR
            stab = lowpass(stab * np.exp(-tt / 0.09), 2600) / len(notes)
            put(buf, stab, s, 0.33, 0.2 if q % 2 else -0.2)
        # Driving octave bass in eighths.
        broot = root - 24 if root >= 52 else root - 12
        for e in range(8):
            f = midi(broot + (12 if e % 2 else 0))
            n = int(0.24 * SR)
            tt = np.arange(n) / SR
            v = saw_voice(f, 0.24, harm=20) * np.exp(-tt / 0.16)
            v = lowpass(v, 900)
            put(buf, v, int((t0 + e * 0.5 * beat) * SR), 0.30, 0.0)
        # A soft pad, ducked by the kick.
        p = pad([midi(n) for n in notes], 4 * beat + 0.2, fc=1800)
        duck = np.ones(len(p))
        for q in range(4):
            s = int(q * beat * SR)
            m = min(len(p) - s, int(0.25 * SR))
            if m > 0:
                duck[s:s + m] *= 0.35 + 0.65 * np.linspace(0, 1, m) ** 0.7
        put(buf, p * duck, int(t0 * SR), 0.16, 0.0)
    # The hook (A minor pentatonic) in bars 9-16, a bright pluck with echoes.
    hook = [(0.0, 81, 0.5), (0.5, 84, 0.5), (1.0, 88, 1.0), (2.5, 86, 0.5), (3.0, 84, 1.0),
            (4.0, 81, 0.5), (4.5, 84, 0.5), (5.0, 86, 1.5), (7.0, 84, 1.0),
            (8.0, 81, 0.5), (8.5, 84, 0.5), (9.0, 88, 1.0), (10.5, 91, 0.5), (11.0, 88, 1.0),
            (12.0, 86, 0.5), (12.5, 84, 0.5), (13.0, 81, 2.5)]
    for rep in (8, 12):
        for (pos, n, ln) in hook:
            s = int((rep * 4 * beat + pos * beat) * SR)
            put(buf, bell(midi(n), ln * beat, 1.0, ratio=2.0, index=1.6, tau=0.5), s, 0.10, 0.15)
    wet = delay(buf, beat * 0.75, 0.3, 0.16)
    wet = reverb(wet, 0.16, 0.78)
    return finish(loop_wrap(wet, loop), 0.88)


# ------------------------------------------------------------------ effects
def sfx_tap():
    t = t_axis(0.07)
    f = 700 + 500 * np.exp(-t / 0.012)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.018)
    y += 0.3 * highpass(RNG.standard_normal(len(t)), 3000) * np.exp(-t / 0.002)
    return y * 0.55


def sfx_merge():
    out = np.zeros(int(0.9 * SR))
    for k, (n, at) in enumerate(((88, 0.0), (95, 0.07))):
        v = bell(midi(n), 0.25, 0.9, ratio=3.0, index=1.4, tau=0.35)
        out[int(at * SR):int(at * SR) + len(v)] += v[:len(out) - int(at * SR)]
    t = np.arange(len(out)) / SR
    sweep = bandpass(RNG.standard_normal(len(out)), 5000, 11000) * np.exp(-t / 0.12) * 0.25
    return (out * 0.5 + sweep) * 0.8


def sfx_reward():
    out = np.zeros(int(1.2 * SR))
    for k, n in enumerate((84, 88, 91, 96, 100)):
        v = bell(midi(n), 0.2, 0.8, ratio=3.5, index=1.8, tau=0.45)
        s = int(k * 0.05 * SR)
        out[s:s + len(v)] += v[:len(out) - s]
    t = np.arange(len(out)) / SR
    ching = np.zeros(len(out))
    for f in (3150, 4420, 5900, 7310):
        ching += np.sin(2 * np.pi * f * t + RNG.uniform(0, 6))
    s = int(0.22 * SR)
    ching = np.roll(ching * np.exp(-t / 0.25), s)
    ching[:s] = 0
    return (out * 0.45 + ching * 0.08) * 0.85


def brass(f, dur, sr=SR):
    n = int((dur + 0.4) * sr)
    t = np.arange(n) / sr
    y = saw_voice(f, dur + 0.4, sr, harm=20)
    cutoff_env = np.clip(t / 0.06, 0, 1)
    y = lowpass(y, 900 + 2600 * 0.7, sr) * 0.7 + lowpass(y, 600, sr) * 0.3
    env = np.clip(t / 0.03, 0, 1) * np.clip((dur + 0.3 - t) / 0.3, 0, 1) * (0.85 + 0.15 * cutoff_env)
    return y * env


def sfx_levelup():
    out = np.zeros(int(2.0 * SR))
    for k, n in enumerate((72, 76, 79, 84)):
        s = int(k * 0.11 * SR)
        v = add(brass(midi(n), 0.22 if k < 3 else 0.9) * 0.45, bell(midi(n + 12), 0.2, 0.6, ratio=3.0, tau=0.6) * 0.35)
        out[s:s + len(v)] += v[:len(out) - s]
    s = int(0.44 * SR)
    for n in (72, 76, 79):
        v = brass(midi(n), 0.9) * 0.22
        out[s:s + len(v)] += v[:len(out) - s]
    t = np.arange(len(out)) / SR
    out += bandpass(RNG.standard_normal(len(out)), 6000, 14000) * np.exp(-np.maximum(0, t - 0.44) / 0.5) * (t > 0.44) * 0.06
    st = np.stack([out, out], 1)
    return reverb(st, 0.25, 0.8)[:, 0] * 0.9


def sfx_fanfare():
    out = np.zeros(int(3.0 * SR))
    phrase = [(0.0, 67, 0.14), (0.15, 67, 0.14), (0.3, 67, 0.14), (0.45, 72, 0.5), (1.0, 76, 0.18), (1.2, 79, 1.2)]
    for (at, n, ln) in phrase:
        s = int(at * SR)
        v = add(brass(midi(n), ln) * 0.4, brass(midi(n - 12), ln) * 0.18)
        out[s:s + len(v)] += v[:len(out) - s]
    s = int(1.2 * SR)
    for n in (64, 67, 72):
        v = brass(midi(n), 1.2) * 0.16
        out[s:s + len(v)] += v[:len(out) - s]
    t = np.arange(len(out)) / SR
    crash = highpass(RNG.standard_normal(len(out)), 4000) * np.exp(-np.maximum(0, t - 1.2) / 0.9) * (t > 1.2) * 0.12
    st = np.stack([out + crash, out + crash], 1)
    return reverb(st, 0.3, 0.82)[:, 0] * 0.9


def sfx_flash():
    out = np.zeros(int(0.3 * SR))
    t = np.arange(len(out)) / SR
    for at, g in ((0.0, 0.9), (0.045, 0.55)):
        s = int(at * SR)
        n = int(0.012 * SR)
        click = highpass(RNG.standard_normal(n), 1500) * np.exp(-np.arange(n) / SR / 0.003)
        out[s:s + n] += click * g
    whine = np.sin(2 * np.pi * np.cumsum(2500 + 5000 * t / 0.3) / SR) * np.exp(-t / 0.06) * 0.08
    return (out + whine) * 0.7


def sfx_applause(dur=3.2):
    n = int(dur * SR)
    out = np.zeros(n)
    t = np.arange(n) / SR
    burst_len = int(0.03 * SR)
    for c in range(34):
        rate = RNG.uniform(3.6, 6.0)
        center = RNG.uniform(900, 2600)
        noise = bandpass(RNG.standard_normal(burst_len * 4), center * 0.6, center * 1.8)
        tt = RNG.uniform(0, 1.0 / rate)
        g = RNG.uniform(0.4, 1.0)
        while tt < dur:
            s = int(tt * SR)
            m = min(burst_len, n - s)
            off = RNG.integers(0, burst_len * 3)
            out[s:s + m] += noise[off:off + m] * np.exp(-np.arange(m) / SR / 0.007) * g
            tt += 1.0 / rate * RNG.uniform(0.85, 1.15)
    env = np.clip(t / 0.35, 0, 1) * np.clip((dur - t) / 1.2, 0, 1)
    st = np.stack([out * env, np.roll(out, 331) * env], 1)
    return reverb(st, 0.3, 0.75)[:, 0] * 0.12


def sfx_ding():
    return bell(midi(93), 0.3, 1.0, ratio=3.0, index=1.5, tau=0.55) * 0.5


def sfx_whoosh():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    noise = RNG.standard_normal(n)
    out = np.zeros(n)
    hop = 512
    for s in range(0, n, hop):
        k = s / n
        fc = 400 + 3600 * k ** 1.5
        seg = bandpass(noise[s:s + hop * 2], fc * 0.7, fc * 1.4)
        out[s:s + len(seg)] += seg[:n - s] * 0.5
    env = np.sin(np.pi * np.clip(t / 0.5, 0, 1)) ** 2
    return out * env * 0.5


def sfx_gift():
    out = np.zeros(int(1.8 * SR))
    for k, n in enumerate((77, 81, 84, 89, 93, 96)):
        v = pluck(midi(n), 0.6, 0.9, bright=0.5)
        s = int(k * 0.07 * SR)
        out[s:s + len(v)] += v[:len(out) - s]
    t = np.arange(len(out)) / SR
    sparkle = np.zeros(len(out))
    for k in range(18):
        at = RNG.uniform(0.1, 1.0)
        v = bell(RNG.uniform(3000, 6000), 0.05, 0.4, ratio=2.1, index=1.0, tau=0.12)
        s = int(at * SR)
        sparkle[s:s + len(v)] += v[:len(out) - s]
    st = np.stack([out * 0.4 + sparkle * 0.06] * 2, 1)
    return reverb(st, 0.25, 0.8)[:, 0] * 0.9


def sfx_drumroll():
    dur = 1.15
    n = int(dur * SR)
    out = np.zeros(n)
    tt = 0.0
    while tt < 0.95:
        rate = 14 + 12 * tt / 0.95
        g = 0.3 + 0.7 * tt / 0.95
        v = snare_hit(dur=0.08, tone=200, bright=6000) * g
        s = int(tt * SR)
        out[s:s + len(v)] += v[:n - s]
        tt += 1.0 / rate
    return out * 0.35


EFFECTS = {
    'tap': sfx_tap, 'merge': sfx_merge, 'reward': sfx_reward, 'levelup': sfx_levelup, 'fanfare': sfx_fanfare,
    'flash': sfx_flash, 'applause': sfx_applause, 'ding': sfx_ding, 'whoosh': sfx_whoosh, 'gift': sfx_gift,
    'drumroll': sfx_drumroll,
}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'game/audio'
    os.makedirs(out, exist_ok=True)
    only = set(sys.argv[2:])
    for name, fn in EFFECTS.items():
        if only and name not in only:
            continue
        y = fade_end(highpass(fn(), 30), SR, 0.03)
        y = y / max(1e-6, np.max(np.abs(y))) * 0.92
        write_wav(os.path.join(out, name + '.wav'), y)
        print('effect', name, round(len(y) / SR, 2), 's')
    if not only or 'music' in only:
        for name, fn in (('atelier', atelier_music), ('runway', runway_music)):
            y = fn()
            write_ogg(os.path.join(out, 'music_' + name + '.ogg'), y)
            print('music', name, round(len(y) / SR, 1), 's')


if __name__ == '__main__':
    main()
