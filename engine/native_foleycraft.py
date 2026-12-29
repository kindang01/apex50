"""FoleyCraft Studio SFX v2.0 — 256 Broadcast-Grade 24-bit 48kHz Stereo WAV Library (8 Clean Folders).

Market-Researched Value Bar:
  - 256 distinct, deeply layered, zero-bloat broadcast WAVs (24-bit PCM Stereo 48kHz, -1.0 dBFS)
  - Organized into 8 intuitive editor folders (Whooshes, Impacts, Risers, UI/Captions, Camera/Film/Foley,
    Analog Ambience, Glitch/Data/Tech FX, Braams/SubDrops/Reverse Swells)
  - 100% original SciPy/NumPy DSP — ZERO copyrighted samples, ZERO Content ID claims!
"""

from __future__ import annotations

import math
import shutil
import wave
from pathlib import Path
from typing import Any

import numpy as np
from scipy import signal

from .config import WORKSPACE_DIR

SR = 48000
PACK_DIR = WORKSPACE_DIR / "GUMROAD_READY_PACK" / "02_FoleyCraft_Studio_SFX_24bit_WAV"


def _write_wav_24bit_stereo(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    arr = np.asarray(stereo, dtype=np.float64)
    if arr.ndim == 1:
        arr = np.stack([arr, arr], axis=-1)
    arr = arr - np.mean(arr, axis=0, keepdims=True)
    arr = np.tanh(arr * 1.15) / math.tanh(1.15)
    peak = float(np.max(np.abs(arr)))
    target_peak = 10.0 ** (-1.0 / 20.0)
    if peak > 1e-7:
        arr = arr * (target_peak / peak)
    fade_n = min(int(0.004 * sr), len(arr) // 4)
    if fade_n > 1:
        ramp = np.linspace(0.0, 1.0, fade_n)
        arr[:fade_n] *= ramp[:, None]
        arr[-fade_n:] *= ramp[::-1, None]

    max_int24 = (1 << 23) - 1
    ints = np.clip(np.round(arr * max_int24), -max_int24 - 1, max_int24).astype(np.int32).reshape(-1)
    raw4 = ints.astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(3)
        wf.setframerate(sr)
        wf.writeframes(raw4)


def _pink_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec = np.fft.rfft(rng.standard_normal(n))
    scale = 1.0 / np.maximum(freqs, 25.0) ** 0.55
    scale[0] = 0.0
    out = np.fft.irfft(spec * scale, n=n)
    return out / (np.std(out) + 1e-9)


def _stereo_reverb(mono: np.ndarray, decay_sec: float, wet: float, rng: np.random.Generator) -> np.ndarray:
    ir_len = max(1024, int(decay_sec * SR))
    t = np.linspace(0.0, decay_sec, ir_len)
    env = np.exp(-5.5 * t / max(0.08, decay_sec))
    sos = signal.butter(2, [180, 7500], btype="bandpass", fs=SR, output="sos")
    ir_l = signal.sosfilt(sos, rng.standard_normal(ir_len)) * env
    ir_r = signal.sosfilt(sos, rng.standard_normal(ir_len)) * env
    ir_l[0] += 1.0; ir_r[0] += 1.0
    wet_l = signal.fftconvolve(mono, ir_l, mode="full")[: len(mono)]
    wet_r = signal.fftconvolve(mono, ir_r, mode="full")[: len(mono)]
    dry = mono * (1.0 - wet)
    return np.stack([dry + wet_l * wet * 0.45, dry + wet_r * wet * 0.45], axis=-1)


def _synth_whoosh(dur: float, f_low: float, f_peak: float, pan_dir: float, sub_weight: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    u = np.linspace(0.0, 1.0, n)
    env = np.sin(np.pi * u) ** 1.65
    src_l = _pink_noise(n, rng) * 0.8 + rng.standard_normal(n) * 0.2
    src_r = _pink_noise(n, rng) * 0.8 + rng.standard_normal(n) * 0.2
    bands = np.geomspace(max(80.0, f_low), min(14000.0, f_peak), 6)
    out_l = np.zeros(n); out_r = np.zeros(n)
    for idx, fc in enumerate(bands):
        sos = signal.butter(2, [max(45.0, fc * 0.65), min(SR * 0.45, fc * 1.45)], btype="bandpass", fs=SR, output="sos")
        frac = idx / max(1, len(bands) - 1)
        benv = np.exp(-((u - (0.46 + (frac - 0.5) * 0.14)) / (0.28 - 0.13 * frac)) ** 2)
        out_l += signal.sosfilt(sos, src_l) * benv
        out_r += signal.sosfilt(sos, src_r) * benv
    if sub_weight > 0:
        ph = 2.0 * np.pi * np.cumsum(95.0 - 52.0 * u) / SR
        sub = np.sin(ph) * (np.sin(np.pi * u) ** 2.2) * sub_weight * 2.2
        out_l += sub; out_r += sub
    pan = np.clip(0.5 + pan_dir * (u - 0.5) * 0.85, 0.08, 0.92)
    return np.stack([out_l * env * np.cos(pan * np.pi * 0.5), out_r * env * np.sin(pan * np.pi * 0.5)], axis=-1)


def _synth_impact(dur: float, f_start: float, f_end: float, punch_snap: float, reverb_s: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR); t = np.linspace(0.0, dur, n)
    ph = 2.0 * np.pi * np.cumsum(f_end + (f_start - f_end) * np.exp(-t * 14.0)) / SR
    sub = np.sin(ph) * np.exp(-t * (2.6 / max(0.5, dur * 0.55)))
    grit = np.tanh(np.sin(ph * 1.98) * 2.5) * np.exp(-t * 7.5) * 0.35
    crack = signal.sosfilt(signal.butter(2, [900, 9500], btype="bandpass", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t * 58.0) * punch_snap
    thump = signal.sosfilt(signal.butter(2, [180, 850], btype="bandpass", fs=SR, output="sos"), _pink_noise(n, rng)) * np.exp(-t * 12.0) * 0.65
    return _stereo_reverb(sub * 1.15 + grit + crack + thump, decay_sec=reverb_s, wet=0.38, rng=rng)


def _synth_riser(dur: float, f0: float, f1: float, shimmer: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR); u = np.linspace(0.0, 1.0, n)
    rise_env = np.where(u < 0.94, np.power(u / 0.94, 2.2), np.exp(-(u - 0.94) * 55.0))
    l_ch = np.zeros(n); r_ch = np.zeros(n)
    for det, pan in [(-0.008, 0.25), (0.0, 0.5), (0.009, 0.75), (0.017, 0.88)]:
        ph = 2.0 * np.pi * np.cumsum(f0 * np.power(f1 / f0, u ** 1.35) * (1.0 + det)) / SR
        sig = np.sin(ph) + 0.32 * np.sin(2 * ph) + shimmer * 0.18 * np.sin(3 * ph)
        l_ch += sig * (1.0 - pan); r_ch += sig * pan
    sos = signal.butter(2, [1400, 12000], btype="bandpass", fs=SR, output="sos")
    air_l = signal.sosfilt(sos, rng.standard_normal(n)) * np.power(u, 2.8) * 0.45
    air_r = signal.sosfilt(sos, rng.standard_normal(n)) * np.power(u, 2.8) * 0.45
    return np.stack([(l_ch + air_l) * rise_env, (r_ch + air_r) * rise_env], axis=-1)


def _synth_ui(variant: str, base_hz: float, dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR); t = np.linspace(0.0, dur, n)
    if variant == "pop_up":
        ph = 2.0 * np.pi * np.cumsum(base_hz * (0.62 + 0.95 * (1.0 - np.exp(-t * 48.0)))) / SR
        mono = (np.sin(ph) + 0.2 * np.sin(2 * ph)) * np.exp(-t * 28.0)
    elif variant == "pop_down":
        ph = 2.0 * np.pi * np.cumsum(base_hz * (1.35 - 0.72 * (1.0 - np.exp(-t * 42.0)))) / SR
        mono = np.sin(ph) * np.exp(-t * 30.0)
    elif variant == "chime_double":
        mono = (np.sin(2 * np.pi * base_hz * t) + 0.25 * np.sin(4 * np.pi * base_hz * t)) * np.exp(-t * 14.0)
        t2 = np.maximum(0.0, t - 0.075)
        mono += (t >= 0.075) * (np.sin(2 * np.pi * base_hz * 1.25 * t2) + 0.2 * np.sin(4 * np.pi * base_hz * 1.25 * t2)) * np.exp(-t2 * 11.0)
    elif variant == "chime_triple":
        mono = np.zeros(n)
        for idx, mult in enumerate((1.0, 1.25, 1.5)):
            off = idx * 0.065
            tt = np.maximum(0.0, t - off)
            mono += (t >= off) * np.sin(2 * np.pi * base_hz * mult * tt) * np.exp(-tt * 12.0)
    elif variant == "tactile_click":
        sos = signal.butter(2, [max(400, base_hz * 0.7), min(14000, base_hz * 3.5)], btype="bandpass", fs=SR, output="sos")
        mono = signal.sosfilt(sos, rng.standard_normal(n)) * np.exp(-t * 140.0) + np.sin(2 * np.pi * base_hz * t) * np.exp(-t * 95.0) * 0.55
    else:
        sos = signal.butter(2, [1200, 9500], btype="bandpass", fs=SR, output="sos")
        mono = signal.sosfilt(sos, rng.standard_normal(n)) * np.exp(-t * 170.0) * 0.9 + np.sin(2 * np.pi * base_hz * 0.35 * t) * np.exp(-t * 75.0) * 0.7
    return _stereo_reverb(mono, decay_sec=0.14, wet=0.16, rng=rng)


def _synth_foley(variant: str, dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR); t = np.linspace(0.0, dur, n); mono = np.zeros(n)

    def imp(off: float, lo: float, hi: float, dec: float, amp: float, hz: float = 0.0):
        i0 = int(off * SR)
        if i0 >= n: return
        seg = n - i0; tt = np.linspace(0.0, seg / SR, seg)
        b = signal.sosfilt(signal.butter(2, [lo, hi], btype="bandpass", fs=SR, output="sos"), rng.standard_normal(seg)) * np.exp(-tt * dec) * amp
        if hz > 0: b += np.sin(2 * np.pi * hz * tt) * np.exp(-tt * dec * 0.8) * amp * 0.35
        mono[i0:] += b

    if variant == "dslr_shutter":
        imp(0.005, 500, 4200, 120, 0.9, 320); imp(0.022, 1800, 11000, 160, 1.0, 1450)
        imp(0.092, 1400, 9500, 145, 0.85, 1180); imp(0.115, 350, 2600, 95, 0.65, 260)
    elif variant == "film_advance":
        for k in range(7):
            imp(0.02 + k * 0.042 + rng.uniform(-0.003, 0.003), 1600, 10500, 180, 0.75 + 0.04 * k, 900 + k * 70)
    elif variant == "projector_click":
        imp(0.008, 300, 2400, 85, 1.0, 210); imp(0.048, 2200, 12000, 150, 0.8, 1950); imp(0.088, 600, 5000, 110, 0.7)
    elif variant == "paper_flip":
        sos = signal.butter(2, [1800, 9500], btype="bandpass", fs=SR, output="sos")
        mono = signal.sosfilt(sos, _pink_noise(n, rng)) * (np.sin(np.pi * (t / dur)) ** 2.0)
        imp(dur * 0.35, 2400, 11000, 55, 0.7)
    elif variant == "tape_stop":
        imp(0.01, 400, 5000, 110, 0.85, 280)
        ph = 2.0 * np.pi * np.cumsum(360.0 * np.exp(-t * 3.6) + 32.0) / SR
        mono += np.sin(ph) * np.exp(-t * 2.4) * 0.6
    elif variant == "pen_scribble":
        for k in range(5):
            imp(0.02 + k * 0.055, 2800, 12500, 75, 0.65 + rng.uniform(-0.1, 0.2))
    else:
        imp(0.006, 1200, 9000, 175, 1.0, 1650); imp(0.032, 800, 6000, 140, 0.65, 840)
    return _stereo_reverb(mono, decay_sec=0.20, wet=0.18, rng=rng)


def _synth_ambience(kind: str, dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR); t = np.linspace(0.0, dur, n)
    p_l, p_r = _pink_noise(n, rng), _pink_noise(n, rng)
    if kind == "vinyl":
        sos = signal.butter(2, [300, 6500], btype="bandpass", fs=SR, output="sos")
        l, r = signal.sosfilt(sos, p_l) * 0.25, signal.sosfilt(sos, p_r) * 0.25
        for _ in range(int(dur * 16)):
            idx = int(rng.integers(100, n - 100)); amp = rng.uniform(0.35, 1.0) * rng.choice([-1.0, 1.0])
            l[idx : idx + 6] += amp * np.exp(-np.arange(6) * 0.9); r[idx : idx + 6] += amp * 0.8 * np.exp(-np.arange(6) * 0.9)
        return np.stack([l, r], axis=-1)
    if kind == "tape":
        sos = signal.butter(2, [1800, 11500], btype="bandpass", fs=SR, output="sos")
        return np.stack([signal.sosfilt(sos, p_l) + 0.08 * np.sin(2 * np.pi * 60 * t), signal.sosfilt(sos, p_r) + 0.08 * np.sin(2 * np.pi * 60 * t + 0.4)], axis=-1)
    if kind == "drone":
        fb = rng.choice([55.0, 65.4, 73.4, 82.4, 98.0])
        mod = 1.0 + 0.004 * np.sin(2 * np.pi * 0.35 * t)
        l = np.sin(2 * np.pi * fb * t * mod) + 0.4 * np.sin(2 * np.pi * fb * 1.5 * t) + 0.15 * np.sin(2 * np.pi * fb * 2.01 * t)
        r = np.sin(2 * np.pi * fb * t * (2.0 - mod)) + 0.4 * np.sin(2 * np.pi * fb * 1.503 * t) + 0.15 * np.sin(2 * np.pi * fb * 1.99 * t)
        sos = signal.butter(2, 420, btype="lowpass", fs=SR, output="sos")
        return np.stack([signal.sosfilt(sos, l + p_l * 0.12), signal.sosfilt(sos, r + p_r * 0.12)], axis=-1)
    if kind == "rain":
        sos = signal.butter(2, [450, 8200], btype="bandpass", fs=SR, output="sos")
        sw = 0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * t)
        return np.stack([signal.sosfilt(sos, p_l) * sw, signal.sosfilt(sos, p_r) * sw], axis=-1)
    sos = signal.butter(2, [140, 1200], btype="bandpass", fs=SR, output="sos")
    return np.stack([signal.sosfilt(sos, p_l) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.32 * t)), signal.sosfilt(sos, p_r) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.32 * t + 0.7))], axis=-1)


