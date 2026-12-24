# music.py: procedural music box & fireside synthesizer for "Christmas Eve".
# Synthesizes "We Wish You a Merry Christmas" (traditional, public domain) with
# pure NumPy + wave (44.1 kHz, 16-bit stereo, seamless 30-second loop -> audio.wav).
# Exposes MELODY, timing cues (T_STAR, T_CODA, T_LAST, T_POP), and fire_level(t)
# so scene.py and film.py can synchronize the fairy lights, fire, and cat.
import math
import os
import wave
import numpy as np

SR = 44100
LOOP = 30.0
TAIL = 6.0                                  # extra render seconds folded back to start for seamless loop
BEAT = 0.44                                 # seconds per beat (3/4 waltz time)
T0 = 0.90                                   # onset of first melody note (after initial dark spark)
SLOW_FROM = 49.0                            # beat where the music box spring begins winding down
SLOW = 0.035                                # quadratic ritardando factor

# Traditional melody in G major: "Note:Beats" (bar lines are visual guides only)
VERSE = (
    "D5:1 | G5:1 G5:.5 A5:.5 G5:.5 F#5:.5 | E5:1 C5:1 E5:1 | "
    "A5:1 A5:.5 B5:.5 A5:.5 G5:.5 | F#5:1 D5:1 F#5:1 | "
    "B5:1 B5:.5 C6:.5 B5:.5 A5:.5 | G5:1 E5:1 D5:.5 D5:.5 | "
    "E5:1 A5:1 F#5:1 | G5:2"
)
CHORUS = (
    "D5:1 | G5:1 G5:1 G5:1 | F#5:2 F#5:1 | G5:1 F#5:1 E5:1 | D5:2 A5:1 | "
    "B5:1 A5:1 G5:1 | D6:1 D5:1 D5:.5 D5:.5 | E5:1 A5:1 F#5:1 | G5:2"
)
CODA = (
    "F#5:1 | B5:1 B5:.5 C6:.5 B5:.5 A5:.5 | G5:1 E5:1 D5:.5 D5:.5 | "
    "E5:1 A5:1 F#5:1 | G5:3"
)

# Left-hand accompaniment per bar: warm bass tine on downbeat + two soft inner tines
CHORDS = (
    # verse (bars 0..7)
    "G3 D4 B4", "C4 E4 G4", "A3 C#4 G4", "D4 F#4 A4",
    "B3 D#4 A4", "E4 G4 B4", "C4 D4 A4", "G3 D4 B4",
    # chorus (bars 8..15)
    "G3 D4 B4", "D4 F#4 A4", "E4 G4 B4", "D4 F#4 C5",
    "G3 D4 B4", "D4 F#4 A4", "C4 D4 A4", "G3 D4 B4",
    # coda (bars 16..19)
    "B3 D#4 A4", "E4 G4 B4", "C4 D4 A4", "G3 D4 B4",
)
STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name):
    """Convert scientific pitch notation (e.g. 'F#5', 'Bb4') to frequency in Hz."""
    semis = STEPS[name[0]] + name.count("#") - name.count("b") + 12 * (int(name[-1]) - 4) - 9
    return 440.0 * (2.0 ** (semis / 12.0))


def when(beat):
    """Map beat index from melody start to seconds, with wind-down ritardando near the end."""
    over = max(beat - SLOW_FROM, 0.0)
    return T0 + BEAT * (beat + SLOW * over * over)


def melody():
    """Parse score into list of (time_sec, duration_beats, note_name, section) and total beats."""
    out, beat = [], 0.0
    for part, tune in (("verse", VERSE), ("chorus", CHORUS), ("coda", CODA)):
        for tok in tune.replace("|", " ").split():
            name, length = tok.split(":")
            dur = float(length)
            out.append((when(beat), dur, name, part))
            beat += dur
    return out, beat


MELODY, BEATS = melody()
T_STAR = [n[0] for n in MELODY if n[3] == "verse"][-1]      # star ignites on last note of verse
T_CODA = [n[0] for n in MELODY if n[3] == "coda"][0]        # lights begin dimming on coda
T_LAST = MELODY[-1][0]                                      # final note before fade to dark
T_POP = 18.28                                               # hero log pop cue for cat ear twitch


def fire_level(t):
    """Fireplace loudness envelope: silent in darkness, roars up after star lights, dies with coda."""
    t_arr = np.asarray(t, dtype=np.float64)
    up = np.clip((t_arr - T_STAR - 0.25) / 0.90, 0.0, 1.0)
    rise = up * up * (3.0 - 2.0 * up)
    roar = 1.0 + 0.90 * np.exp(-np.maximum(t_arr - T_STAR - 1.10, 0.0) / 0.90)
    fade = np.clip((T_LAST + 0.60 - t_arr) / (T_LAST + 0.60 - T_CODA), 0.0, 1.0) ** 1.5
    return rise * roar * fade


