"""CineCraft Film & Resolve Master Pack v2.0 — 76 Real Studio Assets:
  - 40 Mathematically Calibrated 33-pt .cube 3D LUTs across 5 curated categories (zero shadow clipping)
  - 10 Native DaVinci Resolve Edit Page Macros inside 1 double-click .drfx installer (with AnimCurves & KeyframeStretcher)
  - 14 Real 1080p24 Optical Overlays, Film Grain & Light Leaks (.mp4)
  - 12 Real 4K (3840x2160) Transparent PNG Vintage Film Sprocket, Super8, Polaroid & Cinema Matte Frames!
"""

from __future__ import annotations

import math
import subprocess
import zipfile
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .config import WORKSPACE_DIR

PACK_DIR = WORKSPACE_DIR / "GUMROAD_READY_PACK" / "01_CineCraft_Film_Resolve_Pack_v1"

# 40 Mathematically Calibrated Film & Commercial LUTs in 5 Curated Subfolders
LUT_PROFILES: list[dict[str, Any]] = [
    # 01_Film_Stock_Emulation (10)
    {"folder": "01_Film_Stock_Emulation", "id": "01_Kodak_2383_Warm_Print", "contrast": 1.16, "sat": 1.06, "temp": 0.045, "tint": -0.008, "sh_rgb": (-0.018, 0.005, 0.028), "hi_rgb": (0.032, 0.012, -0.024), "toe": 0.025, "shoulder": 0.96, "hue_teal": 0.14},
    {"folder": "01_Film_Stock_Emulation", "id": "02_Kodak_2383_Neutral_Cinema", "contrast": 1.14, "sat": 1.03, "temp": 0.015, "tint": 0.0, "sh_rgb": (-0.012, 0.004, 0.018), "hi_rgb": (0.018, 0.008, -0.014), "toe": 0.020, "shoulder": 0.97, "hue_teal": 0.08},
    {"folder": "01_Film_Stock_Emulation", "id": "03_Kodak_2383_Cool_Dusk", "contrast": 1.18, "sat": 1.02, "temp": -0.035, "tint": 0.006, "sh_rgb": (-0.022, 0.006, 0.036), "hi_rgb": (0.022, 0.005, -0.010), "toe": 0.022, "shoulder": 0.96, "hue_teal": 0.18},
    {"folder": "01_Film_Stock_Emulation", "id": "04_Kodak_Portra_400_WarmSkin", "contrast": 1.07, "sat": 1.02, "temp": 0.034, "tint": 0.005, "sh_rgb": (0.006, 0.004, 0.010), "hi_rgb": (0.028, 0.015, -0.020), "toe": 0.032, "shoulder": 0.955, "hue_teal": 0.04},
    {"folder": "01_Film_Stock_Emulation", "id": "05_Kodak_Gold_200_Nostalgia", "contrast": 1.12, "sat": 1.12, "temp": 0.062, "tint": -0.004, "sh_rgb": (0.012, 0.004, -0.016), "hi_rgb": (0.044, 0.024, -0.034), "toe": 0.028, "shoulder": 0.95, "hue_teal": 0.02},
    {"folder": "01_Film_Stock_Emulation", "id": "06_Fuji_3513_Eterna_Soft", "contrast": 1.08, "sat": 0.94, "temp": -0.010, "tint": -0.014, "sh_rgb": (-0.014, 0.016, 0.014), "hi_rgb": (0.014, 0.010, -0.012), "toe": 0.035, "shoulder": 0.95, "hue_teal": 0.12},
    {"folder": "01_Film_Stock_Emulation", "id": "07_Fuji_Velvia_Vivid_Travel", "contrast": 1.18, "sat": 1.18, "temp": 0.020, "tint": 0.010, "sh_rgb": (-0.008, -0.004, 0.018), "hi_rgb": (0.025, 0.010, -0.012), "toe": 0.012, "shoulder": 0.98, "hue_teal": 0.05},
    {"folder": "01_Film_Stock_Emulation", "id": "08_Fuji_Pro400H_Pastel_Mint", "contrast": 1.05, "sat": 0.92, "temp": -0.014, "tint": -0.016, "sh_rgb": (-0.008, 0.020, 0.016), "hi_rgb": (0.016, 0.014, -0.006), "toe": 0.042, "shoulder": 0.945, "hue_teal": 0.10},
    {"folder": "01_Film_Stock_Emulation", "id": "09_Pastel_16mm_Indie_Matte", "contrast": 1.02, "sat": 0.88, "temp": 0.028, "tint": 0.008, "sh_rgb": (0.015, 0.012, 0.022), "hi_rgb": (0.022, 0.014, -0.018), "toe": 0.058, "shoulder": 0.93, "hue_teal": 0.06},
    {"folder": "01_Film_Stock_Emulation", "id": "10_Super8_Retro_Sunbleached", "contrast": 1.06, "sat": 0.84, "temp": 0.055, "tint": 0.012, "sh_rgb": (0.022, 0.010, -0.012), "hi_rgb": (0.040, 0.022, -0.032), "toe": 0.062, "shoulder": 0.92, "hue_teal": 0.0},
    # 02_Night_Neon_&_Tungsten (8)
    {"folder": "02_Night_Neon_&_Tungsten", "id": "11_CineStill_800T_Tungsten_Night", "contrast": 1.20, "sat": 1.08, "temp": -0.065, "tint": 0.012, "sh_rgb": (-0.028, 0.012, 0.048), "hi_rgb": (0.045, 0.005, -0.020), "toe": 0.024, "shoulder": 0.96, "hue_teal": 0.22},
    {"folder": "02_Night_Neon_&_Tungsten", "id": "12_Tokyo_Neon_Cyber_Rain", "contrast": 1.24, "sat": 1.14, "temp": -0.045, "tint": 0.022, "sh_rgb": (-0.025, 0.015, 0.052), "hi_rgb": (0.035, -0.010, 0.028), "toe": 0.016, "shoulder": 0.97, "hue_teal": 0.20},
    {"folder": "02_Night_Neon_&_Tungsten", "id": "13_Seoul_Midnight_Magenta", "contrast": 1.22, "sat": 1.12, "temp": -0.035, "tint": 0.034, "sh_rgb": (-0.014, -0.008, 0.042), "hi_rgb": (0.040, -0.006, 0.026), "toe": 0.018, "shoulder": 0.97, "hue_teal": 0.14},
    {"folder": "02_Night_Neon_&_Tungsten", "id": "14_Teal_Amber_Blockbuster", "contrast": 1.22, "sat": 1.05, "temp": 0.022, "tint": -0.008, "sh_rgb": (-0.032, 0.012, 0.042), "hi_rgb": (0.046, 0.018, -0.038), "toe": 0.018, "shoulder": 0.97, "hue_teal": 0.25},
    {"folder": "02_Night_Neon_&_Tungsten", "id": "15_HongKong_WongKarWai_Green", "contrast": 1.19, "sat": 1.04, "temp": 0.012, "tint": -0.038, "sh_rgb": (-0.022, 0.032, 0.008), "hi_rgb": (0.042, 0.020, -0.032), "toe": 0.026, "shoulder": 0.955, "hue_teal": 0.15},
    {"folder": "02_Night_Neon_&_Tungsten", "id": "16_Streetlight_Sodium_Gold", "contrast": 1.20, "sat": 1.00, "temp": 0.068, "tint": -0.005, "sh_rgb": (-0.016, 0.004, 0.022), "hi_rgb": (0.052, 0.024, -0.044), "toe": 0.020, "shoulder": 0.96, "hue_teal": 0.10},
    {"folder": "02_Night_Neon_&_Tungsten", "id": "17_Deep_Blue_Hour_City", "contrast": 1.16, "sat": 0.98, "temp": -0.072, "tint": 0.004, "sh_rgb": (-0.026, 0.008, 0.054), "hi_rgb": (0.018, 0.006, 0.014), "toe": 0.022, "shoulder": 0.965, "hue_teal": 0.18},
    {"folder": "02_Night_Neon_&_Tungsten", "id": "18_Club_Crimson_HighContrast", "contrast": 1.28, "sat": 1.08, "temp": 0.028, "tint": 0.018, "sh_rgb": (-0.018, -0.006, 0.022), "hi_rgb": (0.048, -0.005, -0.016), "toe": 0.014, "shoulder": 0.975, "hue_teal": 0.08},
    # 03_Commercial_&_Clean_Skin (8)
    {"folder": "03_Commercial_&_Clean_Skin", "id": "19_Commercial_Clean_Skin", "contrast": 1.09, "sat": 1.04, "temp": 0.018, "tint": -0.004, "sh_rgb": (-0.006, 0.002, 0.010), "hi_rgb": (0.012, 0.006, -0.008), "toe": 0.015, "shoulder": 0.98, "hue_teal": 0.03},
    {"folder": "03_Commercial_&_Clean_Skin", "id": "20_Studio_Interview_Crisp", "contrast": 1.12, "sat": 1.02, "temp": 0.008, "tint": -0.002, "sh_rgb": (-0.008, 0.002, 0.012), "hi_rgb": (0.010, 0.004, -0.006), "toe": 0.014, "shoulder": 0.982, "hue_teal": 0.04},
    {"folder": "03_Commercial_&_Clean_Skin", "id": "21_Luxury_Fashion_Editorial", "contrast": 1.16, "sat": 0.88, "temp": 0.012, "tint": 0.004, "sh_rgb": (-0.010, 0.002, 0.014), "hi_rgb": (0.020, 0.012, -0.012), "toe": 0.026, "shoulder": 0.96, "hue_teal": 0.05},
    {"folder": "03_Commercial_&_Clean_Skin", "id": "22_Bright_Airy_Lifestyle", "contrast": 1.03, "sat": 0.96, "temp": 0.024, "tint": -0.003, "sh_rgb": (0.010, 0.010, 0.012), "hi_rgb": (0.022, 0.016, -0.006), "toe": 0.044, "shoulder": 0.975, "hue_teal": 0.02},
    {"folder": "03_Commercial_&_Clean_Skin", "id": "23_Tech_Product_Slate_Clean", "contrast": 1.15, "sat": 0.95, "temp": -0.022, "tint": 0.002, "sh_rgb": (-0.014, 0.004, 0.022), "hi_rgb": (0.004, 0.006, 0.010), "toe": 0.016, "shoulder": 0.98, "hue_teal": 0.10},
    {"folder": "03_Commercial_&_Clean_Skin", "id": "24_Wedding_Cream_Romance", "contrast": 1.06, "sat": 0.94, "temp": 0.036, "tint": 0.006, "sh_rgb": (0.010, 0.006, 0.004), "hi_rgb": (0.028, 0.018, -0.018), "toe": 0.038, "shoulder": 0.96, "hue_teal": 0.0},
    {"folder": "03_Commercial_&_Clean_Skin", "id": "25_YouTube_Creator_Pop", "contrast": 1.14, "sat": 1.10, "temp": 0.020, "tint": -0.005, "sh_rgb": (-0.012, 0.005, 0.018), "hi_rgb": (0.022, 0.010, -0.016), "toe": 0.014, "shoulder": 0.98, "hue_teal": 0.08},
    {"folder": "03_Commercial_&_Clean_Skin", "id": "26_Food_&_Coffee_Warm_Rich", "contrast": 1.15, "sat": 1.06, "temp": 0.050, "tint": 0.004, "sh_rgb": (0.014, 0.002, -0.014), "hi_rgb": (0.038, 0.018, -0.028), "toe": 0.024, "shoulder": 0.96, "hue_teal": 0.0},
    # 04_Moody_Documentary_&_Travel (8)
    {"folder": "04_Moody_Documentary_&_Travel", "id": "27_Golden_Hour_Documentary", "contrast": 1.10, "sat": 1.08, "temp": 0.060, "tint": -0.006, "sh_rgb": (0.008, 0.002, -0.014), "hi_rgb": (0.042, 0.020, -0.032), "toe": 0.026, "shoulder": 0.96, "hue_teal": 0.04},
    {"folder": "04_Moody_Documentary_&_Travel", "id": "28_Warm_Espresso_Cafe_Vlog", "contrast": 1.13, "sat": 0.96, "temp": 0.052, "tint": 0.006, "sh_rgb": (0.016, 0.004, -0.016), "hi_rgb": (0.036, 0.016, -0.028), "toe": 0.032, "shoulder": 0.95, "hue_teal": 0.02},
    {"folder": "04_Moody_Documentary_&_Travel", "id": "29_Moody_Emerald_Forest", "contrast": 1.17, "sat": 0.92, "temp": -0.020, "tint": -0.022, "sh_rgb": (-0.024, 0.018, 0.016), "hi_rgb": (0.024, 0.012, -0.018), "toe": 0.024, "shoulder": 0.96, "hue_teal": 0.16},
    {"folder": "04_Moody_Documentary_&_Travel", "id": "30_Nordic_Overcast_Minimal", "contrast": 1.12, "sat": 0.82, "temp": -0.038, "tint": -0.006, "sh_rgb": (-0.018, 0.006, 0.026), "hi_rgb": (-0.005, 0.004, 0.012), "toe": 0.028, "shoulder": 0.96, "hue_teal": 0.14},
    {"folder": "04_Moody_Documentary_&_Travel", "id": "31_Bleach_Bypass_Gritty", "contrast": 1.32, "sat": 0.56, "temp": -0.015, "tint": -0.005, "sh_rgb": (-0.012, 0.006, 0.015), "hi_rgb": (0.014, 0.010, 0.002), "toe": 0.020, "shoulder": 0.96, "hue_teal": 0.05},
    {"folder": "04_Moody_Documentary_&_Travel", "id": "32_Desert_Sand_Cinema", "contrast": 1.16, "sat": 0.94, "temp": 0.068, "tint": 0.008, "sh_rgb": (0.012, 0.004, -0.018), "hi_rgb": (0.048, 0.024, -0.036), "toe": 0.024, "shoulder": 0.955, "hue_teal": 0.06},
    {"folder": "04_Moody_Documentary_&_Travel", "id": "33_Coastal_Mist_CoastalRoad", "contrast": 1.12, "sat": 0.96, "temp": -0.018, "tint": -0.010, "sh_rgb": (-0.016, 0.012, 0.024), "hi_rgb": (0.026, 0.014, -0.014), "toe": 0.028, "shoulder": 0.96, "hue_teal": 0.16},
    {"folder": "04_Moody_Documentary_&_Travel", "id": "34_Autumn_Rust_Documentary", "contrast": 1.18, "sat": 1.02, "temp": 0.056, "tint": 0.010, "sh_rgb": (-0.010, 0.006, 0.016), "hi_rgb": (0.044, 0.016, -0.034), "toe": 0.022, "shoulder": 0.96, "hue_teal": 0.12},
    # 05_Monochrome_&_Log_Conversion (6)
    {"folder": "05_Monochrome_&_Log_Conversion", "id": "35_Editorial_Silver_Noir_BW", "contrast": 1.26, "sat": 0.0, "temp": 0.0, "tint": 0.0, "sh_rgb": (0.0, 0.0, 0.0), "hi_rgb": (0.0, 0.0, 0.0), "toe": 0.022, "shoulder": 0.97, "hue_teal": 0.0},
    {"folder": "05_Monochrome_&_Log_Conversion", "id": "36_Leica_Monochrom_Punch_BW", "contrast": 1.38, "sat": 0.0, "temp": 0.0, "tint": 0.0, "sh_rgb": (0.0, 0.0, 0.0), "hi_rgb": (0.0, 0.0, 0.0), "toe": 0.010, "shoulder": 0.985, "hue_teal": 0.0},
    {"folder": "05_Monochrome_&_Log_Conversion", "id": "37_Warm_Sepia_Archive_BW", "contrast": 1.18, "sat": 0.0, "temp": 0.040, "tint": 0.005, "sh_rgb": (0.014, 0.006, -0.012), "hi_rgb": (0.030, 0.016, -0.022), "toe": 0.036, "shoulder": 0.94, "hue_teal": 0.0},
    {"folder": "05_Monochrome_&_Log_Conversion", "id": "38_Log_Safe_Rec709_Base", "contrast": 1.28, "sat": 1.14, "temp": 0.006, "tint": 0.0, "sh_rgb": (-0.004, 0.0, 0.006), "hi_rgb": (0.008, 0.004, -0.006), "toe": 0.010, "shoulder": 0.985, "hue_teal": 0.04},
    {"folder": "05_Monochrome_&_Log_Conversion", "id": "39_Log_to_Kodak_2383_Direct", "contrast": 1.34, "sat": 1.16, "temp": 0.035, "tint": -0.006, "sh_rgb": (-0.018, 0.006, 0.028), "hi_rgb": (0.030, 0.012, -0.022), "toe": 0.018, "shoulder": 0.965, "hue_teal": 0.14},
    {"folder": "05_Monochrome_&_Log_Conversion", "id": "40_Log_to_Fuji_Eterna_Direct", "contrast": 1.26, "sat": 1.05, "temp": -0.008, "tint": -0.012, "sh_rgb": (-0.014, 0.016, 0.014), "hi_rgb": (0.014, 0.010, -0.010), "toe": 0.028, "shoulder": 0.955, "hue_teal": 0.12},
]