def _synth_glitch(variant: str, dur: float, seed: int) -> np.ndarray:
    """Crisp digital stutter, data telemetry burst, static zap, and VHS glitch cuts."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR); t = np.linspace(0.0, dur, n)
    if variant == "stutter":
        raw = signal.sosfilt(signal.butter(2, [800, 12000], btype="bandpass", fs=SR, output="sos"), rng.standard_normal(n))
        gate = ((np.sin(2 * np.pi * rng.uniform(18, 42) * t) > 0).astype(np.float64)) * (np.sin(np.pi * t / dur) ** 0.7)
        carrier = np.sin(2 * np.pi * rng.uniform(420, 1800) * t) * 0.45
        l = (raw + carrier) * gate
        r = (np.roll(raw, 180) + carrier * 0.8) * gate
        return np.stack([l, r], axis=-1)
    if variant == "telemetry":
        mono = np.zeros(n)
        step = max(800, int(0.032 * SR))
        for i0 in range(0, n - step, step):
            f = rng.choice([880, 1175, 1480, 1760, 2093, 2637])
            tt = np.linspace(0.0, step / SR, step)
            mono[i0 : i0 + step] = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 22.0)
        return _stereo_reverb(mono, 0.16, 0.22, rng)
    # zap / static burst
    f = np.geomspace(rng.uniform(2200, 5200), rng.uniform(120, 420), n)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    zap = np.tanh(np.sin(ph) * 3.0) * np.exp(-t * 14.0)
    nz = signal.sosfilt(signal.butter(2, [2000, 14000], btype="bandpass", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t * 25.0) * 0.7
    return _stereo_reverb(zap + nz, 0.18, 0.25, rng)


def _synth_braam_or_reverse(variant: str, dur: float, seed: int) -> np.ndarray:
    """Trailer brass-sub Braams, deep 808 Sub-Drops, and Reverse Cymbal Transition Swells."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR); t = np.linspace(0.0, dur, n); u = t / dur
    if variant == "braam":
        f0 = rng.choice([41.2, 46.2, 49.0, 55.0, 61.7])
        env = (1.0 - np.exp(-t * 18.0)) * np.exp(-t * (1.2 / max(0.8, dur * 0.5)))
        l = np.zeros(n); r = np.zeros(n)
        for det, pan in [(-0.006, 0.2), (0.0, 0.5), (0.007, 0.8)]:
            sig = np.zeros(n)
            for h_idx in range(1, 7):
                sig += (1.0 / h_idx) * np.sin(2 * np.pi * f0 * h_idx * (1.0 + det) * t)
            sig = np.tanh(sig * 2.4)
            l += sig * (1.0 - pan); r += sig * pan
        sos = signal.butter(2, 950, btype="lowpass", fs=SR, output="sos")
        return np.stack([signal.sosfilt(sos, l) * env, signal.sosfilt(sos, r) * env], axis=-1)
    if variant == "sub_drop":
        f = np.geomspace(rng.uniform(95, 135), rng.uniform(24, 34), n)
        ph = 2.0 * np.pi * np.cumsum(f) / SR
        mono = np.sin(ph) * (1.0 - np.exp(-t * 80.0)) * np.exp(-t * 1.45)
        return np.stack([mono, mono], axis=-1)
    # reverse_cymbal swell
    sos = signal.butter(2, [2200, 14500], btype="bandpass", fs=SR, output="sos")
    l = signal.sosfilt(sos, rng.standard_normal(n))
    r = signal.sosfilt(sos, rng.standard_normal(n))
    env = np.where(u < 0.93, np.power(u / 0.93, 3.0), np.exp(-(u - 0.93) * 65.0))
    return np.stack([l * env, r * env], axis=-1)


