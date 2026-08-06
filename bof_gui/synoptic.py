"""
Live converter cross-section (synoptic).

A faithful port of the web console's canvas synoptic, drawn with Pillow so the
gradients, molten-bath glow, foaming slag, jet cone, fire-spot and waste-gas
plume render exactly as they do in the browser (Tk's own canvas has no gradient
support).  The result is a proper top-blown BOF / LD converter cross-section:
a narrow mouth, conical shoulders, a cylindrical barrel and a dished bottom,
with a lance that rises and falls, a bath that glows with the decarburisation
rate, a slag layer that foams when healthy and collapses to a dull crust on a
dry blow, and a plume that thickens with waste-gas flow.

The image is rebuilt for row *idx* each frame so it animates with the global
playback cursor.  The RiskGauge below keeps its lightweight Tk-canvas drawing.
"""
from __future__ import annotations

import math
import os
import tkinter as tk

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageTk

from .theme import C, level_colour


# ----------------------------------------------------------------------
# colour + gradient helpers
# ----------------------------------------------------------------------
def _rgba(hexstr, a=255):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def _mix(a, b, t):
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def _interp_cols(tarr, stops):
    pos = np.array([s[0] for s in stops], dtype=float)
    cols = np.array([s[1] for s in stops], dtype=float)      # (k, 4)
    out = np.empty((len(tarr), 4))
    for ch in range(4):
        out[:, ch] = np.interp(tarr, pos, cols[:, ch])
    return out.astype(np.uint8)


def _grad_axis(W, H, a, b, stops, axis="y"):
    """Full-size RGBA gradient; colour runs from coord a (t=0) to b (t=1)."""
    if axis == "x":
        coord = np.clip((np.arange(W) - a) / max(b - a, 1e-6), 0, 1)
        line = _interp_cols(coord, stops)                    # (W,4)
        arr = np.repeat(line[None, :, :], H, axis=0)
    else:
        coord = np.clip((np.arange(H) - a) / max(b - a, 1e-6), 0, 1)
        line = _interp_cols(coord, stops)                    # (H,4)
        arr = np.repeat(line[:, None, :], W, axis=1)
    return Image.fromarray(arr, "RGBA")


def _radial_tile(r, stops):
    """Small RGBA tile (2r x 2r) with a radial gradient from its centre."""
    r = max(int(round(r)), 2)
    s = 2 * r
    yy, xx = np.ogrid[0:s, 0:s]
    d = np.clip(np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r, 0, 1)
    pos = np.array([st[0] for st in stops], dtype=float)
    cols = np.array([st[1] for st in stops], dtype=float)
    arr = np.empty((s, s, 4))
    for ch in range(4):
        arr[..., ch] = np.interp(d, pos, cols[:, ch])
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def _quad(p0, p1, p2, steps=9):
    ts = np.linspace(0, 1, steps)
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in ts]


