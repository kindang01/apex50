"""APEX-50 v7 Commercial Trailer, High-Design Cover & Market-Priced Packaging Pipeline (v2.0):
  1. KineticPulse Pro v2.0 ($9+ USD) — 14-in-1 AE ScriptUI .jsx + 60fps Commercial Motion Trailer
  2. CineCraft Film & Resolve Master Pack v2.0 ($12+ USD) — 40 .cube LUTs + 10 .drfx + 14 1080p24 Overlays + 12 4K PNG Frames + Multi-Scene 35mm Grading Reel
  3. FoleyCraft Studio SFX v2.0 ($9+ USD) — 256 24-bit/48kHz WAVs (8 folders) + High-Converting "SILENT vs. WITH SFX" Cinema Edit Trailer
"""

from __future__ import annotations

import base64
import json
import math
import shutil
import subprocess
import tempfile
import wave
import zipfile
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .config import ARTIFACTS_DIR, WORKSPACE_DIR
from .native_cinecraft import LUT_PROFILES, PACK_DIR as CINECRAFT_DIR, build_cinecraft_pack
from .native_foleycraft import PACK_DIR as FOLEYCRAFT_DIR, SR, build_foleycraft_pack

GUMROAD_ROOT = WORKSPACE_DIR / "GUMROAD_READY_PACK"
KINETIC_DIR = GUMROAD_ROOT / "03_KineticPulse_Pro_v1_AE_ScriptUI"
NATIVE_SRC = ARTIFACTS_DIR / "native_studio"


def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf"]
    )
    for c in candidates:
        if Path(c).is_file():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def _find_chrome() -> str:
    for c in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ):
        if Path(c).is_file():
            return c
    return "chrome"


def _render_html_to_png(html_body: str, out_png: Path, width: int = 1280, height: int = 720) -> None:
    tmp_html = out_png.with_suffix(".tmp.html")
    tmp_html.write_text(html_body, encoding="utf-8")
    try:
        subprocess.run(
            [_find_chrome(), "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
             f"--window-size={width},{height}", f"--screenshot={out_png}", tmp_html.as_uri()],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30,
        )
    finally:
        tmp_html.unlink(missing_ok=True)


def _img_data_uri(img_path: Path) -> str:
    ext = img_path.suffix.lower().lstrip(".")
    mime = "jpeg" if ext in ("jpg", "jpeg") else "png"
    return f"data:image/{mime};base64,{base64.b64encode(img_path.read_bytes()).decode('ascii')}"


def _read_wav_24(wav_path: Path) -> np.ndarray:
    with wave.open(str(wav_path), "rb") as wf:
        ch, sw = wf.getnchannels(), wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        pad = np.where((b[:, 2:3] & 0x80) != 0, np.uint8(0xFF), np.uint8(0x00))
        arr = np.concatenate([b, pad], axis=1).view("<i4").reshape(-1).astype(np.float64) / float(1 << 23)
    else:
        arr = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    return arr.reshape(-1, 2) if ch == 2 else np.stack([arr, arr], axis=-1)


def _write_wav_16(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    pcm = (np.clip(stereo, -0.98, 0.98) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(pcm.tobytes())


def _mix_cue(mix: np.ndarray, ts: float, wav_path: Path, gain: float = 0.75) -> None:
    if not wav_path.is_file():
        return
    s = _read_wav_24(wav_path) * gain
    i0 = int(ts * SR)
    i1 = min(len(mix), i0 + len(s))
    if i1 > i0 and i0 >= 0:
        mix[i0:i1] += s[: i1 - i0]


def _ken_burns_bgr(img_bgr: np.ndarray, u: float, w: int = 1280, h: int = 720, zoom_start: float = 1.02, zoom_end: float = 1.12, pan_x: float = 0.0) -> np.ndarray:
    """Smooth sub-pixel Ken Burns dolly-in & subtle pan on a real cinema still."""
    ih, iw = img_bgr.shape[:2]
    z = zoom_start + (zoom_end - zoom_start) * u
    cw, ch = iw / z, ih / z
    cx = iw * (0.5 + pan_x * (u - 0.5))
    cy = ih * 0.5
    x0 = max(0.0, min(iw - cw, cx - cw / 2.0))
    y0 = max(0.0, min(ih - ch, cy - ch / 2.0))
    M = np.float32([[w / cw, 0, -x0 * (w / cw)], [0, h / ch, -y0 * (h / ch)]])
    return cv2.warpAffine(img_bgr, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)


def _apply_lut_ffmpeg_img(src_img: Path, cube_path: Path, out_img: Path, w: int = 1280, h: int = 720) -> None:
    esc_cube = str(cube_path).replace("\\", "/").replace(":", r"\:")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src_img),
         "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},lut3d='{esc_cube}'",
         "-frames:v", "1", str(out_img)],
        check=True, timeout=25,
    )


def _load_cinema_stills() -> list[tuple[str, Path]]:
    stills = [
        ("TWILIGHT OVERLOOK", NATIVE_SRC / "cinema_reference_still.jpg"),
        ("TOKYO NEON RAIN", NATIVE_SRC / "cinema_still_02_tokyo.jpg"),
        ("COASTAL GOLDEN HOUR", NATIVE_SRC / "cinema_still_03_porsche.jpg"),
        ("ARTISAN CAFE", NATIVE_SRC / "cinema_still_04_cafe.jpg"),
    ]
    return [(lbl, p) for lbl, p in stills if p.is_file()]


