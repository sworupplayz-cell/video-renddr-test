"""
After Effects-grade easing functions, organic camera wiggle, spring physics, and trauma shake.
"""
import math


def clamp01(t: float) -> float:
    return 0.0 if t <= 0.0 else (1.0 if t >= 1.0 else t)


def linear(t: float) -> float:
    return clamp01(t)


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_cubic(t: float) -> float:
    t = clamp01(t)
    return t ** 3


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_expo(t: float) -> float:
    t = clamp01(t)
    return 1.0 if t >= 1.0 else 1.0 - (2.0 ** (-10.0 * t))


def ease_in_expo(t: float) -> float:
    t = clamp01(t)
    return 0.0 if t <= 0.0 else (2.0 ** (10.0 * t - 10.0))


def ease_in_out_expo(t: float) -> float:
    t = clamp01(t)
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    if t < 0.5:
        return (2.0 ** (20.0 * t - 10.0)) / 2.0
    return (2.0 - 2.0 ** (-20.0 * t + 10.0)) / 2.0


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    """Snappy pop-in with slight elastic overshoot (for panels, cutouts, captions)."""
    t = clamp01(t)
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + overshoot * ((t - 1.0) ** 2)


def ease_out_quart(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 4


def spring_pop(t: float, start: float = 0.85, peak: float = 1.07) -> float:
    """Two-stage viral caption/sticker pop: start -> overshoot peak -> settle 1.0."""
    t = clamp01(t)
    if t < 0.55:
        u = ease_out_cubic(t / 0.55)
        return start + (peak - start) * u
    u = ease_out_cubic((t - 0.55) / 0.45)
    return peak + (1.0 - peak) * u


def get_easing(name: str):
    table = {
        "linear": linear,
        "ease_out_cubic": ease_out_cubic,
        "ease_in_cubic": ease_in_cubic,
        "ease_in_out_cubic": ease_in_out_cubic,
        "ease_out_expo": ease_out_expo,
        "ease_in_expo": ease_in_expo,
        "ease_in_out_expo": ease_in_out_expo,
        "ease_out_back": ease_out_back,
        "ease_out_quart": ease_out_quart,
    }
    return table.get(name, ease_in_out_cubic)


def camera_wiggle(t: float, amp_px: float = 9.0, freq: float = 1.15, rot_deg: float = 0.55):
    """
    Smooth multi-harmonic After Effects wiggle() emulation so frames are NEVER static.
    Returns (dx_px, dy_px, angle_deg).
    """
    dx = amp_px * (0.62 * math.sin(2.0 * math.pi * freq * t * 0.67 + 0.4)
                   + 0.38 * math.sin(2.0 * math.pi * freq * t * 1.31 + 2.1))
    dy = amp_px * (0.58 * math.cos(2.0 * math.pi * freq * t * 0.53 + 1.1)
                   + 0.42 * math.sin(2.0 * math.pi * freq * t * 1.19 + 4.0))
    ang = rot_deg * (0.7 * math.sin(2.0 * math.pi * freq * t * 0.47 + 0.9)
                     + 0.3 * math.cos(2.0 * math.pi * freq * t * 1.07 + 2.6))
    return dx, dy, ang


def trauma_shake(t_since_hit: float, duration: float = 0.32, amp_px: float = 24.0):
    """High-frequency exponentially decaying camera impact shake."""
    if t_since_hit < 0.0 or t_since_hit > duration:
        return 0.0, 0.0, 0.0
    decay = (1.0 - t_since_hit / duration) ** 2.2
    dx = amp_px * decay * math.sin(t_since_hit * 95.0)
    dy = amp_px * decay * math.cos(t_since_hit * 118.0 + 0.7)
    ang = (amp_px * 0.08) * decay * math.sin(t_since_hit * 74.0 + 1.3)
    return dx, dy, ang