def _paste_masked(base, layer, poly):
    """Opaque paste of *layer* (RGBA) into *base* clipped to polygon *poly*."""
    mask = Image.new("L", base.size, 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    base.paste(layer, (0, 0), mask)
    return mask


def _clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


# ----------------------------------------------------------------------
# fonts (bundled DejaVu via matplotlib; falls back gracefully)
# ----------------------------------------------------------------------
def _load_fonts():
    try:
        import matplotlib
        d = os.path.join(os.path.dirname(matplotlib.__file__),
                         "mpl-data", "fonts", "ttf")
    except Exception:
        d = ""

    def T(name, size):
        for p in (os.path.join(d, name), name):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
        return ImageFont.load_default()

    return {
        "key":  T("DejaVuSansMono.ttf", 11),
        "val":  T("DejaVuSansMono.ttf", 13),
        "band": T("DejaVuSans-Bold.ttf", 14),
    }


_FONTS = _load_fonts()

# synoptic-specific colours (from the web console)
_SHELL_L, _SHELL_M, _SHELL_R = "#202f3d", "#26384a", "#1a2836"
_SHELL_EDGE = "#3a4f62"
_FAINT = "#5F7789"


class SynopticCanvas(tk.Canvas):
    def __init__(self, master, width=560, height=380):
        super().__init__(master, width=width, height=height, bg=C.panel,
                         highlightthickness=0, bd=0)
        self._heat = None
        self._idx = 0
        self._t = 0
        self._photo = None
        self._imgid = None
        self.bind("<Configure>", self._on_configure)

    def _on_configure(self, _e):
        if self._heat is not None:
            self.render(self._heat, self._idx)

    # ------------------------------------------------------------------
    def render(self, heat, idx):
        self._heat, self._idx = heat, idx
        W = self.winfo_width() or int(self["width"])
        H = self.winfo_height() or int(self["height"])
        if W < 60 or H < 60:
            return
        col = heat.col
        i = idx
        lvl = int(heat.lvl[i])

        def v(name, dflt=0.0):
            try:
                x = float(col[name][i])
                return dflt if x != x else x
            except Exception:
                return dflt

        img = Image.new("RGBA", (W, H), _rgba(C.panel))
        d = ImageDraw.Draw(img, "RGBA")

        cx = W / 2.0
        vessel_top, vessel_bot = 42, H - 30
        vh = vessel_bot - vessel_top
        # keep the characteristic BOF barrel proportion whatever the panel size
        vessel_w = min(W * 0.52, vh * 0.80, 300)
        lx, rx = cx - vessel_w / 2, cx + vessel_w / 2
        mouth_w, mouth_y = vessel_w * 0.42, vessel_top

        # ---- vessel body: mouth -> conical shoulders -> barrel -> dished bottom
        qL = _quad((lx, vessel_bot - 30), (lx, vessel_bot),
                   (cx - vessel_w * 0.28, vessel_bot))
        qR = _quad((cx + vessel_w * 0.28, vessel_bot), (rx, vessel_bot),
                   (rx, vessel_bot - 30))
        vessel = ([(cx - mouth_w / 2, mouth_y), (lx, mouth_y + 46),
                   (lx, vessel_bot - 30)] + qL +
                  [(cx + vessel_w * 0.28, vessel_bot)] + qR +
                  [(rx, mouth_y + 46), (cx + mouth_w / 2, mouth_y)])
        shell = _grad_axis(W, H, lx, rx,
                           [(0.0, _rgba(_SHELL_L)), (0.5, _rgba(_SHELL_M)),
                            (1.0, _rgba(_SHELL_R))], axis="x")
        _paste_masked(img, shell, vessel)
        d.line(vessel + [vessel[0]], fill=_rgba(_SHELL_EDGE), width=2, joint="curve")

        # ---- interior geometry
        inL, inR = lx + 12, rx - 12
        inner_bot = vessel_bot - 12
        slag_frac = _clamp((v("slagWt", 2000) - 2000) / (14000 - 2000))
        bath_h = (inner_bot - (mouth_y + 70)) * 0.52
        slag_h = 12 + slag_frac * 44
        bath_top = inner_bot - bath_h
        slag_top = bath_top - slag_h

        # ---- molten bath (rounded pool) with reaction-driven colour + glow
        reaction = _clamp(v("dCdt") / 10.0)
        pr = 14
        pool = ([(inL, bath_top), (inR, bath_top), (inR, inner_bot - pr)] +
                _quad((inR, inner_bot - pr), (inR, inner_bot), (inR - pr, inner_bot)) +
                [(inL + pr, inner_bot)] +
                _quad((inL + pr, inner_bot), (inL, inner_bot), (inL, inner_bot - pr)))
        bath = _grad_axis(W, H, bath_top, inner_bot,
                          [(0.0, _mix(_rgba("#ff8a2a"), _rgba("#ff5a1a"), reaction)),
                           (1.0, _rgba("#b83c10"))], axis="y")
        _paste_masked(img, bath, pool)
        gr = vessel_w * 0.6
        glow = _radial_tile(gr, [(0.0, _rgba("#ffb43c", int(38 + reaction * 90))),
                                 (1.0, _rgba("#ff7814", 0))])
        img.alpha_composite(glow, dest=(int(cx - gr), int(bath_top - gr)))

        # ---- slag layer
        if lvl == 2:                                    # dry / crusted
            d.rectangle([inL, slag_top, inR, slag_top + slag_h],
                        fill=_rgba("#6b7b88"), outline=_rgba("#566572"))
            for c in range(5):
                xc = inL + (inR - inL) * (c + 0.5) / 5
                d.line([(xc, slag_top + 2), (xc + 4, slag_top + slag_h - 2)],
                       fill=_rgba("#4a5763"), width=1)
        else:                                           # foaming slag
            sg = _grad_axis(W, H, slag_top, slag_top + slag_h,
                            [(0.0, _rgba("#d98a3d")), (1.0, _rgba("#a85f28"))],
                            axis="y")
            _paste_masked(img, sg, [(inL, slag_top), (inR, slag_top),
                                    (inR, slag_top + slag_h), (inL, slag_top + slag_h)])
            nb = int(round(10 + slag_frac * 22))
            bub = _rgba("#ffe1aa", 180) if lvl != 1 else _rgba("#ffd68c", 140)
            for b in range(nb):
                seed = b * 97.13 + i * 0.6
                bx = inL + (math.sin(seed) * 0.5 + 0.5) * (inR - inL)
                by = slag_top + 3 + (math.cos(seed * 1.7) * 0.5 + 0.5) * (slag_h - 6)
                br = 1.4 + (math.sin(seed * 2.3) * 0.5 + 0.5) * 2.6
                d.ellipse([bx - br, by - br, bx + br, by + br], fill=bub)

        # ---- lance
        ht_frac = _clamp((v("lanceHt", 240) - 150) / (320 - 150))
        tip_y = slag_top - 18 - ht_frac * ((slag_top - (mouth_y + 20)) - 8)
        tip_y = max(tip_y, mouth_y + 12)
        lw = max(12, vessel_w * 0.055)
        d.rectangle([cx - lw / 2, mouth_y - 34, cx + lw / 2, tip_y],
                    fill=_rgba("#8fa3b4"))
        d.rectangle([cx - lw / 2, mouth_y - 34, cx - lw / 2 + 3, tip_y],
                    fill=_rgba("#b9c8d5"))
        d.polygon([(cx - lw / 2, tip_y), (cx + lw / 2, tip_y), (cx, tip_y + 8)],
                  fill=_rgba("#5f7385"))

        # ---- O2 jet cone
        jet_top, jet_bot = tip_y + 8, bath_top + 2
        jet_poly = [(cx - 3, jet_top), (cx + 3, jet_top),
                    (cx + 20, jet_bot), (cx - 20, jet_bot)]
        jet = _grad_axis(W, H, jet_top, jet_bot,
                         [(0.0, _rgba("#ffb020", 38)), (1.0, _rgba("#ff7a18", 140))],
                         axis="y")
        jmask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(jmask).polygon(jet_poly, fill=255)
        ja = ImageChops.multiply(jet.getchannel("A"), jmask)
        jet.putalpha(ja)
        img.alpha_composite(jet)

        # ---- fire spot
        fr = 26
        fire = _radial_tile(fr, [(0.0, _rgba("#fff0be", 240)),
                                 (0.4, _rgba("#ffb43c", 178)),
                                 (1.0, _rgba("#ff7814", 0))])
        img.alpha_composite(fire, dest=(int(cx - fr), int(bath_top - fr)))

        # ---- waste-gas plume + post-combustion glow at the mouth
        gas_frac = _clamp((v("wgMouthMin", 500) - 500) / (1400 - 500))
        pcr_frac = _clamp(v("pcrActual") / 8.0)
        if pcr_frac > 0.02:
            pr2 = 32
            ring = _radial_tile(pr2, [(0.0, _rgba("#ff9a3d",
                                                  int(50 + pcr_frac * 128))),
                                      (1.0, _rgba("#ff9a3d", 0))])
            img.alpha_composite(ring, dest=(int(cx - pr2), int(mouth_y - pr2)))
        pl = int(round(6 + gas_frac * 10))
        for k in range(pl):
            t = k / max(pl, 1)
            ph = (t + self._t * 0.02) % 1
            yy = mouth_y - 8 - ph * 34
            spread = 6 + ph * (14 + gas_frac * 20)
            a = int((1 - ph) * (13 + gas_frac * 36))
            ox = math.sin((ph + k) * 3) * spread * 0.3
            d.ellipse([cx + ox - spread, yy - spread * 0.6,
                       cx + ox + spread, yy + spread * 0.6],
                      fill=_rgba("#96afc3", a))

        # ---- callout labels
        self._label(d, inR + 16, tip_y, "LANCE", f"{v('lanceHt'):.0f} cm", "#8fa3b4")
        self._label(d, inR + 16, (slag_top + bath_top) / 2, "SLAG",
                    f"{v('slagWt') / 1000:.1f} t  V={v('basicity'):.2f}",
                    "#8aa0b0" if lvl == 2 else "#d98a3d")
        self._label(d, inR + 16, bath_top + bath_h * 0.6, "BATH",
                    f"C {v('cBath'):.2f}%  FeO {v('feoPct'):.1f}%", "#ff9a4d")
        self._label(d, inL - 16, mouth_y + 8, "PCR", f"{v('pcrActual'):.1f}%",
                    "#ff9a3d", right=True)
        self._label(d, inL - 16, mouth_y + 42, "GAS",
                    f"{v('wgMouthMin'):.0f} NM3/min", "#33D3E3", right=True)

        # ---- state banner
        txt = ("DRY / SLOPPING RISK" if lvl == 2 else
               "WATCH \u2014 foam thinning" if lvl == 1 else "FOAMY \u2014 stable")
        d.text((cx, H - 14), txt, fill=level_colour(lvl), font=_FONTS["band"],
               anchor="mm")

        self._t += 1
        self._photo = ImageTk.PhotoImage(img)
        if self._imgid is None:
            self._imgid = self.create_image(0, 0, anchor="nw", image=self._photo)
        else:
            self.itemconfig(self._imgid, image=self._photo)

    # ------------------------------------------------------------------
    def _label(self, d, x, y, k, val, col, right=False):
        kf, vf = _FONTS["key"], _FONTS["val"]
        if right:
            try:
                kw = d.textlength(k, font=kf)
                vw = d.textlength(val, font=vf)
            except Exception:
                kw = vw = 0
            d.text((x - kw, y - 15), k, fill=_rgba(_FAINT), font=kf)
            d.text((x - vw, y - 1), val, fill=_rgba(col), font=vf)
        else:
            d.text((x, y - 15), k, fill=_rgba(_FAINT), font=kf)
            d.text((x, y - 1), val, fill=_rgba(col), font=vf)


class RiskGauge(tk.Canvas):
    """Semicircular needle gauge for the composite risk score (0..100)."""
    def __init__(self, master, width=230, height=138):
        super().__init__(master, width=width, height=height, bg=C.panel,
                         highlightthickness=0)

    def render(self, score, watch, risk, level):
        self.delete("all")
        W = self.winfo_width() or int(self["width"])
        H = self.winfo_height() or int(self["height"])
        cx, cy = W / 2, H - 14
        rad = min(W / 2 - 16, H - 28)

        def arc(fromV, toV, col, width):
            a0 = 180 - 180 * (fromV / 100)
            extent = -180 * ((toV - fromV) / 100)
            self.create_arc(cx - rad, cy - rad, cx + rad, cy + rad, start=a0,
                            extent=extent, style="arc", outline=col, width=width)
        arc(0, watch, "#243342", 13)
        arc(watch, risk, "#5a4a1e", 13)
        arc(risk, 100, "#5a2222", 13)
        c = level_colour(level)
        vv = _clamp(score, 0, 100)
        arc(0, vv, c, 13)
        ang = math.radians(180 - 180 * (vv / 100))
        self.create_line(cx, cy, cx + math.cos(ang) * (rad - 5),
                         cy - math.sin(ang) * (rad - 5), fill=c, width=3)
        self.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill=c, outline="")