# =============================================================================
# 1. KineticPulse Pro v2.0 ($9+) — High-Design 60fps Commercial Motion Trailer
# =============================================================================
def _render_kineticpulse_trailer_v2(out_mp4: Path) -> None:
    w, h, fps = 1280, 720, 60
    dur_sec = 22.0
    n_frames = int(dur_sec * fps)

    # Sync crisp FoleyCraft v2 sound design to every visual cut & animation hit!
    mix = np.zeros((int(dur_sec * SR), 2), dtype=np.float64)
    _mix_cue(mix, 0.05, FOLEYCRAFT_DIR / "03_Risers_&_Tension_Swells" / "FC_Riser_FastBuild_1s_01.wav", 0.55)
    _mix_cue(mix, 1.30, FOLEYCRAFT_DIR / "02_Cinematic_Impacts_&_Hits" / "FC_Impact_SubBoom_01.wav", 0.72)
    _mix_cue(mix, 2.50, FOLEYCRAFT_DIR / "01_Whooshes_&_Transitions" / "FC_Whoosh_FastWhip_01.wav", 0.65)
    _mix_cue(mix, 3.05, FOLEYCRAFT_DIR / "04_UI_Pops_Clicks_&_Text" / "FC_UI_PopIn_01.wav", 0.75)
    _mix_cue(mix, 6.50, FOLEYCRAFT_DIR / "01_Whooshes_&_Transitions" / "FC_Whoosh_CrispSlide_25.wav", 0.65)
    for k in range(8):
        _mix_cue(mix, 7.1 + k * 0.14, FOLEYCRAFT_DIR / "04_UI_Pops_Clicks_&_Text" / "FC_UI_Keystroke_32.wav", 0.50)
    _mix_cue(mix, 8.6, FOLEYCRAFT_DIR / "04_UI_Pops_Clicks_&_Text" / "FC_UI_ChimeDouble_15.wav", 0.72)
    _mix_cue(mix, 10.50, FOLEYCRAFT_DIR / "01_Whooshes_&_Transitions" / "FC_Whoosh_SmoothAir_09.wav", 0.65)
    for k in range(5):
        _mix_cue(mix, 11.0 + k * 0.12, FOLEYCRAFT_DIR / "04_UI_Pops_Clicks_&_Text" / "FC_UI_PopIn_02.wav", 0.55)
    _mix_cue(mix, 14.50, FOLEYCRAFT_DIR / "01_Whooshes_&_Transitions" / "FC_Whoosh_DeepBassPass_17.wav", 0.70)
    _mix_cue(mix, 18.50, FOLEYCRAFT_DIR / "08_Braams_SubDrops_&_Reverse" / "FC_Trailer_CinemaBraam_01.wav", 0.65)
    _mix_cue(mix, 18.50, FOLEYCRAFT_DIR / "02_Cinematic_Impacts_&_Hits" / "FC_Impact_TitleDrop_29.wav", 0.60)

    tmp_wav = out_mp4.with_suffix(".tmp.wav")
    _write_wav_16(tmp_wav, mix)

    # Pre-load Tokyo Neon cinema still for Scene 4 (Handheld Camera Shake demo!)
    tokyo_p = NATIVE_SRC / "cinema_still_02_tokyo.jpg"
    tokyo_pil = Image.open(tokyo_p).convert("RGB").resize((660, 440), Image.Resampling.LANCZOS) if tokyo_p.is_file() else None

    f_xl = _font(64, True)
    f_lg = _font(42, True)
    f_md = _font(26, True)
    f_sm = _font(18, False)
    f_xs = _font(15, True)

    # Pre-build rich dark radial studio background (RGB)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rad = np.sqrt(((xx - w * 0.55) / (w * 0.65)) ** 2 + ((yy - h * 0.35) / (h * 0.65)) ** 2)
    glow = np.clip(1.0 - rad, 0.0, 1.0) ** 2.0
    bg_arr = np.zeros((h, w, 3), dtype=np.uint8)
    bg_arr[..., 0] = np.clip(9 + glow * 16, 0, 255).astype(np.uint8)
    bg_arr[..., 1] = np.clip(13 + glow * 26, 0, 255).astype(np.uint8)
    bg_arr[..., 2] = np.clip(22 + glow * 44, 0, 255).astype(np.uint8)
    bg_base = Image.fromarray(bg_arr, mode="RGB")

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-i", str(tmp_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for f in range(n_frames):
            t = f / fps
            img = bg_base.copy()
            dr = ImageDraw.Draw(img, "RGBA")

            # Scene 0 (0.0 - 2.5s): Punchy Kinetic Hook
            if t < 2.5:
                if t < 1.25:
                    u = min(1.0, t / 0.35)
                    ease = 1.0 - (1.0 - u) ** 3
                    y_off = int((1.0 - ease) * 45)
                    dr.text((w // 2, 295 + y_off), "STOP SHIPPING FLAT KEYFRAMES.", font=f_xl, fill=(248, 250, 252), anchor="mm")
                    dr.text((w // 2, 375 + y_off), "Hand-keying bounce & padding wastes hours every week.", font=f_md, fill=(148, 163, 184), anchor="mm")
                else:
                    dt = t - 1.25
                    sc = 1.0 + 0.16 * math.sin(2.8 * dt * 2 * math.pi) / math.exp(5.2 * dt)
                    dr.rounded_rectangle([w // 2 - 210, 195, w // 2 + 210, 238], radius=22, fill=(56, 189, 248, 45), outline=(56, 189, 248, 180), width=2)
                    dr.text((w // 2, 217), "AFTER EFFECTS SCRIPTUI PANEL • .JSX", font=f_xs, fill=(125, 211, 252), anchor="mm")
                    dr.text((w // 2, 325), "KineticPulse Pro v2.0", font=_font(max(40, int(74 * sc)), True), fill=(255, 255, 255), anchor="mm")
                    dr.text((w // 2, 415), "14 Native Expression Tools  •  1 Click  •  Zero Missing Plugins", font=f_md, fill=(251, 191, 36), anchor="mm")

            # Scene 1 (2.5 - 6.5s): Elastic Overshoot + Auto Squash & Stretch (Side-by-Side Glass Cards)
            elif t < 6.5:
                tl = t - 2.5
                dr.text((54, 48), "01  •  ELASTIC OVERSHOOT + VELOCITY SQUASH & STRETCH", font=f_md, fill=(56, 189, 248))
                dr.line([(w // 2, 110), (w // 2, 650)], fill=(51, 65, 85, 180), width=2)
                dr.rounded_rectangle([54, 108, 285, 146], radius=10, fill=(244, 63, 94, 45), outline=(244, 63, 94, 160), width=1)
                dr.text((170, 127), "BEFORE • FLAT LINEAR", font=f_xs, fill=(253, 164, 175), anchor="mm")
                dr.rounded_rectangle([w // 2 + 54, 108, w // 2 + 375, 146], radius=10, fill=(16, 185, 129, 45), outline=(16, 185, 129, 170), width=1)
                dr.text((w // 2 + 214, 127), "AFTER • 1-CLICK ELASTIC SPRING", font=f_xs, fill=(110, 231, 183), anchor="mm")

                mt = max(0.0, tl - 0.45)
                dur_m = 0.42
                lin = min(1.0, mt / dur_m)
                if mt <= dur_m:
                    el = 1.0 - (1.0 - lin) ** 2.4
                    vel = (1.0 - lin) * 1.4
                else:
                    dt = mt - dur_m
                    el = 1.0 + 0.34 * math.sin(2.5 * dt * 2 * math.pi) / math.exp(4.2 * dt)
                    vel = abs(math.cos(2.5 * dt * 2 * math.pi)) * math.exp(-4.2 * dt) * 0.55

                # Left linear box
                lx = int(155 + 280 * lin)
                dr.rounded_rectangle([lx - 100, 290, lx + 100, 440], radius=18, fill=(30, 41, 59, 230), outline=(100, 116, 139, 200), width=2)
                dr.text((lx, 355), "LINEAR", font=f_md, fill=(203, 213, 225), anchor="mm")
                dr.text((lx, 392), "Stiff robotic stop", font=f_sm, fill=(148, 163, 184), anchor="mm")

                # Right Elastic + Squash/Stretch glowing card
                rx = int(w // 2 + 155 + 280 * el)
                sx = 1.0 + vel * 0.22
                sy = 1.0 / sx
                rw, rh = int(105 * sx), int(78 * sy)
                dr.rounded_rectangle([rx - rw - 8, 365 - rh - 8, rx + rw + 8, 365 + rh + 8], radius=24, fill=(56, 189, 248, 36))
                dr.rounded_rectangle([rx - rw, 365 - rh, rx + rw, 365 + rh], radius=18, fill=(14, 165, 233, 245), outline=(224, 242, 254, 255), width=2)
                dr.text((rx, 350), "SPRING + SQUASH", font=_font(21, True), fill=(9, 13, 22), anchor="mm")
                dr.text((rx, 386), "Amp 6.5 • Freq 2.4", font=f_xs, fill=(15, 23, 42), anchor="mm")

                # Live Bezier/Spring curve preview bottom right
                pts = []
                for k in range(220):
                    tk = k / 60.0
                    yk = (1.0 - (1.0 - min(1.0, tk / dur_m)) ** 2.4) if tk <= dur_m else (1.0 + 0.34 * math.sin(2.5 * (tk - dur_m) * 2 * math.pi) / math.exp(4.2 * (tk - dur_m)))
                    pts.append((w // 2 + 80 + k * 2, int(625 - yk * 90)))
                dr.line(pts, fill=(251, 191, 36, 230), width=3)

            # Scene 2 (6.5 - 10.5s): Smart Auto-Resizing Text Box + Animated $ Odometer Counter!
            elif t < 10.5:
                tl = t - 6.5
                dr.text((54, 48), "02  •  SMART AUTO-RESIZING TEXT BOX + NUMBER COUNTER RIG", font=f_md, fill=(251, 191, 36))
                dr.text((54, 88), "Dynamic sourceRectAtTime() pill box adapts automatically as you edit text — zero manual resizing.", font=f_sm, fill=(148, 163, 184))

                # Live typing headline inside auto-resizing rounded pill!
                full_str = "KINETICPULSE PRO V2.0"
                chars = min(len(full_str), max(3, int((tl - 0.35) * 14)))
                cur_str = full_str[:chars]
                bbox = dr.textbbox((0, 0), cur_str, font=f_lg)
                tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
                pad_x, pad_y = 48, 28
                bx0, by0 = w // 2 - tw // 2 - pad_x, 265 - th // 2 - pad_y
                bx1, by1 = w // 2 + tw // 2 + pad_x, 265 + th // 2 + pad_y
                dr.rounded_rectangle([bx0 - 6, by0 - 6, bx1 + 6, by1 + 6], radius=24, fill=(56, 189, 248, 40))
                dr.rounded_rectangle([bx0, by0, bx1, by1], radius=18, fill=(15, 23, 42, 245), outline=(56, 189, 248, 255), width=3)
                dr.text((w // 2, 265), cur_str, font=f_lg, fill=(255, 255, 255), anchor="mm")
                dr.text((w // 2, by1 + 22), f"AutoBox Width: {tw + pad_x*2}px  •  Pad X: 48px  •  Roundness: 18px", font=f_xs, fill=(125, 211, 252), anchor="mm")

                # Animated Currency Odometer Counter below!
                u_cnt = min(1.0, max(0.0, (tl - 1.2) / 1.8))
                eased_cnt = 1.0 - (1.0 - u_cnt) ** 3
                val_usd = int(round(eased_cnt * 12450))
                dr.rounded_rectangle([w // 2 - 260, 425, w // 2 + 260, 585], radius=20, fill=(17, 24, 39, 240), outline=(16, 185, 129, 220), width=2)
                dr.text((w // 2, 462), "1-CLICK FORMATTED COUNTER SLIDER", font=f_xs, fill=(110, 231, 183), anchor="mm")
                dr.text((w // 2, 526), f"${val_usd:,}", font=_font(68, True), fill=(255, 255, 255), anchor="mm")

            # Scene 3 (10.5 - 14.5s): Ease-Cascade Stagger + 1-Click Easy-Ease 90% Curve
            elif t < 14.5:
                tl = t - 10.5
                dr.text((54, 48), "03  •  SMART LAYER STAGGER + 1-CLICK EASY-EASE CURVES (MINI-FLOW)", font=f_md, fill=(110, 231, 183))
                labels = [
                    ("01  Elastic Overshoot & Gravity Bounce", (14, 165, 233)),
                    ("02  Auto Squash & Stretch + Follow-Through", (56, 189, 248)),
                    ("03  1-Click Easy-Ease 75% / 85% / 90% Expo", (16, 185, 129)),
                    ("04  True Recursive Deep Comp Duplicator", (245, 158, 11)),
                    ("05  9-Point Zero-Jump Anchor Snap & Null Rig", (168, 85, 247)),
                ]
                for idx, (lbl, col) in enumerate(labels):
                    delay = (idx / 4.0) ** 1.45 * 0.65
                    mt = max(0.0, tl - 0.30 - delay)
                    if mt <= 0.36:
                        u = mt / 0.36
                        prog = 1.0 - (1.0 - u) ** 3.2
                    else:
                        dt = mt - 0.36
                        prog = 1.0 + 0.08 * math.sin(2.6 * dt * 2 * math.pi) / math.exp(5.5 * dt)
                    x0 = int(110 + (1.0 - prog) * -420)
                    y0 = 140 + idx * 102
                    dr.rounded_rectangle([x0, y0, x0 + 820, y0 + 78], radius=16, fill=(19, 27, 44, 240), outline=(*col, 220), width=2)
                    dr.rounded_rectangle([x0, y0, x0 + 14, y0 + 78], radius=8, fill=(*col, 255))
                    dr.text((x0 + 38, y0 + 39), lbl, font=f_md, fill=(248, 250, 252), anchor="lm")
                    # Timeline bar preview on right
                    bx = 970 + idx * 32
                    dr.rounded_rectangle([bx, y0 + 22, min(1240, bx + 165), y0 + 56], radius=8, fill=(*col, 210))

            # Scene 4 (14.5 - 18.5s): Organic Handheld Camera Shake on REAL Tokyo Neon Cinema Still!
            elif t < 18.5:
                tl = t - 14.5
                dr.text((54, 48), "04  •  ORGANIC HANDHELD CAMERA SHAKE (MULTI-OCTAVE WIGGLE)", font=f_md, fill=(56, 189, 248))
                if tokyo_pil is not None:
                    # Left static
                    img.paste(tokyo_pil.crop((40, 20, 600, 420)), (56, 150))
                    dr.rounded_rectangle([56, 150, 616, 550], radius=0, outline=(100, 116, 139, 220), width=2)
                    dr.rounded_rectangle([74, 168, 290, 204], radius=8, fill=(15, 23, 42, 220))
                    dr.text((182, 186), "STATIC TRIPOD", font=f_xs, fill=(203, 213, 225), anchor="mm")
                    # Right organic handheld shake
                    sx = int(14 * math.sin(tl * 4.3) + 6 * math.cos(tl * 9.7))
                    sy = int(11 * math.cos(tl * 3.8) + 5 * math.sin(tl * 8.4))
                    ang = 1.1 * math.sin(tl * 2.9) + 0.45 * math.cos(tl * 6.5)
                    shaken = tokyo_pil.rotate(ang, resample=Image.Resampling.BICUBIC)
                    cx0 = max(0, min(100, 50 + sx))
                    cy0 = max(0, min(40, 20 + sy))
                    img.paste(shaken.crop((cx0, cy0, cx0 + 560, cy0 + 400)), (664, 150))
                    dr.rounded_rectangle([664, 150, 1224, 550], radius=0, outline=(56, 189, 248, 255), width=3)
                    dr.rounded_rectangle([682, 168, 1020, 204], radius=8, fill=(14, 165, 233, 235))
                    dr.text((851, 186), "1-CLICK HANDHELD SHAKE (AMP/FREQ)", font=f_xs, fill=(9, 13, 22), anchor="mm")

            # Scene 5 (18.5 - 22.0s): Commercial Outro CTA
            else:
                dt = t - 18.5
                sc = 1.0 + 0.08 * math.sin(2.4 * dt * 2 * math.pi) / math.exp(4.8 * dt)
                dr.text((w // 2, 230), "KineticPulse Pro v2.0", font=_font(max(44, int(74 * sc)), True), fill=(255, 255, 255), anchor="mm")
                dr.text((w // 2, 325), "14 Native After Effects Tools  •  Zero External Plugins", font=f_lg, fill=(56, 189, 248), anchor="mm")
                dr.rounded_rectangle([w // 2 - 280, 395, w // 2 + 280, 470], radius=16, fill=(245, 158, 11, 245))
                dr.text((w // 2, 433), "LAUNCH PRICE: $9+ USD  •  LIFETIME LICENSE", font=_font(24, True), fill=(9, 13, 22), anchor="mm")
                dr.text((w // 2, 520), "Includes KineticPulse_Pro.jsx  •  AE CC 2019–2026 (Win & Mac)  •  Commercial License", font=f_sm, fill=(148, 163, 184), anchor="mm")

            # Bottom sleek progress bar
            dr.rectangle([0, h - 6, int((f / max(1, n_frames - 1)) * w), h], fill=(56, 189, 248, 255))
            proc.stdin.write(np.asarray(img, dtype=np.uint8).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()
        tmp_wav.unlink(missing_ok=True)


def build_kineticpulse_pack() -> dict[str, Any]:
    KINETIC_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(NATIVE_SRC / "KineticPulse_Pro.jsx", KINETIC_DIR / "KineticPulse_Pro.jsx")

    demo_mp4 = KINETIC_DIR / "KineticPulse_Demo_Before_After.mp4"
    _render_kineticpulse_trailer_v2(demo_mp4)

    (KINETIC_DIR / "Read Me.txt").write_text(
        """KineticPulse Pro v2.0 — 14-in-1 After Effects Native Suite (CC 2019 – 2026)
============================================================================

INSTALL IN 30 SECONDS:
  Windows: C:\\Program Files\\Adobe\\Adobe After Effects [ver]\\Support Files\\Scripts\\ScriptUI Panels
  macOS:   /Applications/Adobe After Effects [ver]/Scripts/ScriptUI Panels

  In After Effects: Edit -> Preferences -> Scripting & Expressions ->
  Check "Allow Scripts to Write Files and Access Network" -> Restart AE ->
  Window -> KineticPulse_Pro.jsx

14 NATIVE EXPRESSION TOOLS (ZERO MISSING PLUGINS WHEN SHARING .AEP):
  [Physics Tab]  Elastic Overshoot (4 presets), Gravity Bounce, Auto Squash & Stretch,
                 Handheld Camera Shake, Parent Follow-Through, 1-Click Loop (Cycle/PingPong/Offset),
                 1-Click Easy-Ease Influence Curves (75% / 85% / 90% Expo)
  [Text & Rig]   Smart Auto-Resizing Text Box (sourceRectAtTime), Formatted $/% Number Counter,
                 True Recursive Deep Comp Duplicator (clones all nested sub-comps!), Master Null, Clean Expr
  [Timeline]     5-Mode Smart Layer Stagger, Sequence Layers (with overlap), 9-Point Zero-Jump Anchor Snap
""",
        encoding="utf-8",
    )
    (KINETIC_DIR / "COMMERCIAL_LICENSE.txt").write_text(
        "KineticPulse Pro v2.0 — Commercial Studio License\nCleared for unlimited personal and commercial client work. One-time purchase, zero subscription.\n",
        encoding="utf-8",
    )

    cover_html = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
      *{box-sizing:border-box;margin:0;padding:0}
      body{width:1280px;height:720px;background:radial-gradient(circle at 78% 22%,#172a4f 0%,#080c14 68%);color:#f8fafc;font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;display:grid;grid-template-columns:1.06fr .94fr;padding:50px 58px;gap:38px;align-items:center;overflow:hidden}
      .pill{display:inline-block;padding:8px 16px;border-radius:999px;background:rgba(56,189,248,.16);border:1px solid rgba(56,189,248,.48);color:#7dd3fc;font-weight:800;font-size:13px;letter-spacing:.08em}
      h1{font-size:60px;line-height:1.03;letter-spacing:-.04em;margin:16px 0 14px}
      h1 span{background:linear-gradient(135deg,#38bdf8,#f59e0b);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
      .sub{font-size:19px;color:#94a3b8;line-height:1.45;margin-bottom:24px}
      .chips{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:24px}
      .chip{background:rgba(15,23,42,.85);border:1px solid #24324c;border-radius:11px;padding:11px 14px;font-size:14px;font-weight:700;color:#e2e8f0}
      .chip small{display:block;font-weight:500;font-size:11.5px;color:#94a3b8;margin-top:2px}
      .price-bar{display:flex;align-items:center;gap:14px;font-size:15px;color:#cbd5e1;font-weight:700}
      .ae-badge{width:42px;height:42px;border-radius:10px;background:#00005b;border:2px solid #9999ff;color:#9999ff;display:grid;place-items:center;font-weight:900;font-size:19px}
      .price-pill{background:linear-gradient(135deg,#f59e0b,#fbbf24);color:#090d16;padding:7px 14px;border-radius:8px;font-weight:900;font-size:16px}
      .panel-mock{background:#151a25;border:1px solid #334155;border-radius:18px;padding:22px;box-shadow:0 30px 70px rgba(0,0,0,.68)}
      .pm-top{display:flex;justify-content:space-between;align-items:center;padding-bottom:12px;border-bottom:1px solid #273248;margin-bottom:14px;font-size:12.5px;font-weight:800;color:#7dd3fc;letter-spacing:.06em}
      .pm-tabs{display:flex;gap:6px;margin-bottom:12px}
      .pm-tab{flex:1;padding:7px;border-radius:7px;text-align:center;font-size:12px;font-weight:800;background:#1e293b;color:#94a3b8}
      .pm-tab.on{background:#0284c7;color:#fff}
      .pm-sec{background:#0e121b;border:1px solid #253047;border-radius:11px;padding:12px;margin-bottom:11px}
      .pm-sec h4{font-size:11px;color:#94a3b8;text-transform:uppercase;letter-spacing:.06em;margin-bottom:8px}
      .pm-row{display:flex;gap:8px;margin-bottom:8px}
      .pm-row:last-child{margin-bottom:0}
      .pm-btn{flex:1;padding:9px;border-radius:7px;text-align:center;font-size:12px;font-weight:800;background:#1e293b;color:#f8fafc;border:1px solid #334155}
      .pm-btn.acc{background:linear-gradient(135deg,#0284c7,#0ea5e9);border-color:transparent}
      .pm-btn.amb{background:linear-gradient(135deg,#d97706,#f59e0b);color:#090d16;border-color:transparent}
      .pm-btn.ok{background:linear-gradient(135deg,#059669,#10b981);color:#090d16;border-color:transparent}
    </style></head><body>
      <div>
        <span class="pill">14-IN-1 AFTER EFFECTS SCRIPTUI SUITE • V2.0</span>
        <h1>Kinetic<span>Pulse</span> Pro</h1>
        <p class="sub">Elastic Physics, Auto Squash, Handheld Shake, Auto-Resizing Text Boxes, Easy-Ease Curves &amp; Deep Comp Duplicator — 100% Native.</p>
        <div class="chips">
          <div class="chip">⚡ 14 Everyday Tools<small>Physics, Text Rigs, Ease &amp; Deep Clone</small></div>
          <div class="chip">📦 Auto Text Box + Counter<small>Dynamic sourceRectAtTime() padding</small></div>
          <div class="chip">🌊 1-Click Easy-Ease Curves<small>Smooth 75% / Snappy 85% / Expo 90%</small></div>
          <div class="chip">🔒 Zero Missing Plugins<small>Pure native AE ES3 expressions</small></div>
        </div>
        <div class="price-bar"><span class="ae-badge">Ae</span><span class="price-pill">$9+ LAUNCH</span><span>Win &amp; Mac • CC 2019–2026 • Commercial License</span></div>
      </div>
      <div class="panel-mock">
        <div class="pm-top"><span>KINETICPULSE PRO v2.0</span><span>● 14 NATIVE TOOLS</span></div>
        <div class="pm-tabs"><div class="pm-tab on">Physics</div><div class="pm-tab">Text &amp; Rig</div><div class="pm-tab">Timeline</div></div>
        <div class="pm-sec">
          <h4>Motion Physics &amp; Camera</h4>
          <div class="pm-row"><div class="pm-btn acc">Elastic Overshoot</div><div class="pm-btn amb">Gravity Bounce</div></div>
          <div class="pm-row"><div class="pm-btn">Auto Squash</div><div class="pm-btn">Handheld Shake</div></div>
          <div class="pm-row"><div class="pm-btn">Follow-Through</div><div class="pm-btn">1-Click Loop</div></div>
        </div>
        <div class="pm-sec">
          <h4>1-Click Easy-Ease Curves (Mini-Flow)</h4>
          <div class="pm-row"><div class="pm-btn ok">Smooth 75%</div><div class="pm-btn ok">Expo Out 90%</div><div class="pm-btn ok">Snappy 85%</div></div>
        </div>
        <div class="pm-sec" style="margin-bottom:0">
          <h4>Text Rigs &amp; Deep Pre-Comp Clone</h4>
          <div class="pm-row"><div class="pm-btn">+ Auto Text Box</div><div class="pm-btn">$ Counter</div></div>
          <div class="pm-row"><div class="pm-btn acc">True Deep Comp Duplicate (Nested)</div></div>
        </div>
      </div>
    </body></html>"""
    _render_html_to_png(cover_html, KINETIC_DIR / "GUMROAD_COVER_1280x720.png")

    (KINETIC_DIR / "GUMROAD_SALES_PAGE_COPY.txt").write_text(
        """PRODUCT TITLE: KineticPulse Pro v2.0 — 14-in-1 After Effects Native Physics, Curves & Workflow Panel
RECOMMENDED GUMROAD PRICE: $9+ USD (Name a fair price • Launch pricing vs. $29 standard — undercuts $15-$45 rivals while packing 14 daily tools!)
SUMMARY: 14 essential After Effects workflow & motion physics tools in one compact 3-tab dockable ScriptUI panel — 100% native expressions with ZERO missing-plugin errors when sharing .aep files:
  1. Elastic Overshoot (4 presets + live sliders)
  2. Gravity Floor Bounce
  3. Velocity Auto Squash & Stretch
  4. Parent Follow-Through Inertia Delay
  5. Organic Handheld Camera Shake
  6. 1-Click Loop Engine (Cycle / PingPong / Offset / Continue)
  7. 1-Click Easy-Ease Curves (Smooth 75%, Expo Out 90%, Snappy 85%)
  8. Smart Auto-Resizing Text Box (sourceRectAtTime padding & roundness)
  9. Animated Currency/Number Counter Rig
  10. True Recursive Deep Comp Duplicator
  11. 5-Mode Smart Layer Stagger
  12. Sequence Layers Back-to-Back
  13. 9-Point Zero-Jump Anchor Snap
  14. Master Control Null + Safe Cleaner
""",
        encoding="utf-8",
    )

    zip_path = KINETIC_DIR / "KineticPulse_Pro_v2.0_AE_ScriptUI.zip"
    # Remove v1 zip if present
    (KINETIC_DIR / "KineticPulse_Pro_v1.0_AE_ScriptUI.zip").unlink(missing_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn in ("KineticPulse_Pro.jsx", "KineticPulse_Demo_Before_After.mp4", "Read Me.txt", "COMMERCIAL_LICENSE.txt"):
            zf.write(KINETIC_DIR / fn, arcname=fn)

    return {"pack_dir": str(KINETIC_DIR), "zip_path": str(zip_path), "zip_mb": round(zip_path.stat().st_size / (1024.0 * 1024.0), 2), "price_usd": 9.0}


# =============================================================================
# 2. CineCraft Master Pack v2.0 ($12+) — Multi-Scene 4-Shot 35mm Cinema Grading Reel!
# =============================================================================
def build_cinecraft_demos_and_zip() -> dict[str, Any]:
    luts_root = CINECRAFT_DIR / "01_40_Calibrated_3D_LUTs_33pt"
    if not luts_root.is_dir():
        build_cinecraft_pack()

    stills = _load_cinema_stills()
    assert len(stills) >= 1, "Need at least 1 cinema still"
    tmp_dir = Path(tempfile.mkdtemp(prefix="cinecraft_v2_"))
    try:
        # Prepare all 4 raw 1600x900 stills (for smooth Ken Burns zoom!) & grade key LUT pairs via REAL FFmpeg lut3d!
        raw_high: dict[str, Path] = {}
        for lbl, p in stills:
            out_p = tmp_dir / f"raw_{lbl.replace(' ','_')}.png"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(p), "-vf", "scale=1536:864:force_original_aspect_ratio=increase,crop=1536:864", "-frames:v", "1", str(out_p)], check=True)
            raw_high[lbl] = out_p

        # Verify ALL 40 .cube LUTs through FFmpeg lut3d + build 20-LUT visual highlight sheet (4x5 across all 4 scenes!)
        sheet_cards: list[str] = []
        still_keys = list(raw_high.keys())
        graded_showcase: list[tuple[str, str, Path, Path]] = []
        for idx, prof in enumerate(LUT_PROFILES):
            cube = luts_root / prof["folder"] / f"{prof['id']}.cube"
            scene_lbl = still_keys[idx % len(still_keys)]
            out_p = tmp_dir / f"g_{prof['id']}.png"
            _apply_lut_ffmpeg_img(raw_high[scene_lbl], cube, out_p, w=640, h=360)
            if idx < 20:
                sheet_cards.append(f'<div class="cell"><img src="{_img_data_uri(out_p)}"><span>{prof["id"].replace("_"," ")}</span></div>')

        sheet_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
          *{{box-sizing:border-box;margin:0;padding:0}}
          body{{width:1600px;height:900px;background:#080b11;color:#f8fafc;font-family:Inter,system-ui,sans-serif;padding:24px 28px}}
          h2{{font-size:23px;margin-bottom:14px;display:flex;justify-content:space-between;align-items:center}}
          h2 span{{font-size:14px;color:#fbbf24;font-weight:800}}
          .grid{{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}}
          .cell{{background:#121722;border:1px solid #263146;border-radius:10px;overflow:hidden}}
          .cell img{{width:100%;aspect-ratio:16/9;object-fit:cover;display:block}}
          .cell span{{display:block;padding:6px 8px;font-size:11px;font-weight:700;color:#cbd5e1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
        </style></head><body>
          <h2>CineCraft Master Pack v2.0 — 40 Calibrated 33-pt .CUBE LUTs (20-Look Preview Across 4 Cinema Scenes) <span>Verified via FFmpeg lut3d • $12+ Launch</span></h2>
          <div class="grid">{"".join(sheet_cards)}</div>
        </body></html>"""
        _render_html_to_png(sheet_html, CINECRAFT_DIR / "GALLERY_01_20_LUT_MULTI_SCENE_SHEET.png", width=1600, height=900)
        (CINECRAFT_DIR / "GALLERY_01_ALL_18_LUTS_CONTACT_SHEET.png").unlink(missing_ok=True)

        # High-res 1536x864 pairs for our 26-second 4-scene Cinema Grading Reel!
        reel_pairs = [
            ("TWILIGHT OVERLOOK", "01_Film_Stock_Emulation", "01_Kodak_2383_Warm_Print", "KODAK 2383 WARM PRINT"),
            ("TOKYO NEON RAIN", "02_Night_Neon_&_Tungsten", "11_CineStill_800T_Tungsten_Night", "CINESTILL 800T TUNGSTEN"),
            ("COASTAL GOLDEN HOUR", "02_Night_Neon_&_Tungsten", "14_Teal_Amber_Blockbuster", "TEAL & AMBER CINEMA"),
            ("ARTISAN CAFE", "04_Moody_Documentary_&_Travel", "28_Warm_Espresso_Cafe_Vlog", "WARM ESPRESSO FILM"),
            ("TWILIGHT OVERLOOK", "05_Monochrome_&_Log_Conversion", "35_Editorial_Silver_Noir_BW", "EDITORIAL SILVER NOIR"),
            ("TOKYO NEON RAIN", "02_Night_Neon_&_Tungsten", "12_Tokyo_Neon_Cyber_Rain", "TOKYO NEON CYBER"),
        ]
        reel_imgs: list[tuple[str, str, np.ndarray, np.ndarray]] = []
        cover_before: Path | None = None
        cover_after: Path | None = None
        for s_lbl, fld, lid, nice_lbl in reel_pairs:
            if s_lbl not in raw_high:
                s_lbl = still_keys[0]
            out_hi = tmp_dir / f"hi_{lid}.png"
            _apply_lut_ffmpeg_img(raw_high[s_lbl], luts_root / fld / f"{lid}.cube", out_hi, w=1536, h=864)
            reel_imgs.append((s_lbl, nice_lbl, cv2.imread(str(raw_high[s_lbl])), cv2.imread(str(out_hi))))
            if cover_before is None:
                cover_before, cover_after = raw_high[s_lbl], out_hi

        # Build Commercial 1280x720 Gumroad Cover showing Split Before/After + 76-Asset Value Stack + $12+ Badge
        cover_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
          *{{box-sizing:border-box;margin:0;padding:0}}
          body{{width:1280px;height:720px;background:#090b10;color:#fff;font-family:Inter,system-ui,sans-serif;position:relative;overflow:hidden}}
          .split{{position:absolute;inset:0;display:grid;grid-template-columns:1fr 1fr}}
          .half img{{width:100%;height:100%;object-fit:cover;display:block}}
          .line{{position:absolute;top:0;bottom:0;left:50%;width:3px;background:#f59e0b;box-shadow:0 0 24px rgba(245,158,11,.95)}}
          .scrim{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(9,11,16,.68) 0%,rgba(9,11,16,.08) 40%,rgba(9,11,16,.92) 100%)}}
          .tag{{position:absolute;top:24px;padding:7px 14px;border-radius:8px;font-size:13px;font-weight:800;letter-spacing:.08em}}
          .tag-l{{left:28px;background:rgba(15,23,42,.85);border:1px solid #475569;color:#cbd5e1}}
          .tag-r{{right:28px;background:rgba(245,158,11,.95);color:#090b10}}
          .bottom{{position:absolute;left:42px;right:42px;bottom:32px;display:flex;justify-content:space-between;align-items:flex-end;gap:20px}}
          h1{{font-size:48px;line-height:1.04;letter-spacing:-.035em;margin:10px 0 8px}}
          .pill{{display:inline-block;padding:6px 14px;border-radius:999px;background:rgba(245,158,11,.22);border:1px solid #f59e0b;color:#fde68a;font-size:12px;font-weight:800;letter-spacing:.08em}}
          .meta{{font-size:17px;color:#e2e8f0}}
          .stats{{display:flex;gap:10px}}
          .st{{background:rgba(15,23,42,.88);border:1px solid #334155;border-radius:12px;padding:11px 14px;text-align:center;min-width:108px}}
          .st strong{{display:block;font-size:25px;color:#fbbf24}}.st span{{font-size:11px;color:#cbd5e1;font-weight:700}}
        </style></head><body>
          <div class="split"><div class="half"><img src="{_img_data_uri(cover_before)}"></div><div class="half"><img src="{_img_data_uri(cover_after)}"></div></div>
          <div class="scrim"></div><div class="line"></div>
          <div class="tag tag-l">BEFORE • NEUTRAL REC.709</div>
          <div class="tag tag-r">AFTER • KODAK 2383 WARM .CUBE</div>
          <div class="bottom">
            <div>
              <span class="pill">76 NATIVE STUDIO ASSETS • $12+ LAUNCH • RESOLVE / PREMIERE / CAPCUT</span>
              <h1>CineCraft Master Pack v2.0</h1>
              <div class="meta">40 Calibrated .CUBE LUTs + 10 .DRFX Macros + 14 1080p24 Overlays + 12 4K Film Frames</div>
            </div>
            <div class="stats">
              <div class="st"><strong>40</strong><span>.CUBE LUTs</span></div>
              <div class="st"><strong>10</strong><span>.DRFX Macros</span></div>
              <div class="st"><strong>14</strong><span>MP4 Overlays</span></div>
              <div class="st"><strong>12</strong><span>4K Frames</span></div>
            </div>
          </div>
        </body></html>"""
        _render_html_to_png(cover_html, CINECRAFT_DIR / "GUMROAD_COVER_1280x720.png")

        # Load real Optical Film Burn & 35mm Sprocket Frame for authentic trailer transitions + finale!
        burn_cap = cv2.VideoCapture(str(CINECRAFT_DIR / "03_14_Optical_Overlays_1080p24_MP4" / "05_Crimson_FilmBurn_Cut_Screen_1080p24.mp4"))
        burn_frames = []
        while True:
            ok, bf = burn_cap.read()
            if not ok: break
            burn_frames.append(cv2.resize(bf, (1280, 720)))
        burn_cap.release()

        leak_cap = cv2.VideoCapture(str(CINECRAFT_DIR / "03_14_Optical_Overlays_1080p24_MP4" / "04_Warm_Amber_LightLeak_Sweep_Screen_1080p24.mp4"))
        leak_frames = []
        while True:
            ok, lf = leak_cap.read()
            if not ok: break
            leak_frames.append(cv2.resize(lf, (1280, 720)))
        leak_cap.release()

        frame35_bgra = cv2.resize(cv2.imread(str(CINECRAFT_DIR / "04_12_Vintage_Film_Frames_4K_PNG" / "01_35mm_Sprocket_Film_Frame_4K.png"), cv2.IMREAD_UNCHANGED), (1280, 720))
        frame35_rgb = cv2.cvtColor(frame35_bgra[..., :3], cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        frame35_a = (frame35_bgra[..., 3:4].astype(np.float32)) / 255.0

        fps = 24
        seg_sec = 3.2
        total_sec = seg_sec * len(reel_imgs) + 4.8  # 6 scenes + 35mm Overlay Finale & CTA
        total_frames = int(total_sec * fps)

        # Atmospheric multi-layered sound design
        mix = np.zeros((int(total_sec * SR), 2), dtype=np.float64)
        drone = _read_wav_24(FOLEYCRAFT_DIR / "06_Analog_Ambience_&_Room_Tones" / "FC_Amb_WarmDrone_10.wav") * 0.28
        for pos in range(0, len(mix), len(drone)):
            end = min(len(mix), pos + len(drone))
            mix[pos:end] += drone[: end - pos]
        for k in range(len(reel_imgs)):
            _mix_cue(mix, k * seg_sec, FOLEYCRAFT_DIR / "05_Camera_Film_&_Foley" / "FC_Foley_DSLR_Shutter_01.wav", 0.55)
            if k > 0:
                _mix_cue(mix, k * seg_sec - 0.18, FOLEYCRAFT_DIR / "01_Whooshes_&_Transitions" / "FC_Whoosh_SmoothAir_09.wav", 0.50)
        _mix_cue(mix, len(reel_imgs) * seg_sec, FOLEYCRAFT_DIR / "08_Braams_SubDrops_&_Reverse" / "FC_Trailer_SubDrop808_11.wav", 0.65)
        tmp_wav = tmp_dir / "reel_audio.wav"
        _write_wav_16(tmp_wav, mix)

        demo_mp4 = CINECRAFT_DIR / "CineCraft_Before_After_Demo.mp4"
        f_title = _font(28, True)
        f_badge = _font(16, True)
        f_cta = _font(54, True)
        f_sub = _font(22, False)

        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-s", "1280x720", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
            "-i", str(tmp_wav),
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(demo_mp4),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        try:
            f_per_seg = int(seg_sec * fps)
            main_end = f_per_seg * len(reel_imgs)
            for idx in range(total_frames):
                if idx < main_end:
                    seg = idx // f_per_seg
                    lf = idx % f_per_seg
                    u = lf / max(1, f_per_seg - 1)
                    s_lbl, nice_lbl, raw_bgr, grd_bgr = reel_imgs[seg]
                    # Smooth Ken Burns dolly-in on BOTH raw & graded identically!
                    kb_raw = _ken_burns_bgr(raw_bgr, u, zoom_start=1.02, zoom_end=1.11, pan_x=0.04 if seg % 2 == 0 else -0.04)
                    kb_grd = _ken_burns_bgr(grd_bgr, u, zoom_start=1.02, zoom_end=1.11, pan_x=0.04 if seg % 2 == 0 else -0.04)
                    # Sweeping split wipe
                    wipe_x = int(1280 * (0.14 + 0.74 * (0.5 - 0.5 * math.cos(u * math.pi * 1.15))))
                    comp = kb_raw.copy()
                    comp[:, wipe_x:] = kb_grd[:, wipe_x:]
                    # Real Optical Film Burn cut transition on first/last 10 frames!
                    if lf < 10 and burn_frames:
                        bf = burn_frames[(lf * 3) % len(burn_frames)].astype(np.float32) / 255.0
                        w_b = (1.0 - lf / 10.0) * 0.9
                        c_f = comp.astype(np.float32) / 255.0
                        comp = np.clip((1.0 - (1.0 - c_f) * (1.0 - bf * w_b)) * 255.0, 0, 255).astype(np.uint8)

                    rgb_img = Image.fromarray(cv2.cvtColor(comp, cv2.COLOR_BGR2RGB))
                    dr = ImageDraw.Draw(rgb_img, "RGBA")
                    dr.line([(wipe_x, 0), (wipe_x, 720)], fill=(251, 191, 36, 235), width=3)
                    dr.rounded_rectangle([26, 26, 224, 62], radius=8, fill=(10, 14, 22, 215), outline=(148, 163, 184, 160), width=1)
                    dr.text((125, 44), "RAW REC.709", font=f_badge, fill=(226, 232, 240), anchor="mm")
                    dr.rounded_rectangle([880, 26, 1254, 62], radius=8, fill=(245, 158, 11, 235))
                    dr.text((1067, 44), f"LUT: {nice_lbl}", font=f_badge, fill=(9, 13, 22), anchor="mm")
                    dr.rectangle([0, 668, 1280, 720], fill=(8, 11, 17, 210))
                    dr.text((30, 694), f"SCENE 0{seg+1}/06  •  {s_lbl}  •  CineCraft Master Pack v2.0 (76 Native Assets)", font=f_badge, fill=(203, 213, 225), anchor="lm")
                else:
                    # Finale: 4K 35mm Sprocket Frame + Warm Light Leak Screen Blend + Commercial CTA!
                    lf = idx - main_end
                    u = lf / max(1, total_frames - main_end - 1)
                    kb_fin = _ken_burns_bgr(reel_imgs[2][3], u, zoom_start=1.04, zoom_end=1.14)
                    rgb_f = cv2.cvtColor(kb_fin, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
                    if leak_frames:
                        lk = cv2.cvtColor(leak_frames[lf % len(leak_frames)], cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
                        rgb_f = 1.0 - (1.0 - rgb_f) * (1.0 - lk * 0.72)
                    # Alpha composite real 4K 35mm Sprocket Film Frame!
                    rgb_f = rgb_f * (1.0 - frame35_a) + frame35_rgb * frame35_a
                    rgb_img = Image.fromarray(np.clip(rgb_f * 255.0, 0, 255).astype(np.uint8))
                    dr = ImageDraw.Draw(rgb_img, "RGBA")
                    if u > 0.38:
                        dr.rectangle([0, 0, 1280, 720], fill=(8, 11, 17, 175))
                        dr.text((640, 275), "CineCraft Master Pack v2.0", font=f_cta, fill=(255, 255, 255), anchor="mm")
                        dr.text((640, 345), "40 .CUBE LUTs  •  10 .DRFX Macros  •  14 Overlays  •  12 4K Film Frames", font=f_sub, fill=(251, 191, 36), anchor="mm")
                        dr.rounded_rectangle([400, 405, 880, 472], radius=14, fill=(245, 158, 11, 245))
                        dr.text((640, 439), "76 STUDIO ASSETS  •  $12+ USD", font=f_title, fill=(9, 13, 22), anchor="mm")
                    else:
                        dr.rounded_rectangle([320, 626, 960, 666], radius=10, fill=(245, 158, 11, 235))
                        dr.text((640, 646), "+ 4K 35MM SPROCKET FRAMES & OPTICAL LIGHT LEAKS INCLUDED", font=f_badge, fill=(9, 13, 22), anchor="mm")

                proc.stdin.write(np.asarray(rgb_img, dtype=np.uint8).tobytes())
        finally:
            proc.stdin.close()
            proc.wait()
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    (CINECRAFT_DIR / "GUMROAD_SALES_PAGE_COPY.txt").write_text(
        """PRODUCT TITLE: CineCraft Film & Resolve Master Pack v2.0 — 40 .CUBE LUTs + 10 .DRFX Macros + 14 Overlays + 12 4K Film Frames
RECOMMENDED GUMROAD PRICE: $12+ USD (Name a fair price • Launch pricing — 76 native assets beating $29.99 single-category packs!)
WHAT'S INSIDE:
  - 40 Calibrated 33-point .CUBE 3D LUTs in 5 folders (DaVinci Resolve, Premiere Pro, CapCut, FCPX)
  - 10 Native DaVinci Resolve Edit Page Macros (.drfx 1-click installer: Film Halation, Pro-Mist Bloom, 9:16 BlurFill, 3 KeyframeStretcher Titles, Whip-Zoom & FlashBurn Transitions)
  - 14 Procedural 1080p24 Optical Overlays (.mp4: 16mm/35mm/Super8 Grain, Light Leaks, Anamorphic Flares, CRT, Dust, Bokeh, HUD)
  - 12 True 4K (3840x2160) Transparent .PNG Vintage Film Sprocket, Super8, Polaroid & Cinema Matte Frames
  - Multi-Scene Before/After Demo Reel + Read Me + Commercial Royalty-Free License
""",
        encoding="utf-8",
    )

    zip_path = CINECRAFT_DIR / "CineCraft_Master_Pack_v2.0.zip"
    (CINECRAFT_DIR / "CineCraft_Film_Resolve_Pack_v1.0.zip").unlink(missing_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for sub in ("01_40_Calibrated_3D_LUTs_33pt", "02_DaVinci_Resolve_10_DRFX_Macros", "03_14_Optical_Overlays_1080p24_MP4", "04_12_Vintage_Film_Frames_4K_PNG"):
            for f in sorted((CINECRAFT_DIR / sub).rglob("*")):
                if f.is_file():
                    zf.write(f, arcname=f.relative_to(CINECRAFT_DIR).as_posix())
        for fn in ("CineCraft_Before_After_Demo.mp4", "Read Me.txt", "COMMERCIAL_LICENSE.txt"):
            zf.write(CINECRAFT_DIR / fn, arcname=fn)

    return {"pack_dir": str(CINECRAFT_DIR), "zip_path": str(zip_path), "zip_mb": round(zip_path.stat().st_size / (1024.0 * 1024.0), 2), "price_usd": 12.0}


# =============================================================================
# 3. FoleyCraft Studio SFX v2.0 ($9+) — High-Converting "SILENT vs. WITH SFX" Trailer!
# =============================================================================
def build_foleycraft_demos_and_zip() -> dict[str, Any]:
    if not (FOLEYCRAFT_DIR / "07_Glitch_Data_&_Tech_FX").is_dir():
        build_foleycraft_pack()

    stills = _load_cinema_stills()
    loaded_bgr = [cv2.resize(cv2.imread(str(p)), (1536, 864)) for _, p in stills]
    while len(loaded_bgr) < 4:
        loaded_bgr.append(loaded_bgr[0])

    # Timeline structure (26 seconds @ 30fps):
    #   0.0 - 6.4s:  PART 1 — "WITHOUT SFX" (4 fast-cut cinema shots, DEAD SILENT!)
    #   6.4 - 8.4s:  REVEAL — Riser + Braam ("NOW ADD FOLEYCRAFT • 256 STUDIO 24-BIT WAVs")
    #   8.4 - 22.4s: PART 2 — "WITH FOLEYCRAFT SFX" (Exact 4 cinema shots + Kinetic UI/Flash/Glitch synced to 14 real WAVs!)
    #  22.4 - 26.0s: OUTRO CTA ("256 BROADCAST 24-BIT WAVs • 8 CLEAN FOLDERS • $9+ LAUNCH")
    fps = 30
    total_sec = 26.0
    total_frames = int(total_sec * fps)
    mix = np.zeros((int(total_sec * SR), 2), dtype=np.float64)

    # Part 1 (0.0 - 6.4s) intentionally SILENT so viewer feels the dramatic night-and-day contrast!
    # Reveal + Part 2 (6.4s -> 26.0s) synced frame-accurately to our real 24-bit WAV library:
    sfx_timeline: list[tuple[float, str, Path, float]] = [
        (6.45, "FC_Riser_FastBuild_1s_01.wav", FOLEYCRAFT_DIR / "03_Risers_&_Tension_Swells" / "FC_Riser_FastBuild_1s_01.wav", 0.72),
        (7.70, "FC_Trailer_CinemaBraam_01.wav", FOLEYCRAFT_DIR / "08_Braams_SubDrops_&_Reverse" / "FC_Trailer_CinemaBraam_01.wav", 0.78),
        (8.40, "FC_Impact_SubBoom_01.wav", FOLEYCRAFT_DIR / "02_Cinematic_Impacts_&_Hits" / "FC_Impact_SubBoom_01.wav", 0.85),
        (8.45, "FC_Amb_WarmDrone_10.wav", FOLEYCRAFT_DIR / "06_Analog_Ambience_&_Room_Tones" / "FC_Amb_WarmDrone_10.wav", 0.24),
        (10.00, "FC_Whoosh_FastWhip_01.wav", FOLEYCRAFT_DIR / "01_Whooshes_&_Transitions" / "FC_Whoosh_FastWhip_01.wav", 0.85),
        (10.35, "FC_Foley_DSLR_Shutter_01.wav", FOLEYCRAFT_DIR / "05_Camera_Film_&_Foley" / "FC_Foley_DSLR_Shutter_01.wav", 0.90),
        (11.65, "FC_Glitch_StutterCut_01.wav", FOLEYCRAFT_DIR / "07_Glitch_Data_&_Tech_FX" / "FC_Glitch_StutterCut_01.wav", 0.82),
        (12.20, "FC_Whoosh_DeepBassPass_17.wav", FOLEYCRAFT_DIR / "01_Whooshes_&_Transitions" / "FC_Whoosh_DeepBassPass_17.wav", 0.85),
        (13.40, "FC_UI_PopIn_01.wav", FOLEYCRAFT_DIR / "04_UI_Pops_Clicks_&_Text" / "FC_UI_PopIn_01.wav", 0.88),
        (13.85, "FC_UI_ChimeDouble_15.wav", FOLEYCRAFT_DIR / "04_UI_Pops_Clicks_&_Text" / "FC_UI_ChimeDouble_15.wav", 0.82),
        (15.20, "FC_Foley_Film_Advance_07.wav", FOLEYCRAFT_DIR / "05_Camera_Film_&_Foley" / "FC_Foley_Film_Advance_07.wav", 0.85),
        (16.10, "FC_Riser_BrightShimmer_23.wav", FOLEYCRAFT_DIR / "03_Risers_&_Tension_Swells" / "FC_Riser_BrightShimmer_23.wav", 0.72),
        (18.30, "FC_Impact_TrailerSlam_17.wav", FOLEYCRAFT_DIR / "02_Cinematic_Impacts_&_Hits" / "FC_Impact_TrailerSlam_17.wav", 0.90),
        (19.60, "FC_Foley_Tape_Stop_23.wav", FOLEYCRAFT_DIR / "05_Camera_Film_&_Foley" / "FC_Foley_Tape_Stop_23.wav", 0.80),
        (20.60, "FC_Glitch_DataTelemetry_11.wav", FOLEYCRAFT_DIR / "07_Glitch_Data_&_Tech_FX" / "FC_Glitch_DataTelemetry_11.wav", 0.78),
        (22.35, "FC_Trailer_SubDrop808_11.wav", FOLEYCRAFT_DIR / "08_Braams_SubDrops_&_Reverse" / "FC_Trailer_SubDrop808_11.wav", 0.82),
    ]
    for ts, _lbl, wp, gain in sfx_timeline:
        _mix_cue(mix, ts, wp, gain)

    demo_mp4 = FOLEYCRAFT_DIR / "FoleyCraft_Audio_Showcase_Demo.mp4"
    tmp_wav = demo_mp4.with_suffix(".tmp.wav")
    _write_wav_16(tmp_wav, mix)

    f_xl = _font(58, True)
    f_lg = _font(36, True)
    f_md = _font(22, True)
    f_sm = _font(16, True)
    mono = np.mean(mix, axis=1)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", "1280x720", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-i", str(tmp_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(demo_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for f in range(total_frames):
            t = f / fps
            if t < 6.4:
                # PART 1: SILENT EDIT
                seg = min(3, int(t // 1.6))
                u = (t - seg * 1.6) / 1.6
                kb = _ken_burns_bgr(loaded_bgr[seg], u, zoom_start=1.02, zoom_end=1.10)
                rgb = Image.fromarray(cv2.cvtColor(kb, cv2.COLOR_BGR2RGB))
                dr = ImageDraw.Draw(rgb, "RGBA")
                dr.rectangle([0, 0, 1280, 96], fill=(9, 11, 16, 190))
                dr.rounded_rectangle([32, 24, 340, 68], radius=10, fill=(244, 63, 94, 230))
                dr.text((186, 46), "WITHOUT SFX  •  SILENT", font=f_md, fill=(255, 255, 255), anchor="mm")
                dr.text((370, 46), "Watch how lifeless even great 35mm footage feels with zero sound design...", font=f_sm, fill=(203, 213, 225), anchor="lm")
            elif t < 8.4:
                # IMPACT REVEAL
                rgb = Image.new("RGB", (1280, 720), (8, 12, 18))
                dr = ImageDraw.Draw(rgb, "RGBA")
                if t < 7.7:
                    dr.text((640, 320), "NOW TURN SOUND ON...", font=f_xl, fill=(251, 191, 36), anchor="mm")
                    dr.text((640, 395), "EXACT SAME FOOTAGE + FOLEYCRAFT STUDIO SFX", font=f_md, fill=(148, 163, 184), anchor="mm")
                else:
                    dr.text((640, 315), "WITH FOLEYCRAFT V2.0", font=_font(68, True), fill=(110, 231, 183), anchor="mm")
                    dr.text((640, 395), "256 Broadcast 24-bit / 48kHz Stereo WAVs", font=f_lg, fill=(255, 255, 255), anchor="mm")
            elif t < 22.4:
                # PART 2: EXACT SAME MONTAGE + SOUND DESIGN + FLASH/POP/GLITCH VISUALS + LIVE SPECTRUM!
                tl = t - 8.4
                seg = int(tl // 3.5) % 4
                u = (tl % 3.5) / 3.5
                kb = _ken_burns_bgr(loaded_bgr[seg], u, zoom_start=1.04, zoom_end=1.18, pan_x=0.05 if seg % 2 == 0 else -0.05)
                # Camera flash white pop on shutter hit (t ~ 10.35) & glitch RGB split on stutter (t ~ 11.65)!
                if 10.32 <= t <= 10.48:
                    alpha_f = 1.0 - abs(t - 10.38) / 0.12
                    kb = np.clip(kb.astype(np.float32) + max(0.0, alpha_f) * 195.0, 0, 255).astype(np.uint8)
                elif 11.65 <= t <= 12.05:
                    shift = 14 if int(t * 30) % 2 == 0 else -12
                    kb[..., 2] = np.roll(kb[..., 2], shift, axis=1)
                    kb[..., 0] = np.roll(kb[..., 0], -shift, axis=1)

                rgb = Image.fromarray(cv2.cvtColor(kb, cv2.COLOR_BGR2RGB))
                dr = ImageDraw.Draw(rgb, "RGBA")
                dr.rectangle([0, 0, 1280, 86], fill=(8, 12, 18, 185))
                dr.rounded_rectangle([32, 20, 370, 64], radius=10, fill=(16, 185, 129, 240))
                dr.text((201, 42), "WITH FOLEYCRAFT SFX  •  LIVE", font=f_md, fill=(8, 12, 18), anchor="mm")

                # Show exact WAV filename triggering right now!
                active_lbl = "FC_Amb_WarmDrone_10.wav"
                for ts, lbl, _, _ in sfx_timeline:
                    if ts - 0.05 <= t <= ts + 1.35:
                        active_lbl = lbl
                dr.rounded_rectangle([820, 20, 1248, 64], radius=10, fill=(15, 23, 42, 230), outline=(251, 191, 36, 220), width=2)
                # Crisp vector play triangle (zero missing-glyph boxes in Segoe UI!)
                dr.polygon([(844, 34), (844, 50), (858, 42)], fill=(253, 224, 71, 255))
                dr.text((870, 42), f"PLAYING: {active_lbl}", font=f_sm, fill=(253, 224, 71), anchor="lm")

                # Pop-in UI notification overlay during UI SFX cue (13.4 - 15.0s)
                if 13.4 <= t <= 15.1:
                    dt = t - 13.4
                    sc = min(1.0, dt / 0.16)
                    cy = int(535 - (1.0 - sc) * -40)
                    dr.rounded_rectangle([400, cy - 38, 880, cy + 38], radius=18, fill=(15, 23, 42, 240), outline=(56, 189, 248, 255), width=2)
                    dr.ellipse([424, cy - 14, 452, cy + 14], fill=(16, 185, 129, 255))
                    dr.line([(431, cy), (436, cy + 6), (446, cy - 6)], fill=(8, 12, 18, 255), width=3)
                    dr.text((466, cy), "256 Royalty-Free 24-bit WAVs Ready", font=f_md, fill=(255, 255, 255), anchor="lm")

                # Sleek live FFT visualizer ribbon at bottom!
                dr.rectangle([0, 622, 1280, 720], fill=(8, 12, 18, 195))
                s_idx = min(len(mono) - 2048, max(0, int(t * SR)))
                sl = mono[s_idx : s_idx + 2048]
                if len(sl) == 2048:
                    spec = np.abs(np.fft.rfft(sl * np.hanning(2048)))
                    bins = np.geomspace(2, len(spec) - 1, 57).astype(int)
                    for b in range(56):
                        mag = float(np.mean(spec[bins[b] : max(bins[b] + 1, bins[b + 1])]))
                        bh = int(min(72, max(4, math.log1p(mag * 5.0) * 16.0)))
                        bx = 44 + b * 21
                        col = (16 + b * 4, 185, 129) if b < 28 else (245, 158 + (56 - b) * 2, 11)
                        dr.rounded_rectangle([bx, 704 - bh, bx + 13, 704], radius=4, fill=(*col, 240))
            else:
                # OUTRO CTA
                rgb = Image.new("RGB", (1280, 720), (8, 12, 18))
                dr = ImageDraw.Draw(rgb, "RGBA")
                dr.text((640, 235), "FoleyCraft Studio SFX v2.0", font=f_xl, fill=(255, 255, 255), anchor="mm")
                dr.text((640, 315), "256 Broadcast 24-bit / 48kHz Stereo WAVs  •  8 Curated Folders", font=f_md, fill=(110, 231, 183), anchor="mm")
                dr.rounded_rectangle([340, 380, 940, 452], radius=16, fill=(16, 185, 129, 245))
                dr.text((640, 416), "LAUNCH PRICE: $9+ USD  •  ROYALTY-FREE", font=_font(24, True), fill=(8, 12, 18), anchor="mm")
                dr.text((640, 505), "Whooshes • Impacts • Risers • UI Pops • Camera/Film Foley • Ambience • Glitch • Braams", font=f_sm, fill=(148, 163, 184), anchor="mm")

            proc.stdin.write(np.asarray(rgb, dtype=np.uint8).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()
        tmp_wav.unlink(missing_ok=True)

    # Render updated 1280x720 Gumroad Cover for 256 WAVs / 8 Folders / $9+ Launch!
    peaks = [float(np.max(np.abs(mix[i : i + max(64, len(mix) // 64)]))) for i in range(int(7.5 * SR), len(mix) - 64, max(64, int((len(mix) - 7.5 * SR) // 64)))][:64]
    bars_svg = "".join(
        f'<rect x="{idx * 10}" y="{85 - int(p * 78)}" width="6" height="{max(6, int(p * 156))}" rx="3" fill="url(#wg)"/>'
        for idx, p in enumerate(peaks)
    )
    cover_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
      *{{box-sizing:border-box;margin:0;padding:0}}
      body{{width:1280px;height:720px;background:radial-gradient(circle at 80% 28%,#132d31 0%,#080b12 68%);color:#f8fafc;font-family:Inter,system-ui,sans-serif;padding:46px 56px;display:flex;flex-direction:column;justify-content:space-between}}
      .top-row{{display:flex;justify-content:space-between;align-items:center}}
      .pill{{display:inline-block;padding:8px 16px;border-radius:999px;background:rgba(16,185,129,.18);border:1px solid rgba(16,185,129,.5);color:#6ee7b7;font-size:13px;font-weight:800;letter-spacing:.08em}}
      .price-pill{{background:linear-gradient(135deg,#f59e0b,#fbbf24);color:#080b12;padding:8px 16px;border-radius:10px;font-size:16px;font-weight:900}}
      h1{{font-size:62px;line-height:1.02;letter-spacing:-.04em;margin:14px 0 10px}}
      h1 span{{background:linear-gradient(135deg,#10b981,#f59e0b);-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
      .sub{{font-size:20px;color:#94a3b8;max-width:900px}}
      .wave-box{{background:rgba(15,23,42,.78);border:1px solid #24354c;border-radius:18px;padding:20px 30px;display:flex;align-items:center;justify-content:space-between;gap:24px}}
      .folders{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}}
      .fd{{background:rgba(15,23,42,.84);border:1px solid #24324c;border-radius:11px;padding:11px 14px}}
      .fd strong{{display:block;font-size:13.5px;color:#fff}}.fd span{{font-size:12px;color:#6ee7b7;font-weight:700}}
    </style></head><body>
      <div>
        <div class="top-row"><span class="pill">24-BIT / 48kHz STEREO WAV • ZERO CONTENT ID • V2.0</span><span class="price-pill">$9+ LAUNCH</span></div>
        <h1>Foley<span>Craft</span> Studio SFX</h1>
        <p class="sub">256 Broadcast-Grade Sound Effects Curated into 8 Fast-Edit Folders for Premiere, DaVinci Resolve, After Effects &amp; CapCut.</p>
      </div>
      <div class="wave-box">
        <svg width="640" height="170" viewBox="0 0 640 170">
          <defs><linearGradient id="wg" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#f59e0b"/><stop offset="100%" stop-color="#10b981"/></linearGradient></defs>
          {bars_svg}
        </svg>
        <div style="text-align:right">
          <div style="font-size:56px;font-weight:900;color:#fff">256</div>
          <div style="font-size:15px;color:#f59e0b;font-weight:800">24-BIT WAV FILES</div>
          <div style="font-size:12.5px;color:#94a3b8;margin-top:4px">Peak -1.0 dBFS • 8 Folders<br>Commercial Client Cleared</div>
        </div>
      </div>
      <div class="folders">
        <div class="fd"><strong>01. Whooshes</strong><span>38 WAVs • Whip &amp; Bass</span></div>
        <div class="fd"><strong>02. Impacts &amp; Hits</strong><span>36 WAVs • Sub &amp; Slams</span></div>
        <div class="fd"><strong>03. Risers &amp; Swells</strong><span>32 WAVs • 1s–4s Builds</span></div>
        <div class="fd"><strong>04. UI Pops &amp; Clicks</strong><span>38 WAVs • Chimes &amp; Keys</span></div>
        <div class="fd"><strong>05. Camera &amp; Foley</strong><span>32 WAVs • DSLR &amp; Tape</span></div>
        <div class="fd"><strong>06. Ambience</strong><span>24 WAVs • Vinyl &amp; Drone</span></div>
        <div class="fd"><strong>07. Glitch &amp; Tech</strong><span>28 WAVs • Stutter &amp; Zap</span></div>
        <div class="fd"><strong>08. Braams &amp; Drops</strong><span>28 WAVs • 808 &amp; Reverse</span></div>
      </div>
    </body></html>"""
    _render_html_to_png(cover_html, FOLEYCRAFT_DIR / "GUMROAD_COVER_1280x720.png")

    (FOLEYCRAFT_DIR / "GUMROAD_SALES_PAGE_COPY.txt").write_text(
        """PRODUCT TITLE: FoleyCraft Studio SFX v2.0 — 256 Broadcast 24-bit 48kHz Stereo WAV Library (8 Curated Folders)
RECOMMENDED GUMROAD PRICE: $9+ USD (Name a fair price • Launch pricing — 3x cheaper than $29.99 rival SFX libraries at $0.035/sound!)
WHAT'S INSIDE:
  - 256 True 24-bit / 48kHz Stereo WAVs across 8 clean editor folders:
    01 Whooshes (38) | 02 Impacts (36) | 03 Risers (32) | 04 UI Pops & Clicks (38)
    05 Camera/Film Foley (32) | 06 Analog Ambience (24) | 07 Glitch & Tech (28) | 08 Braams & 808 Sub-Drops (28)
  - FoleyCraft_Audio_Showcase_Demo.mp4 (Silent vs. With SFX edit proof)
  - Read Me.txt + COMMERCIAL_ROYALTY_FREE_LICENSE.txt (100% cleared for client & YouTube work)
""",
        encoding="utf-8",
    )

    zip_path = FOLEYCRAFT_DIR / "FoleyCraft_Studio_SFX_v2.0_256_WAVs.zip"
    (FOLEYCRAFT_DIR / "FoleyCraft_Studio_SFX_24bit_WAV.zip").unlink(missing_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for sub in sorted(p for p in FOLEYCRAFT_DIR.iterdir() if p.is_dir()):
            for f in sorted(sub.glob("*.wav")):
                zf.write(f, arcname=f"{sub.name}/{f.name}")
        for fn in ("FoleyCraft_Audio_Showcase_Demo.mp4", "Read Me.txt", "COMMERCIAL_ROYALTY_FREE_LICENSE.txt"):
            zf.write(FOLEYCRAFT_DIR / fn, arcname=fn)

    return {"pack_dir": str(FOLEYCRAFT_DIR), "zip_path": str(zip_path), "zip_mb": round(zip_path.stat().st_size / (1024.0 * 1024.0), 2), "price_usd": 9.0}


def build_all_native_flagships() -> dict[str, Any]:
    r1 = build_kineticpulse_pack()
    r2 = build_cinecraft_demos_and_zip()
    r3 = build_foleycraft_demos_and_zip()
    return {"kineticpulse_pro_v2": r1, "cinecraft_master_v2": r2, "foleycraft_sfx_v2": r3}


if __name__ == "__main__":
    print(json.dumps(build_all_native_flagships(), indent=2))