# ----------------------------------------------------------------- instrument & DSP
def tine(f, rng):
    """Synthesize one plucked steel music-box tine: warm fundamental, detuned shimmer,
    bright decaying partials, metallic inharmonic overtones, and pin-pluck transient."""
    ring = 1.25 * (523.0 / f) ** 0.45                        # lower tines sustain longer
    t = np.arange(int(SR * min(ring * 5.0, 5.0))) / SR
    w = 2.0 * math.pi * f * t

    y = np.sin(w) * np.exp(-t / ring)
    y += 0.22 * np.sin(w * 1.0022 + 1.0) * np.exp(-t / ring)                 # gentle unison shimmer
    y += 0.38 * np.sin(2.0 * w + 0.4) * np.exp(-t / (ring * 0.40))           # 2nd harmonic
    y += 0.16 * np.sin(3.01 * w) * np.exp(-t / (ring * 0.22))                # bright 3rd partial
    if 5.4 * f < 0.45 * SR:
        y += 0.20 * np.sin(5.4 * w) * np.exp(-t / 0.045)                     # metallic bar overtone
    if 8.9 * f < 0.45 * SR:
        y += 0.07 * np.sin(8.9 * w) * np.exp(-t / 0.018)                     # crisp attack ping

    y *= 1.0 - np.exp(-t / 0.0012)                                           # smooth pluck onset
    n_tick = int(0.004 * SR)
    y[:n_tick] += 0.05 * rng.normal(size=n_tick) * np.exp(-np.arange(n_tick) / (0.001 * SR))
    return y


def shape(x, lo, hi):
    """Soft-slope FFT bandpass filter keeping frequencies roughly between lo and hi Hz."""
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    hp = 1.0 / (1.0 + (lo / np.maximum(freqs, 1e-3)) ** 4)
    lp = 1.0 / (1.0 + (freqs / hi) ** 4)
    return np.fft.irfft(spec * hp * lp, len(x))


def score():
    """Build complete note event list: (time_sec, note_name, velocity)."""
    notes = [(t, name, 1.0 if part != "coda" else 0.90) for t, _, name, part in MELODY]

    for bar, chord in enumerate(CHORDS):
        b0 = 1 + 3 * bar + (bar >= 8) + (bar >= 16)          # account for 1-beat pickup per section
        low, mid, top = chord.split()
        is_last = bar == len(CHORDS) - 1
        notes.append((when(b0), low, 0.56))                  # warm bass tine on downbeat
        if bar in (7, 15) or is_last:                        # rolled chord under sustained notes
            arp = (mid, "G4", top, "D5", "G5", "B5") if is_last else (mid, "G4", top, "D5")
            for k, name in enumerate(arp):
                t_arp = when(b0) + 0.16 * (k + 1) if is_last else when(b0 + 0.5 + 0.5 * k)
                notes.append((t_arp, name, 0.30))
        elif bar in (6, 14, 18):
            notes += [(when(b0 + 1), mid, 0.42), (when(b0 + 2), top, 0.26)]
        else:
            notes += [(when(b0 + 1), mid, 0.26), (when(b0 + 2), top, 0.26)]

    # Shimmering comb run as the tree star lights up
    for k, name in enumerate(("B5", "D6", "G6", "B6", "D7", "G7")):
        notes.append((T_STAR + 0.05 + 0.055 * k, name, 0.20 - 0.015 * k))

    return sorted(notes)


def music_box(rng, n):
    """Render stereo music-box track with pitch-based comb panning and subtle pin jitter."""
    out = np.zeros((2, n), dtype=np.float64)
    cache = {}
    for t, name, vel in score():
        f = hz(name)
        if name not in cache:
            cache[name] = tine(f, rng)
        tame_high = min(1.0, (700.0 / f) ** 0.5)
        y = cache[name] * vel * (0.92 + 0.16 * rng.random()) * tame_high
        i = max(0, int((t + rng.normal(0.0, 0.004)) * SR))
        pan = float(np.clip(0.5 + 0.22 * math.log2(f / 700.0) / 1.5, 0.1, 0.9))
        end = min(i + len(y), n)
        if end > i:
            seg = y[:end - i]
            out[0, i:end] += seg * math.cos(pan * math.pi / 2.0)
            out[1, i:end] += seg * math.sin(pan * math.pi / 2.0)
    return out


def room_tone(x, rng):
    """Convolve stereo signal with a warm wooden-box & living-room stereo impulse response."""
    n_ir = int(1.6 * SR)
    t = np.arange(n_ir) / SR
    out = np.zeros_like(x)
    m = x.shape[1] + n_ir
    for ch in range(2):
        ir = shape(rng.normal(size=n_ir), 250.0, 5200.0) * np.exp(-t / 0.33) * (t > 0.012)
        ir /= np.sqrt(np.sum(ir * ir))
        out[ch] = np.fft.irfft(np.fft.rfft(x[ch], m) * np.fft.rfft(ir, m), m)[:x.shape[1]]
    return out