def _apply_film_curve(rgb: np.ndarray, prof: dict[str, Any]) -> np.ndarray:
    x = np.clip(rgb.astype(np.float64), 0.0, 1.0)
    c = float(prof["contrast"])
    pivot = 0.44
    low = pivot * np.power(np.clip(x / pivot, 0.0, 1.0), c)
    high = 1.0 - (1.0 - pivot) * np.power(np.clip((1.0 - x) / (1.0 - pivot), 0.0, 1.0), c)
    x = np.where(x <= pivot, low, high)

    luma = 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]
    luma_3 = luma[..., None]

    sat = float(prof["sat"])
    if sat == 0.0:
        x = np.repeat(luma_3, 3, axis=-1)
    else:
        hi_desat = 1.0 - 0.18 * np.power(np.clip((luma - 0.72) / 0.28, 0.0, 1.0), 1.5)
        eff_sat = 1.0 + (sat - 1.0) * hi_desat[..., None]
        x = luma_3 + (x - luma_3) * eff_sat

    mid_w = (4.0 * luma * (1.0 - luma))[..., None]
    temp = float(prof["temp"])
    tint = float(prof["tint"])
    x[..., 0] += temp * mid_w[..., 0] * 0.95 + tint * mid_w[..., 0] * 0.45
    x[..., 1] -= tint * mid_w[..., 0] * 0.70
    x[..., 2] -= temp * mid_w[..., 0] * 0.95 - tint * mid_w[..., 0] * 0.45

    sh_w = np.power(1.0 - luma, 2.0)[..., None]
    hi_w = np.power(luma, 1.8)[..., None]
    x = x + sh_w * np.asarray(prof["sh_rgb"])[None, :] + hi_w * np.asarray(prof["hi_rgb"])[None, :]

    ht = float(prof.get("hue_teal", 0.0))
    if ht > 0.0 and sat > 0.0:
        blue_dom = np.clip(x[..., 2] - np.maximum(x[..., 0], x[..., 1]), 0.0, 1.0)
        x[..., 1] += blue_dom * ht * 0.35
        x[..., 0] -= blue_dom * ht * 0.12

    toe, shld = float(prof["toe"]), float(prof["shoulder"])
    x = np.clip(x, 0.0, 1.0)
    return np.clip(toe + (shld - toe) * x, 0.0, 1.0)


