"""GTC canonical mark geometry — the single source of truth.

Imported by build_final.py (app icons) and build_brandkit.py (identity kit) so the two
can never drift apart. Change anything here and BOTH rebuild from it.
"""
import math, hashlib

CX = CY = 256.0
R, T = 140.0, 46.0
RO, RI = R + T / 2, R - T / 2
GAP_DEG, TIP_DEG = -63.0, -8.0
ARM_L = 271.0
LEVEL = 256.0
LENS_INSET, LENS_DROP = 13.0, 11.0     # the single-ink separator (same as shipped mono cut)
MARK_REV = "GTC-MARK-1"

NAVY, WHITE, CYAN, PAPER, INK = "#0F2A52", "#FFFFFF", "#06B6D4", "#F2F7FB", "#0A1D33"
DEEP_CYAN, MID, LINE = "#0098B8", "#5A6B82", "#DCE5EF"


def _pol(deg, r=RI):
    a = math.radians(deg)
    return CX + r * math.cos(a), CY + r * math.sin(a)


def P_RING():
    # the ring is drawn on the CENTRELINE radius R with stroke T, not on the inner radius:
    # outer edge = R + T/2 = 163, inner (counter) edge = R - T/2 = 117
    x1, y1 = _pol(GAP_DEG, R)
    x2, y2 = _pol(TIP_DEG, R)
    return f"M{x1:.3f},{y1:.3f} A{R:.3f},{R:.3f} 0 1 0 {x2:.3f},{y2:.3f}"


def P_ARM():
    top, bot = LEVEL - 46.0, LEVEL
    xt = CX + math.sqrt(RO ** 2 - (top - CY) ** 2)
    xb = CX + math.sqrt(RO ** 2 - (bot - CY) ** 2)
    return (f"M{xt:.3f},{top:.3f} L{ARM_L:.3f},{top:.3f} "
            f"A{R:.3f},{R:.3f} 0 0 0 {ARM_L:.3f},{bot:.3f} "
            f"L{xb:.3f},{bot:.3f} A{RO:.3f},{RO:.3f} 0 0 0 {xt:.3f},{top:.3f} Z")


def P_LIQUID():
    xl = CX - math.sqrt(RI ** 2 - (LEVEL - CY) ** 2)
    xr = CX + math.sqrt(RI ** 2 - (LEVEL - CY) ** 2)
    return (f"M{xl:.3f},{LEVEL:.3f} L{xr:.3f},{LEVEL:.3f} "
            f"A{RI:.3f},{RI:.3f} 0 0 1 {xl:.3f},{LEVEL:.3f} Z")


def P_LENS():
    r = RI - LENS_INSET
    y = LEVEL + LENS_DROP
    return (f"M{CX - r:.3f},{y:.3f} L{CX + r:.3f},{y:.3f} "
            f"A{r:.3f},{r:.3f} 0 0 1 {CX - r:.3f},{y:.3f} Z")


MARK = {"ring": P_RING(), "arm": P_ARM(), "liquid": P_LIQUID(), "lens": P_LENS()}
MARK_REV = "GTC-MARK-1"
MARK_HASH = hashlib.sha256("".join(MARK[k] for k in ("ring", "arm", "liquid", "lens")).encode()).hexdigest()[:16]