def build_foleycraft_pack() -> dict[str, Any]:
    """Generate all 256 broadcast-grade 24-bit/48kHz stereo WAVs organized in 8 clean folders."""
    if PACK_DIR.is_dir():
        for p in PACK_DIR.iterdir():
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
    folders = {
        "01_Whooshes_&_Transitions": PACK_DIR / "01_Whooshes_&_Transitions",
        "02_Cinematic_Impacts_&_Hits": PACK_DIR / "02_Cinematic_Impacts_&_Hits",
        "03_Risers_&_Tension_Swells": PACK_DIR / "03_Risers_&_Tension_Swells",
        "04_UI_Pops_Clicks_&_Text": PACK_DIR / "04_UI_Pops_Clicks_&_Text",
        "05_Camera_Film_&_Foley": PACK_DIR / "05_Camera_Film_&_Foley",
        "06_Analog_Ambience_&_Room_Tones": PACK_DIR / "06_Analog_Ambience_&_Room_Tones",
        "07_Glitch_Data_&_Tech_FX": PACK_DIR / "07_Glitch_Data_&_Tech_FX",
        "08_Braams_SubDrops_&_Reverse": PACK_DIR / "08_Braams_SubDrops_&_Reverse",
    }
    for d in folders.values():
        d.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {k: 0 for k in folders}

    # 1. 38 Whooshes & Transitions
    w_styles = [
        ("FastWhip", 0.34, 240, 7800, 0.22, 8),
        ("SmoothAir", 0.70, 145, 4000, 0.38, 8),
        ("DeepBassPass", 1.05, 78, 2200, 0.90, 8),
        ("CrispSlide", 0.48, 400, 9800, 0.12, 6),
        ("CinematicZoom", 0.92, 100, 5600, 0.80, 4),
        ("MicroFlick", 0.22, 480, 11000, 0.05, 4),
    ]
    idx = 1
    for lbl, dur, fl, fp, sub, cnt in w_styles:
        for k in range(cnt):
            pan = 1.0 if k % 2 == 0 else -1.0
            d = round(dur * (0.85 + 0.08 * (k % 4)), 2)
            fn = f"FC_Whoosh_{lbl}_{idx:02d}.wav"
            _write_wav_24bit_stereo(folders["01_Whooshes_&_Transitions"] / fn, _synth_whoosh(d, fl * (0.9 + 0.06 * k), fp * (0.92 + 0.04 * (k % 3)), pan, sub, 1000 + idx))
            counts["01_Whooshes_&_Transitions"] += 1; idx += 1

    # 2. 36 Cinematic Impacts & Hits
    i_styles = [
        ("SubBoom", 2.0, 130, 32, 0.55, 1.2, 8),
        ("PunchHit", 1.1, 185, 46, 1.05, 0.55, 8),
        ("TrailerSlam", 2.6, 150, 28, 1.20, 1.6, 6),
        ("CleanThud", 0.8, 145, 48, 0.38, 0.35, 6),
        ("TitleDrop", 1.45, 175, 38, 0.88, 0.88, 8),
    ]
    idx = 1
    for lbl, dur, fs, fe, snap, rev, cnt in i_styles:
        for k in range(cnt):
            fn = f"FC_Impact_{lbl}_{idx:02d}.wav"
            _write_wav_24bit_stereo(folders["02_Cinematic_Impacts_&_Hits"] / fn, _synth_impact(dur * (0.9 + 0.05 * (k % 4)), fs + k * 6, max(24, fe - k), snap, rev, 2000 + idx))
            counts["02_Cinematic_Impacts_&_Hits"] += 1; idx += 1

    # 3. 32 Risers & Tension Swells
    r_styles = [
        ("FastBuild_1s", 1.25, 120, 960, 0.30, 8),
        ("SmoothSwell_2s", 2.1, 90, 760, 0.32, 8),
        ("TensionClimb_3s", 3.1, 70, 920, 0.48, 6),
        ("BrightShimmer", 2.3, 240, 1880, 0.72, 6),
        ("DarkSubRise", 3.2, 48, 300, 0.16, 4),
    ]
    idx = 1
    for lbl, dur, f0, f1, sh, cnt in r_styles:
        for k in range(cnt):
            fn = f"FC_Riser_{lbl}_{idx:02d}.wav"
            _write_wav_24bit_stereo(folders["03_Risers_&_Tension_Swells"] / fn, _synth_riser(dur + 0.15 * (k % 3), f0 * (0.9 + 0.05 * k), f1 * (0.92 + 0.05 * k), sh, 3000 + idx))
            counts["03_Risers_&_Tension_Swells"] += 1; idx += 1

    # 4. 38 UI Pops, Clicks, Chimes & Keystrokes
    ui_styles = [
        ("PopIn", "pop_up", 420, 0.21, 8),
        ("PopOut", "pop_down", 540, 0.19, 6),
        ("ChimeDouble", "chime_double", 580, 0.46, 6),
        ("ChimeTriple", "chime_triple", 620, 0.56, 4),
        ("MouseClick", "tactile_click", 1350, 0.11, 7),
        ("Keystroke", "type_key", 720, 0.11, 7),
    ]
    idx = 1
    for lbl, var, hz, dur, cnt in ui_styles:
        for k in range(cnt):
            fn = f"FC_UI_{lbl}_{idx:02d}.wav"
            _write_wav_24bit_stereo(folders["04_UI_Pops_Clicks_&_Text"] / fn, _synth_ui(var, hz * (0.82 + 0.09 * k), dur, 4000 + idx))
            counts["04_UI_Pops_Clicks_&_Text"] += 1; idx += 1

    # 5. 32 Camera, Film, Paper & Mechanical Foley
    f_styles = [
        ("DSLR_Shutter", "dslr_shutter", 0.36, 6),
        ("Film_Advance", "film_advance", 0.45, 5),
        ("Projector_Snap", "projector_click", 0.33, 5),
        ("Paper_Flip", "paper_flip", 0.32, 6),
        ("Tape_Stop", "tape_stop", 0.72, 5),
        ("Mech_Switch", "switch_toggle", 0.18, 5),
    ]
    idx = 1
    for lbl, var, dur, cnt in f_styles:
        for k in range(cnt):
            fn = f"FC_Foley_{lbl}_{idx:02d}.wav"
            _write_wav_24bit_stereo(folders["05_Camera_Film_&_Foley"] / fn, _synth_foley(var, dur + 0.03 * (k % 3), 5000 + idx))
            counts["05_Camera_Film_&_Foley"] += 1; idx += 1

    # 6. 24 Analog Ambience & Studio Room Tones
    a_styles = [("VinylCrackle", "vinyl", 4.0, 5), ("TapeHiss", "tape", 4.0, 4), ("WarmDrone", "drone", 4.5, 6), ("RainWindow", "rain", 4.0, 5), ("NightWind", "wind", 4.0, 4)]
    idx = 1
    for lbl, kind, dur, cnt in a_styles:
        for k in range(cnt):
            fn = f"FC_Amb_{lbl}_{idx:02d}.wav"
            _write_wav_24bit_stereo(folders["06_Analog_Ambience_&_Room_Tones"] / fn, _synth_ambience(kind, dur, 6000 + idx))
            counts["06_Analog_Ambience_&_Room_Tones"] += 1; idx += 1

    # 7. 28 Glitch, Data & Tech FX
    g_styles = [("StutterCut", "stutter", 0.42, 10), ("DataTelemetry", "telemetry", 0.55, 10), ("DigitalZap", "zap", 0.36, 8)]
    idx = 1
    for lbl, var, dur, cnt in g_styles:
        for k in range(cnt):
            fn = f"FC_Glitch_{lbl}_{idx:02d}.wav"
            _write_wav_24bit_stereo(folders["07_Glitch_Data_&_Tech_FX"] / fn, _synth_glitch(var, dur + 0.05 * (k % 4), 7000 + idx))
            counts["07_Glitch_Data_&_Tech_FX"] += 1; idx += 1

    # 8. 28 Braams, 808 Sub-Drops & Reverse Cymbals
    b_styles = [("CinemaBraam", "braam", 2.4, 10), ("SubDrop808", "sub_drop", 1.8, 10), ("ReverseCymbal", "reverse_cymbal", 1.9, 8)]
    idx = 1
    for lbl, var, dur, cnt in b_styles:
        for k in range(cnt):
            fn = f"FC_Trailer_{lbl}_{idx:02d}.wav"
            _write_wav_24bit_stereo(folders["08_Braams_SubDrops_&_Reverse"] / fn, _synth_braam_or_reverse(var, dur + 0.2 * (k % 3), 8000 + idx))
            counts["08_Braams_SubDrops_&_Reverse"] += 1; idx += 1

    (PACK_DIR / "Read Me.txt").write_text(
        """FoleyCraft Studio SFX v2.0 — 256 Broadcast 24-bit / 48kHz Stereo WAV Library
=============================================================================

Format:  True 24-bit PCM Stereo WAV @ 48,000 Hz (Peak -1.0 dBFS, Zero Clipping)
Works:   Premiere Pro, DaVinci Resolve, After Effects, CapCut, Final Cut Pro, Logic, Ableton

8 Curated Zero-Bloat Folders (256 Essential Sounds):
  01_Whooshes_&_Transitions        (38 WAVs)
  02_Cinematic_Impacts_&_Hits      (36 WAVs)
  03_Risers_&_Tension_Swells       (32 WAVs)
  04_UI_Pops_Clicks_&_Text         (38 WAVs)
  05_Camera_Film_&_Foley           (32 WAVs — DSLR shutters, film advance, paper flips, tape stops)
  06_Analog_Ambience_&_Room_Tones  (24 WAVs — Vinyl, tape hiss, warm drones, rain, rooftop wind)
  07_Glitch_Data_&_Tech_FX         (28 WAVs — Stutters, telemetry beeps, digital zaps)
  08_Braams_SubDrops_&_Reverse     (28 WAVs — Trailer braams, 808 sub-drops, reverse cymbals)
""",
        encoding="utf-8",
    )
    (PACK_DIR / "COMMERCIAL_ROYALTY_FREE_LICENSE.txt").write_text(
        """FoleyCraft Studio SFX v2.0 — Commercial Royalty-Free License
=============================================================
- 100% original studio synthesized audio — ZERO copyrighted samples, ZERO Content ID claims.
- Cleared for unlimited personal and commercial client video work (YouTube, Reels, Ads, Film, Games).
""",
        encoding="utf-8",
    )

    return {"pack_dir": str(PACK_DIR), "total_wav_files": sum(counts.values()), "folders": counts}


if __name__ == "__main__":
    print(build_foleycraft_pack())