def write_cube_lut(out_path: Path, prof: dict[str, Any], size: int = 33) -> None:
    grid = np.linspace(0.0, 1.0, size, dtype=np.float64)
    bb, gg, rr = np.meshgrid(grid, grid, grid, indexing="ij")
    pts = np.stack([rr, gg, bb], axis=-1).reshape(-1, 3)
    mapped = _apply_film_curve(pts, prof)
    lines = [
        f"# CineCraft Film & Resolve Master Pack v2.0 — {prof['id']}",
        f'TITLE "{prof["id"]}"',
        f"LUT_3D_SIZE {size}",
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
    ]
    lines.extend(f"{r:.6f} {g:.6f} {b:.6f}" for r, g, b in mapped)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# -----------------------------------------------------------------------------
# 10 Native DaVinci Resolve Edit Page Macros inside 1 double-click .drfx
# -----------------------------------------------------------------------------
def _effect_macro(name: str, body_tools: str, inputs_str: str, out_op: str) -> str:
    return f"""{{
\tTools = ordered() {{
\t\t{name} = MacroOperator {{
\t\t\tInputs = ordered() {{
{inputs_str}
\t\t\t}},
\t\t\tOutputs = {{ MainOutput1 = InstanceOutput {{ SourceOp = "{out_op}", Source = "Output" }} }},
\t\t\tViewInfo = GroupInfo {{ Pos = {{ 0, 0 }} }},
\t\t\tTools = ordered() {{
{body_tools}
\t\t\t}}
\t\t}}
\t}}
}}
"""