def _add_pop(pops, p_time, loud, rng, n):
    """Synthesize and mix a single resonant dry wood crackle pop into stereo buffer."""
    m = int(SR * 0.03)
    k = np.arange(m) / SR
    tick = rng.normal(size=m) * np.exp(-k / rng.uniform(0.0006, 0.004))
    res = np.sin(2.0 * math.pi * rng.uniform(900.0, 4200.0) * k[:60]) * np.exp(-k[:60] * 2500.0)
    tick = np.convolve(tick, res, "same")
    peak = np.abs(tick).max()
    if peak < 1e-12:
        return
    tick = tick / peak * loud
    i = int(p_time * SR)
    pan = rng.uniform(0.2, 0.8)
    end = min(i + m, n)
    if 0 <= i < end:
        pops[0, i:end] += tick[:end - i] * (1.0 - pan)
        pops[1, i:end] += tick[:end - i] * pan


def fireside(rng, n):
    """Procedural fireplace ambience: low warm breath, ignition whoosh, soft hiss, and dry pops."""
    t = np.arange(n) / SR
    lvl = fire_level(t)
    out = np.zeros((2, n), dtype=np.float64)

    breath = shape(np.cumsum(rng.normal(size=n)) * 0.01, 70.0, 420.0)
    n_knots = int(math.ceil(n / SR / 0.25)) + 2
    breath *= 0.55 + 0.45 * np.interp(t, np.arange(n_knots) * 0.25, rng.random(n_knots))
    whoosh = shape(rng.normal(size=n), 300.0, 1500.0) * np.exp(-((t - T_STAR - 0.75) / 0.45) ** 2)
    hiss = shape(rng.normal(size=n), 2500.0, 9000.0)

    b_norm = breath / max(np.abs(breath).max(), 1e-9) * 0.050
    h_norm = hiss / max(np.abs(hiss).max(), 1e-9) * 0.006
    w_norm = whoosh / max(np.abs(whoosh).max(), 1e-9) * 0.045
    for ch in range(2):
        out[ch] = (b_norm + h_norm) * lvl + w_norm

    pops = np.zeros((2, n), dtype=np.float64)
    at = np.cumsum(rng.exponential(1.0 / 11.0, int(LOOP * 14)))
    for p in at[at < LOOP]:
        loud = float(fire_level(p)) * min(0.012 / (rng.random() ** 1.4 + 0.02), 0.16)
        if loud >= 1e-4:
            _add_pop(pops, p, loud, rng, n)

    # Distinct hero log pop at T_POP so the cat's ear-twitch animation syncs to a real crackle
    _add_pop(pops, T_POP, 0.11 * float(fire_level(T_POP)), rng, n)
    return out + pops


def render():
    """Render full 30-second stereo master with tail-folding for seamless looping."""
    rng = np.random.default_rng(1224)
    n = int(SR * LOOP)
    m = int(SR * (LOOP + TAIL))

    box = music_box(rng, m)
    box = np.stack([shape(ch, 150.0, 9000.0) for ch in box])
    mix = box * 0.80 + room_tone(box, rng) * 0.34
    mix = mix / np.abs(mix).max() * 0.70                     # music box sets -3 dB reference level
    mix += fireside(rng, m)

    # Tail-folding: carry reverberation and ringing tines past 30 s smoothly into 0..TAIL s
    mix[:, :m - n] += mix[:, n:]
    mix = mix[:, :n]

    # Gentle safety limiter only if peaks approach 0 dBFS (prevents any digital clipping)
    if np.abs(mix).max() > 0.95:
        mix = np.tanh(mix * 1.05) / 1.05
    return mix


def save_wav(audio, path):
    """Write stereo float64 array in [-1, 1] to 16-bit PCM WAV."""
    pcm = np.clip(np.round(audio.T * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


if __name__ == "__main__":
    x = render()
    peak = float(np.abs(x).max())
    rms = float(math.sqrt(np.mean(x * x)))
    seam_jump = float(np.abs(x[:, 0] - x[:, -1]).max())
    clipped = int((np.abs(x) >= 1.0).sum())

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio.wav")
    save_wav(x, out_path)

    print(
        f"audio.wav {x.shape[1] / SR:.2f} s · {SR} Hz 16-bit stereo · "
        f"peak {20 * math.log10(peak):.1f} dB · rms {20 * math.log10(rms):.1f} dB · "
        f"clipped {clipped} · seam {seam_jump:.6f} · "
        f"star {T_STAR:.2f} s · pop {T_POP:.2f} s · coda {T_CODA:.2f} s · last {T_LAST:.2f} s"
    )