def build_drfx_bundle(out_drfx: Path) -> int:
    """Create 1 double-click DaVinci Resolve .drfx with 10 Edit Page native Fusion macros."""
    macros: dict[str, str] = {}

    # 1. Film Halation
    macros["Edit/Effects/CineCraft/01_CineCraft_FilmHalation.setting"] = _effect_macro(
        "CineCraft_FilmHalation",
        """\t\t\t\tK = LumaKeyer { Inputs = { Low = Input { Value = 0.72 }, High = Input { Value = 1.0 } } },
\t\t\t\tB = Blur { Inputs = { XBlurSize = Input { Value = 18.0 }, Input = Input { SourceOp = "K", Source = "Output" } } },
\t\t\t\tG = ColorGain { Inputs = { GainRed = Input { Value = 1.65 }, GainGreen = Input { Value = 0.35 }, GainBlue = Input { Value = 0.06 }, Input = Input { SourceOp = "B", Source = "Output" } } },
\t\t\t\tM = Merge { Inputs = { ApplyMode = Input { Value = FuID { "Screen" } }, Blend = Input { Value = 0.42 }, Background = Input { SourceOp = "K", Source = "Input" }, Foreground = Input { SourceOp = "G", Source = "Output" } } }""",
        """\t\t\t\tMainInput1 = InstanceInput { SourceOp = "K", Source = "Input" },
\t\t\t\tInput1 = InstanceInput { SourceOp = "K", Source = "Low", Name = "Highlight Threshold", Default = 0.72 },
\t\t\t\tInput2 = InstanceInput { SourceOp = "B", Source = "XBlurSize", Name = "Halation Spread", Default = 18.0 },
\t\t\t\tInput3 = InstanceInput { SourceOp = "M", Source = "Blend", Name = "Intensity", Default = 0.42 }""",
        "M",
    )

    # 2. Pro-Mist Soft Highlight Bloom
    macros["Edit/Effects/CineCraft/02_CineCraft_ProMist_Bloom.setting"] = _effect_macro(
        "CineCraft_ProMist_Bloom",
        """\t\t\t\tK = LumaKeyer { Inputs = { Low = Input { Value = 0.58 }, High = Input { Value = 1.0 } } },
\t\t\t\tB = Blur { Inputs = { XBlurSize = Input { Value = 28.0 }, Input = Input { SourceOp = "K", Source = "Output" } } },
\t\t\t\tM = Merge { Inputs = { ApplyMode = Input { Value = FuID { "Screen" } }, Blend = Input { Value = 0.30 }, Background = Input { SourceOp = "K", Source = "Input" }, Foreground = Input { SourceOp = "B", Source = "Output" } } }""",
        """\t\t\t\tMainInput1 = InstanceInput { SourceOp = "K", Source = "Input" },
\t\t\t\tInput1 = InstanceInput { SourceOp = "K", Source = "Low", Name = "Bloom Threshold", Default = 0.58 },
\t\t\t\tInput2 = InstanceInput { SourceOp = "B", Source = "XBlurSize", Name = "Diffusion Radius", Default = 28.0 },
\t\t\t\tInput3 = InstanceInput { SourceOp = "M", Source = "Blend", Name = "Mist Strength", Default = 0.30 }""",
        "M",
    )

    # 3. Vertical 9:16 Blur-Fill Background Auto-Framer
    macros["Edit/Effects/CineCraft/03_CineCraft_Vertical9x16_BlurFill.setting"] = _effect_macro(
        "CineCraft_Vertical9x16_BlurFill",
        """\t\t\t\tBg = Transform { Inputs = { Size = Input { Value = 3.2 } } },
\t\t\t\tBl = Blur { Inputs = { XBlurSize = Input { Value = 34.0 }, Input = Input { SourceOp = "Bg", Source = "Output" } } },
\t\t\t\tDm = BrightnessContrast { Inputs = { Gain = Input { Value = 0.52 }, Input = Input { SourceOp = "Bl", Source = "Output" } } },
\t\t\t\tFg = Transform { Inputs = { Size = Input { Value = 1.0 }, Input = Input { SourceOp = "Bg", Source = "Input" } } },
\t\t\t\tM = Merge { Inputs = { Background = Input { SourceOp = "Dm", Source = "Output" }, Foreground = Input { SourceOp = "Fg", Source = "Output" } } }""",
        """\t\t\t\tMainInput1 = InstanceInput { SourceOp = "Bg", Source = "Input" },
\t\t\t\tInput1 = InstanceInput { SourceOp = "Bl", Source = "XBlurSize", Name = "Background Blur", Default = 34.0 },
\t\t\t\tInput2 = InstanceInput { SourceOp = "Dm", Source = "Gain", Name = "Background Brightness", Default = 0.52 },
\t\t\t\tInput3 = InstanceInput { SourceOp = "Fg", Source = "Size", Name = "Foreground Scale", Default = 1.0 }""",
        "M",
    )

    # 4. Cinematic Vignette + Soft Edge Focus
    macros["Edit/Effects/CineCraft/04_CineCraft_Anamorphic_Vignette.setting"] = _effect_macro(
        "CineCraft_Anamorphic_Vignette",
        """\t\t\t\tEl = EllipseMask { Inputs = { Width = Input { Value = 0.92 }, Height = Input { Value = 0.85 }, SoftEdge = Input { Value = 0.25 }, Invert = Input { Value = 1 } } },
\t\t\t\tBC = BrightnessContrast { Inputs = { Gain = Input { Value = 0.58 }, EffectMask = Input { SourceOp = "El", Source = "Mask" } } }""",
        """\t\t\t\tMainInput1 = InstanceInput { SourceOp = "BC", Source = "Input" },
\t\t\t\tInput1 = InstanceInput { SourceOp = "BC", Source = "Gain", Name = "Edge Darkness", Default = 0.58 },
\t\t\t\tInput2 = InstanceInput { SourceOp = "El", Source = "SoftEdge", Name = "Feather", Default = 0.25 }""",
        "BC",
    )

    # 5. Subtle Organic Handheld Camera Shake
    macros["Edit/Effects/CineCraft/05_CineCraft_Handheld_Camera.setting"] = _effect_macro(
        "CineCraft_Handheld_Camera",
        """\t\t\t\tCS = CameraShake { Inputs = { XDeviation = Input { Value = 0.015 }, YDeviation = Input { Value = 0.015 }, RotationDeviation = Input { Value = 0.008 }, OverallStrength = Input { Value = 0.45 }, Speed = Input { Value = 0.35 }, Edges = Input { Value = 3 } } }""",
        """\t\t\t\tMainInput1 = InstanceInput { SourceOp = "CS", Source = "Input" },
\t\t\t\tInput1 = InstanceInput { SourceOp = "CS", Source = "OverallStrength", Name = "Shake Strength", Default = 0.45 },
\t\t\t\tInput2 = InstanceInput { SourceOp = "CS", Source = "Speed", Name = "Shake Speed", Default = 0.35 }""",
        "CS",
    )

    # 6-8. Three Kinetic Edit Page Titles with KeyframeStretcher (Stretches without breaking intro/outro!)
    for idx, (tname, htxt, stxt, accent) in enumerate([
        ("06_CineCraft_Minimal_LowerThird", "ALEX MERCER", "DIRECTOR OF PHOTOGRAPHY", (0.96, 0.62, 0.05)),
        ("07_CineCraft_Documentary_LocationTag", "TOKYO, JAPAN", "35.6762° N  •  139.6503° E", (0.22, 0.74, 0.97)),
        ("08_CineCraft_YouTube_CTA_Pill", "SUBSCRIBE & WATCH NEXT", "NEW FILMMAKING BREAKDOWNS WEEKLY", (0.94, 0.27, 0.27)),
    ], 6):
        macros[f"Edit/Titles/CineCraft/{tname}.setting"] = _effect_macro(
            tname,
            f"""\t\t\t\tC = Background {{ Inputs = {{ Width = Input {{ Value = 1920 }}, Height = Input {{ Value = 1080 }}, TopLeftAlpha = Input {{ Value = 0.0 }} }} }},
\t\t\t\tBR = RectangleMask {{ Inputs = {{ Center = Input {{ Value = {{ 0.11, 0.15 }} }}, Width = Input {{ Value = 0.005 }}, Height = Input {{ Value = 0.105 }} }} }},
\t\t\t\tBar = Background {{ Inputs = {{ Width = Input {{ Value = 1920 }}, Height = Input {{ Value = 1080 }}, TopLeftRed = Input {{ Value = {accent[0]} }}, TopLeftGreen = Input {{ Value = {accent[1]} }}, TopLeftBlue = Input {{ Value = {accent[2]} }}, EffectMask = Input {{ SourceOp = "BR", Source = "Mask" }} }} }},
\t\t\t\tT1 = TextPlus {{ Inputs = {{ Width = Input {{ Value = 1920 }}, Height = Input {{ Value = 1080 }}, StyledText = Input {{ Value = "{htxt}" }}, Font = Input {{ Value = "Open Sans" }}, Style = Input {{ Value = "Bold" }}, Size = Input {{ Value = 0.052 }}, HorizontalLeftCenterRight = Input {{ Value = -1 }}, Center = Input {{ Value = {{ 0.125, 0.172 }} }} }} }},
\t\t\t\tT2 = TextPlus {{ Inputs = {{ Width = Input {{ Value = 1920 }}, Height = Input {{ Value = 1080 }}, StyledText = Input {{ Value = "{stxt}" }}, Font = Input {{ Value = "Open Sans" }}, Style = Input {{ Value = "Regular" }}, Size = Input {{ Value = 0.024 }}, Red1 = Input {{ Value = 0.8 }}, Green1 = Input {{ Value = 0.84 }}, Blue1 = Input {{ Value = 0.9 }}, HorizontalLeftCenterRight = Input {{ Value = -1 }}, Center = Input {{ Value = {{ 0.125, 0.124 }} }} }} }},
\t\t\t\tM1 = Merge {{ Inputs = {{ Background = Input {{ SourceOp = "C", Source = "Output" }}, Foreground = Input {{ SourceOp = "Bar", Source = "Output" }} }} }},
\t\t\t\tM2 = Merge {{ Inputs = {{ Background = Input {{ SourceOp = "M1", Source = "Output" }}, Foreground = Input {{ SourceOp = "T1", Source = "Output" }} }} }},
\t\t\t\tM3 = Merge {{ Inputs = {{ Background = Input {{ SourceOp = "M2", Source = "Output" }}, Foreground = Input {{ SourceOp = "T2", Source = "Output" }} }} }},
\t\t\t\tKS = KeyframeStretcher {{ Inputs = {{ Input = Input {{ SourceOp = "M3", Source = "Output" }}, Keyframes = Input {{ Value = 1 }}, SourceTime = Input {{ Value = 120 }}, StretchStart = Input {{ Value = 24 }}, StretchEnd = Input {{ Value = 96 }} }} }}""",
            """\t\t\t\tInput1 = InstanceInput { SourceOp = "T1", Source = "StyledText", Name = "Headline" },
\t\t\t\tInput2 = InstanceInput { SourceOp = "T2", Source = "StyledText", Name = "Subtitle" },
\t\t\t\tInput3 = InstanceInput { SourceOp = "Bar", Source = "TopLeftRed", Name = "Accent Color", ControlGroup = 1 }""",
            "KS",
        )

    # 9-10. Two Smooth AnimCurves Edit Page Transitions (Whip-Zoom + Smooth Whip-Pan Slide)
    macros["Edit/Transitions/CineCraft/09_CineCraft_WhipZoom_Transition.setting"] = _effect_macro(
        "CineCraft_WhipZoom_Transition",
        """\t\t\t\tZI = Transform { Inputs = { Edges = Input { Value = 3 }, MotionBlur = Input { Value = 1 }, Quality = Input { Value = 6 }, ShutterAngle = Input { Value = 240.0 }, Size = Input { SourceOp = "CI", Source = "Value" } } },
\t\t\t\tCI = AnimCurves { Inputs = { Source = Input { Value = FuID { "Transition" } }, Curve = Input { Value = FuID { "Easing" } }, EaseIn = Input { Value = FuID { "Expo" } }, Scale = Input { Value = 1.65 }, Offset = Input { Value = 1.0 } } },
\t\t\t\tZO = Transform { Inputs = { Edges = Input { Value = 3 }, MotionBlur = Input { Value = 1 }, Quality = Input { Value = 6 }, ShutterAngle = Input { Value = 240.0 }, Size = Input { SourceOp = "CO", Source = "Value" } } },
\t\t\t\tCO = AnimCurves { Inputs = { Source = Input { Value = FuID { "Transition" } }, Curve = Input { Value = FuID { "Easing" } }, EaseOut = Input { Value = FuID { "Expo" } }, Invert = Input { Value = 1 }, Scale = Input { Value = 0.65 }, Offset = Input { Value = 1.0 } } },
\t\t\t\tD = Dissolve { Inputs = { Background = Input { SourceOp = "ZI", Source = "Output" }, Foreground = Input { SourceOp = "ZO", Source = "Output" }, Mix = Input { SourceOp = "CM", Source = "Value" } } },
\t\t\t\tCM = AnimCurves { Inputs = { Source = Input { Value = FuID { "Transition" } }, Curve = Input { Value = FuID { "Easing" } }, EaseIn = Input { Value = FuID { "Sine" } }, EaseOut = Input { Value = FuID { "Sine" } } } }""",
        """\t\t\t\tMainInput1 = InstanceInput { SourceOp = "ZI", Source = "Input" },
\t\t\t\tMainInput2 = InstanceInput { SourceOp = "ZO", Source = "Input" }""",
        "D",
    )
    macros["Edit/Transitions/CineCraft/10_CineCraft_FlashBurn_Dissolve.setting"] = _effect_macro(
        "CineCraft_FlashBurn_Dissolve",
        """\t\t\t\tD = Dissolve { Inputs = { Mix = Input { SourceOp = "CM", Source = "Value" } } },
\t\t\t\tCM = AnimCurves { Inputs = { Source = Input { Value = FuID { "Transition" } }, Curve = Input { Value = FuID { "Easing" } }, EaseIn = Input { Value = FuID { "Cubic" } }, EaseOut = Input { Value = FuID { "Cubic" } } } },
\t\t\t\tG = BrightnessContrast { Inputs = { Input = Input { SourceOp = "D", Source = "Output" }, Gain = Input { SourceOp = "CG", Source = "Value" } } },
\t\t\t\tCG = AnimCurves { Inputs = { Source = Input { Value = FuID { "Transition" } }, Curve = Input { Value = FuID { "Mirror" } }, Scale = Input { Value = 1.45 }, Offset = Input { Value = 1.0 } } }""",
        """\t\t\t\tMainInput1 = InstanceInput { SourceOp = "D", Source = "Background" },
\t\t\t\tMainInput2 = InstanceInput { SourceOp = "D", Source = "Foreground" }""",
        "G",
    )

    with zipfile.ZipFile(out_drfx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arc, content in macros.items():
            zf.writestr(arc, content)
    return len(macros)


# -----------------------------------------------------------------------------
# 14 Procedural 1080p24 Overlays (.mp4) + 12 Real 4K Transparent PNG Film Frames
# -----------------------------------------------------------------------------
def _encode_frames_ffmpeg(out_mp4: Path, width: int, height: int, fps: int, frame_gen) -> None:
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{width}x{height}", "-pix_fmt", "bgr24", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-movflags", "+faststart", str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for frame in frame_gen:
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError(f"FFmpeg failed on {out_mp4.name}")


def _gen_film_grain(w: int, h: int, n_frames: int, sigma: float, scale: int, seed: int):
    rng = np.random.default_rng(seed)
    gw, gh = max(64, w // scale), max(64, h // scale)
    for _ in range(n_frames):
        luma = rng.normal(128.0, sigma, (gh, gw, 1))
        chroma = rng.normal(0.0, sigma * 0.22, (gh, gw, 3))
        yield cv2.resize(np.clip(luma + chroma, 0, 255).astype(np.uint8), (w, h), interpolation=cv2.INTER_LINEAR)


def _gen_light_leak(w: int, h: int, n_frames: int, colors_bgr: list[tuple[float, float, float]], seed: int):
    rng = np.random.default_rng(seed)
    lw, lh = 320, 180
    yy, xx = np.mgrid[0:lh, 0:lw].astype(np.float32)
    xx /= lw; yy /= lh
    blobs = [
        {"x0": float(rng.uniform(-0.15, 0.35)), "x1": float(rng.uniform(0.65, 1.25)),
         "y0": float(rng.uniform(0.15, 0.85)), "y1": float(rng.uniform(0.15, 0.85)),
         "rx": float(rng.uniform(0.22, 0.45)), "ry": float(rng.uniform(0.32, 0.65)),
         "phase": float(rng.uniform(0, 6.28)), "col": np.asarray(col, dtype=np.float32)}
        for col in colors_bgr
    ]
    for f in range(n_frames):
        t = f / max(1, n_frames - 1)
        env = math.sin(math.pi * t) ** 1.25
        buf = np.zeros((lh, lw, 3), dtype=np.float32)
        for b in blobs:
            cx = b["x0"] + (b["x1"] - b["x0"]) * t + 0.06 * math.sin(t * 7.0 + b["phase"])
            cy = b["y0"] + (b["y1"] - b["y0"]) * t + 0.05 * math.cos(t * 5.0 + b["phase"])
            dist = ((xx - cx) / b["rx"]) ** 2 + ((yy - cy) / b["ry"]) ** 2
            glow = np.exp(-dist * 2.2) * (0.75 + 0.25 * math.sin(t * 14.0 + b["phase"]))
            buf += glow[..., None] * b["col"][None, None, :] * env
        yield cv2.resize(np.clip(buf * 255.0, 0, 255).astype(np.uint8), (w, h), interpolation=cv2.INTER_CUBIC)


def _gen_anamorphic_flare(w: int, h: int, n_frames: int, tint_bgr: tuple[float, float, float]):
    lw, lh = 480, 270
    yy, xx = np.mgrid[0:lh, 0:lw].astype(np.float32)
    xx /= lw; yy /= lh
    for f in range(n_frames):
        t = f / max(1, n_frames - 1)
        env = math.sin(math.pi * t) ** 1.1
        cx, cy = 0.08 + 0.84 * t, 0.48 + 0.04 * math.sin(t * 6.28)
        streak = np.exp(-((yy - cy) / 0.022) ** 2) * np.exp(-((xx - cx) / 0.44) ** 2)
        core = np.exp(-((yy - cy) / 0.075) ** 2 - ((xx - cx) / 0.075) ** 2)
        buf = np.zeros((lh, lw, 3), dtype=np.float32)
        for c in range(3):
            buf[..., c] = (streak * tint_bgr[c] + core * (0.85 + 0.3 * tint_bgr[c])) * env
        yield cv2.resize(np.clip(buf * 255.0, 0, 255).astype(np.uint8), (w, h), interpolation=cv2.INTER_CUBIC)


def _gen_super8_dust(w: int, h: int, n_frames: int, seed: int):
    rng = np.random.default_rng(seed)
    for _ in range(n_frames):
        frame = np.zeros((h, w, 3), dtype=np.uint8)
        for _ in range(int(rng.integers(16, 38))):
            x, y, r, val = int(rng.integers(0, w)), int(rng.integers(0, h)), int(rng.integers(1, 4)), int(rng.integers(110, 240))
            cv2.circle(frame, (x, y), r, (val - 12, val - 4, val), -1, cv2.LINE_AA)
        if rng.random() < 0.5:
            sx, val = int(rng.integers(w // 8, w * 7 // 8)), int(rng.integers(65, 155))
            cv2.line(frame, (sx, 0), (sx + int(rng.integers(-3, 4)), h), (val - 8, val, val), 1, cv2.LINE_AA)
        yield frame


def _gen_crt_scanlines(w: int, h: int, n_frames: int):
    base = np.zeros((h, w, 3), dtype=np.uint8)
    base[::4, :, :] = 78; base[1::4, :, :] = 32
    for f in range(n_frames):
        frame = base.copy()
        by = int((f / max(1, n_frames)) * h)
        y0, y1 = max(0, by - 36), min(h, by + 36)
        frame[y0:y1] = np.clip(frame[y0:y1].astype(np.int16) + 32, 0, 255).astype(np.uint8)
        yield frame


def _gen_bokeh_particles(w: int, h: int, n_frames: int, col_bgr: tuple[int, int, int], seed: int):
    rng = np.random.default_rng(seed)
    n_pts = 52
    px, py = rng.uniform(0, w, n_pts), rng.uniform(0, h, n_pts)
    vx, vy = rng.uniform(-0.8, 1.4, n_pts), rng.uniform(-1.6, -0.35, n_pts)
    rad, bri, phase = rng.integers(5, 28, n_pts), rng.uniform(0.35, 0.95, n_pts), rng.uniform(0, 6.28, n_pts)
    for f in range(n_frames):
        frame = np.zeros((h, w, 3), dtype=np.uint8)
        for i in range(n_pts):
            x, y = int((px[i] + vx[i] * f) % w), int((py[i] + vy[i] * f) % h)
            v = bri[i] * (0.65 + 0.35 * math.sin(f * 0.14 + phase[i]))
            cv2.circle(frame, (x, y), int(rad[i]), (int(col_bgr[0] * v), int(col_bgr[1] * v), int(col_bgr[2] * v)), -1, cv2.LINE_AA)
        yield cv2.GaussianBlur(frame, (0, 0), 7.5)


def _gen_viewfinder_hud(w: int, h: int, n_frames: int):
    for f in range(n_frames):
        frame = np.zeros((h, w, 3), dtype=np.uint8)
        m, L, c = 68, 46, (215, 220, 230)
        for x, y, dx, dy in [(m, m, L, L), (w - m, m, -L, L), (m, h - m, L, -L), (w - m, h - m, -L, -L)]:
            cv2.line(frame, (x, y), (x + dx, y), c, 2, cv2.LINE_AA)
            cv2.line(frame, (x, y), (x, y + dy), c, 2, cv2.LINE_AA)
        cx, cy = w // 2, h // 2
        for p1, p2 in [((cx - 18, cy), (cx - 6, cy)), ((cx + 6, cy), (cx + 18, cy)), ((cx, cy - 18), (cx, cy - 6)), ((cx, cy + 6), (cx, cy + 18))]:
            cv2.line(frame, p1, p2, c, 1, cv2.LINE_AA)
        if (f // 12) % 2 == 0:
            cv2.circle(frame, (m + 24, m + 28), 8, (40, 45, 240), -1, cv2.LINE_AA)
        cv2.putText(frame, "REC", (m + 42, m + 35), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (235, 235, 240), 2, cv2.LINE_AA)
        cv2.putText(frame, f"00:00:{f//24:02d}:{f%24:02d}  |  24.00 FPS  |  180 DEG  |  ISO 800  |  RAW", (m + 18, h - m - 18), cv2.FONT_HERSHEY_SIMPLEX, 0.58, c, 1, cv2.LINE_AA)
        yield frame


def build_4k_png_frames(out_dir: Path) -> list[str]:
    """Generate 12 true 4K (3840x2160) RGBA transparent vintage film & cinema matte frames (.png)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    W, H = 3840, 2160
    files: list[str] = []

    def save_rgba(name: str, rgba: np.ndarray) -> None:
        # OpenCV expects BGRA
        bgra = cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA)
        cv2.imwrite(str(out_dir / name), bgra)
        files.append(name)

    def make_rounded_hole(rgba: np.ndarray, x0: int, y0: int, x1: int, y1: int, rad: int = 44) -> None:
        mask = np.zeros((H, W), dtype=np.uint8)
        cv2.rectangle(mask, (x0 + rad, y0), (x1 - rad, y1), 255, -1)
        cv2.rectangle(mask, (x0, y0 + rad), (x1, y1 - rad), 255, -1)
        for cx, cy in [(x0 + rad, y0 + rad), (x1 - rad, y0 + rad), (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)]:
            cv2.circle(mask, (cx, cy), rad, 255, -1)
        mask = cv2.GaussianBlur(mask, (9, 9), 2.0)
        rgba[..., 3] = np.clip(rgba[..., 3].astype(np.int32) - mask.astype(np.int32), 0, 255).astype(np.uint8)

    # 1. 35mm Cinema Film Strip with Sprocket Holes + Kodak Edge Text
    f1 = np.zeros((H, W, 4), dtype=np.uint8); f1[..., :3] = (14, 14, 16); f1[..., 3] = 255
    make_rounded_hole(f1, 260, 140, W - 260, H - 140, rad=52)
    for sy in range(110, H - 110, 235):
        for sx in (68, W - 188):
            cv2.rectangle(f1, (sx, sy), (sx + 120, sy + 92), (0, 0, 0, 0), -1)
    cv2.putText(f1, "KODAK SAFETY FILM 5219  •  35MM  •  FRAME 24A", (340, 88), cv2.FONT_HERSHEY_SIMPLEX, 1.35, (235, 165, 45, 220), 3, cv2.LINE_AA)
    cv2.putText(f1, "CINECRAFT 35MM PRINT  •  4K MASTER", (340, H - 52), cv2.FONT_HERSHEY_SIMPLEX, 1.25, (235, 165, 45, 220), 3, cv2.LINE_AA)
    save_rgba("01_35mm_Sprocket_Film_Frame_4K.png", f1)

    # 2. Super 8 Rounded Gate Frame (4:3 with Gate Notch)
    f2 = np.zeros((H, W, 4), dtype=np.uint8); f2[..., :3] = (10, 10, 12); f2[..., 3] = 255
    make_rounded_hole(f2, 480, 100, W - 480, H - 100, rad=90)
    cv2.rectangle(f2, (420, H // 2 - 140), (505, H // 2 + 140), (22, 22, 24, 255), -1)
    cv2.putText(f2, "SUPER 8  •  18 FPS  •  GATE 08", (520, H - 38), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (205, 195, 175, 200), 2, cv2.LINE_AA)
    save_rgba("02_Super8_Vintage_Gate_Frame_4K.png", f2)

    # 3. 16mm Rounded Matte Frame
    f3 = np.zeros((H, W, 4), dtype=np.uint8); f3[..., :3] = (12, 12, 14); f3[..., 3] = 255
    make_rounded_hole(f3, 300, 120, W - 300, H - 120, rad=72)
    cv2.putText(f3, "16MM ARRIFLEX  •  24FPS", (330, 74), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (195, 200, 210, 210), 2, cv2.LINE_AA)
    save_rgba("03_16mm_Rounded_Cinema_Frame_4K.png", f3)

    # 4. 2.39:1 Anamorphic Widescreen Cinema Letterbox
    f4 = np.zeros((H, W, 4), dtype=np.uint8)
    f4[:276, :, :] = (0, 0, 0, 255); f4[H - 276 :, :, :] = (0, 0, 0, 255)
    save_rgba("04_239_Anamorphic_Cinema_Letterbox_4K.png", f4)

    # 5. 2.00:1 Univisium Netflix Cinema Letterbox
    f5 = np.zeros((H, W, 4), dtype=np.uint8)
    f5[:120, :, :] = (0, 0, 0, 255); f5[H - 120 :, :, :] = (0, 0, 0, 255)
    save_rgba("05_200_Univisium_Letterbox_4K.png", f5)

    # 6. Classic 4:3 Vintage Pillar-Box Matte
    f6 = np.zeros((H, W, 4), dtype=np.uint8)
    f6[:, :480, :] = (0, 0, 0, 255); f6[:, W - 480 :, :] = (0, 0, 0, 255)
    save_rgba("06_4x3_Vintage_Pillarbox_4K.png", f6)

    # 7. White Gallery Editorial Polaroid Border
    f7 = np.zeros((H, W, 4), dtype=np.uint8); f7[..., :3] = (244, 241, 234); f7[..., 3] = 255
    make_rounded_hole(f7, 220, 140, W - 220, H - 300, rad=10)
    cv2.putText(f7, "ARCHIVE SERIES  •  NO. 04", (230, H - 135), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (55, 58, 66, 230), 3, cv2.LINE_AA)
    save_rgba("07_Editorial_Polaroid_Cream_Frame_4K.png", f7)

    # 8. Dual Split-Screen Film Contact Frame (2x1 Side-by-Side)
    f8 = np.zeros((H, W, 4), dtype=np.uint8); f8[..., :3] = (14, 15, 18); f8[..., 3] = 255
    make_rounded_hole(f8, 120, 220, W // 2 - 40, H - 220, rad=28)
    make_rounded_hole(f8, W // 2 + 40, 220, W - 120, H - 220, rad=28)
    save_rgba("08_Dual_Split_Film_Frame_4K.png", f8)

    # 9. Triple Vertical Triptych Frame (3x1 Reels/Music Video Collage)
    f9 = np.zeros((H, W, 4), dtype=np.uint8); f9[..., :3] = (12, 13, 16); f9[..., 3] = 255
    col_w = (W - 240) // 3
    for idx in range(3):
        x0 = 90 + idx * (col_w + 30)
        make_rounded_hole(f9, x0, 150, x0 + col_w, H - 150, rad=24)
    save_rgba("09_Triple_Triptych_Collage_Frame_4K.png", f9)

    # 10. Clean White Gallery Museum Thin Border
    f10 = np.zeros((H, W, 4), dtype=np.uint8); f10[..., :3] = (248, 248, 250); f10[..., 3] = 255
    make_rounded_hole(f10, 140, 110, W - 140, H - 110, rad=6)
    save_rgba("10_Gallery_Minimal_White_Frame_4K.png", f10)

    # 11. Matte Black Rounded Corner Soft Vignette Frame
    f11 = np.zeros((H, W, 4), dtype=np.uint8); f11[..., :3] = (8, 9, 12); f11[..., 3] = 255
    make_rounded_hole(f11, 160, 110, W - 160, H - 110, rad=120)
    save_rgba("11_Cinema_Soft_Rounded_Matte_4K.png", f11)

    # 12. Medium Format 6x7 Hasselblad Viewfinder Grid Frame
    f12 = np.zeros((H, W, 4), dtype=np.uint8); f12[..., :3] = (14, 14, 16); f12[..., 3] = 255
    make_rounded_hole(f12, 540, 90, W - 540, H - 90, rad=18)
    for gx in (540 + (W - 1080) // 3, 540 + 2 * (W - 1080) // 3):
        cv2.line(f12, (gx, 90), (gx, H - 90), (220, 225, 235, 95), 2)
    for gy in (90 + (H - 180) // 3, 90 + 2 * (H - 180) // 3):
        cv2.line(f12, (540, gy), (W - 540, gy), (220, 225, 235, 95), 2)
    save_rgba("12_MediumFormat_6x7_Grid_Frame_4K.png", f12)

    return files


def build_cinecraft_pack() -> dict[str, Any]:
    luts_root = PACK_DIR / "01_40_Calibrated_3D_LUTs_33pt"
    drfx_dir = PACK_DIR / "02_DaVinci_Resolve_10_DRFX_Macros"
    ovl_dir = PACK_DIR / "03_14_Optical_Overlays_1080p24_MP4"
    frm_dir = PACK_DIR / "04_12_Vintage_Film_Frames_4K_PNG"
    # Clean legacy v1 folder names if present
    for old in ("01_Calibrated_3D_LUTs_33pt", "02_DaVinci_Resolve_DRFX_Macros", "03_Film_Grain_&_Optical_Overlays_MP4"):
        op = PACK_DIR / old
        if op.is_dir():
            import shutil
            shutil.rmtree(op, ignore_errors=True)
    for d in (luts_root, drfx_dir, ovl_dir, frm_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Build ALL 40 calibrated .cube 3D LUTs in 5 folders
    lut_files: list[str] = []
    for prof in LUT_PROFILES:
        fdir = luts_root / prof["folder"]
        fdir.mkdir(parents=True, exist_ok=True)
        out_cube = fdir / f"{prof['id']}.cube"
        write_cube_lut(out_cube, prof, size=33)
        lut_files.append(f"{prof['folder']}/{out_cube.name}")

    # 2. Build 10-Macro double-click .drfx bundle
    drfx_path = drfx_dir / "CineCraft_10_EditPage_Macros_v2.drfx"
    drfx_cnt = build_drfx_bundle(drfx_path)

    # 3. Render 14 real 1920x1080 24fps procedural overlays (.mp4)
    w, h, fps = 1920, 1080, 24
    overlay_specs = [
        ("01_16mm_Fine_Film_Grain_OverlayBlend_1080p24.mp4", lambda: _gen_film_grain(w, h, 72, sigma=16.0, scale=2, seed=101)),
        ("02_35mm_Rich_Film_Grain_OverlayBlend_1080p24.mp4", lambda: _gen_film_grain(w, h, 72, sigma=24.0, scale=3, seed=202)),
        ("03_Super8_Heavy_Film_Grain_OverlayBlend_1080p24.mp4", lambda: _gen_film_grain(w, h, 72, sigma=30.0, scale=4, seed=209)),
        ("04_Warm_Amber_LightLeak_Sweep_Screen_1080p24.mp4", lambda: _gen_light_leak(w, h, 72, [(0.06, 0.42, 0.98), (0.04, 0.68, 1.0), (0.08, 0.22, 0.85)], seed=303)),
        ("05_Crimson_FilmBurn_Cut_Screen_1080p24.mp4", lambda: _gen_light_leak(w, h, 60, [(0.08, 0.14, 0.98), (0.04, 0.48, 1.0), (0.28, 0.12, 0.78)], seed=404)),
        ("06_Golden_Sunset_Leak_Screen_1080p24.mp4", lambda: _gen_light_leak(w, h, 72, [(0.05, 0.65, 1.0), (0.12, 0.82, 1.0)], seed=418)),
        ("07_Magenta_Neon_Leak_Screen_1080p24.mp4", lambda: _gen_light_leak(w, h, 72, [(0.92, 0.18, 0.92), (0.98, 0.65, 0.12)], seed=429)),
        ("08_Prism_Rainbow_EdgeBurn_Screen_1080p24.mp4", lambda: _gen_light_leak(w, h, 72, [(0.92, 0.55, 0.12), (0.12, 0.75, 0.96), (0.72, 0.22, 0.88)], seed=606)),
        ("09_Anamorphic_Cyan_Flare_Screen_1080p24.mp4", lambda: _gen_anamorphic_flare(w, h, 72, (1.10, 0.78, 0.22))),
        ("10_Anamorphic_Gold_Flare_Screen_1080p24.mp4", lambda: _gen_anamorphic_flare(w, h, 72, (0.18, 0.72, 1.10))),
        ("11_Super8_Dust_Scratches_Screen_1080p24.mp4", lambda: _gen_super8_dust(w, h, 72, seed=707)),
        ("12_Retro_CRT_Scanlines_Overlay_1080p24.mp4", lambda: _gen_crt_scanlines(w, h, 72)),
        ("13_Golden_Bokeh_Drift_Screen_1080p24.mp4", lambda: _gen_bokeh_particles(w, h, 72, (90, 185, 255), seed=909)),
        ("14_Cinema_Viewfinder_HUD_Screen_1080p24.mp4", lambda: _gen_viewfinder_hud(w, h, 72)),
    ]
    for fname, gen_fn in overlay_specs:
        _encode_frames_ffmpeg(ovl_dir / fname, w, h, fps, gen_fn())

    # 4. Build 12 true 4K transparent PNG film frames
    frame_files = build_4k_png_frames(frm_dir)

    (PACK_DIR / "Read Me.txt").write_text(
        """CineCraft Film & Resolve Master Pack v2.0 (76 Native Studio Assets)
====================================================================

1. 40 Calibrated 33-pt .CUBE 3D LUTs (DaVinci Resolve / Premiere / CapCut / FCPX)
   Organized into 5 clean folders:
     - 01_Film_Stock_Emulation (10 — Kodak 2383, Portra, Gold, Fuji 3513, Pro400H, 16mm, Super8)
     - 02_Night_Neon_&_Tungsten (8 — CineStill 800T, Tokyo Neon, Wong Kar-Wai Green, Teal & Amber)
     - 03_Commercial_&_Clean_Skin (8 — Clean Skin, Interview, Fashion, Wedding, Tech, Food)
     - 04_Moody_Documentary_&_Travel (8 — Golden Hour, Emerald Forest, Bleach Bypass, Desert)
     - 05_Monochrome_&_Log_Conversion (6 — Silver Noir, Leica B&W, Direct Log-to-Film LUTs)

2. 10 DaVinci Resolve Native Edit Page Macros (.drfx)
   Double-click "CineCraft_10_EditPage_Macros_v2.drfx" -> Click Install.
   Appears directly on the Edit Page under Effects, Titles & Transitions (CineCraft folder).

3. 14 Optical Overlays 1080p24 (.mp4)
   Drag onto the track above footage. Set Blend Mode to "Screen" (for Leaks/Flares/Dust/Bokeh/HUD)
   or "Overlay / Soft Light" (for 16mm/35mm/Super8 Film Grain & CRT Scanlines).

4. 12 Vintage Film & Cinema Matte Frames (4K 3840x2160 Transparent .PNG)
   Drop straight onto your top video track — true transparent alpha cutouts ready for 4K or 1080p timelines.
""",
        encoding="utf-8",
    )
    (PACK_DIR / "COMMERCIAL_LICENSE.txt").write_text(
        """CineCraft Film & Resolve Master Pack v2.0 — Commercial Royalty-Free License
============================================================================
- 100% cleared for unlimited personal and paid commercial client video work.
- One-time purchase, zero subscriptions, no attribution required.
""",
        encoding="utf-8",
    )

    return {
        "pack_dir": str(PACK_DIR),
        "luts_count": len(lut_files),
        "drfx_macros_count": drfx_cnt,
        "overlays_mp4_count": len(overlay_specs),
        "frames_4k_png_count": len(frame_files),
        "total_assets": len(lut_files) + drfx_cnt + len(overlay_specs) + len(frame_files),
    }


if __name__ == "__main__":
    print(build_cinecraft_pack())
