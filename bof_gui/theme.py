"""
Colour theme and styling for the BOF Control Suite desktop application.

Palette and data-trace colours are matched EXACTLY to the reference HTML
console (BOF_Integrated_Control_Model_v2.html :root variables) so that the
desktop and web front-ends are visually identical.
"""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk


class C:
    # ---- core surfaces (exact HTML :root) ----
    bg        = "#0E1620"
    bg2       = "#0A111A"
    panel     = "#16202C"
    panel2    = "#1B2836"
    inset     = "#111A24"
    line      = "#2A3947"
    line2     = "#33475A"
    # ---- ink ----
    ink       = "#E9F1F8"
    ink_dim   = "#93A8BA"
    ink_faint = "#5F7789"
    # ---- accents ----
    hot       = "#FF7A18"
    hot2      = "#FFB020"
    hot_soft  = "#2A2016"     # flat approx of rgba(255,122,24,.14) on bg
    ok        = "#33D69A"
    warn      = "#FFC24B"
    alarm     = "#FF5252"
    ok_soft   = "#16281F"
    warn_soft = "#2A2415"
    alarm_soft= "#2A1717"

    # ---- data trace colours (matched to the source figures) ----
    t_relpcr  = "#5B8CFF"
    t_lance   = "#E85CE8"
    t_gas     = "#33D3E3"
    t_pcr     = "#FF6B6B"
    t_lime    = "#A6E24B"
    t_cao     = "#FF7A4A"
    t_sio2    = "#A6D95A"
    t_feo     = "#8C6BFF"
    t_slag    = "#33C6E3"
    t_c       = "#FF6B6B"
    t_si      = "#5B9BFF"

    # ---- synoptic-specific ----
    syn_fire      = "#FF7A18"
    syn_foam      = "#c9772f"
    syn_dry       = "#6b7b88"
    syn_glow      = "#ff9a3d"
    syn_vessel    = "#22333f"
    syn_shell     = "#3a4b58"
    syn_lance     = "#8fa3b4"

    # ---- fonts ----
    mono  = ("Consolas", 10)
    mono_s= ("Consolas", 9)
    mono_b= ("Consolas", 11, "bold")
    sans  = ("Segoe UI", 10)
    sans_s= ("Segoe UI", 9)
    sans_b= ("Segoe UI", 10, "bold")
    h1    = ("Segoe UI Semibold", 15)
    h2    = ("Segoe UI Semibold", 13)
    h3    = ("Segoe UI Semibold", 11)
    big   = ("Consolas", 30, "bold")
    kpinum= ("Consolas", 21, "bold")


def level_colour(lvl: int) -> str:
    return (C.ok, C.warn, C.alarm)[int(lvl)]


def apply_mpl_rc():
    """Configure matplotlib to match the console's chart styling."""
    import matplotlib as mpl
    mpl.rcParams.update({
        "figure.facecolor":  C.panel,
        "axes.facecolor":    C.inset,
        "savefig.facecolor": C.panel,
        "axes.edgecolor":    C.line,
        "axes.labelcolor":   C.ink_dim,
        "axes.grid":         True,
        "grid.color":        C.line,
        "grid.linewidth":    0.6,
        "grid.alpha":        0.55,
        "xtick.color":       C.ink_faint,
        "ytick.color":       C.ink_faint,
        "text.color":        C.ink,
        "font.family":       "monospace",
        "font.monospace":    ["Consolas", "DejaVu Sans Mono", "Courier New", "monospace"],
        "font.size":         10.0,
        "axes.labelsize":    10.5,
        "xtick.labelsize":   9.5,
        "ytick.labelsize":   9.5,
        "axes.titlesize":    9.5,
        "axes.titlecolor":   C.ink,
        "lines.linewidth":   2.0,
        "lines.antialiased": True,
        "figure.dpi":        100,
    })


def style_ttk(root: tk.Misc):
    """Set up a dark ttk theme approximating the console."""
    st = ttk.Style(root)
    try:
        st.theme_use("clam")
    except tk.TclError:
        pass
    st.configure(".", background=C.bg, foreground=C.ink,
                 fieldbackground=C.inset, bordercolor=C.line,
                 lightcolor=C.line, darkcolor=C.bg2, font=C.sans)
    st.configure("TFrame", background=C.bg)
    st.configure("Panel.TFrame", background=C.panel)
    st.configure("Inset.TFrame", background=C.inset)
    st.configure("TLabel", background=C.bg, foreground=C.ink)
    st.configure("Dim.TLabel", background=C.bg, foreground=C.ink_dim, font=C.sans_s)
    st.configure("PanelDim.TLabel", background=C.panel, foreground=C.ink_dim, font=C.sans_s)
    st.configure("Panel.TLabel", background=C.panel, foreground=C.ink)
    st.configure("H1.TLabel", background=C.bg, foreground=C.ink, font=C.h1)
    st.configure("H2.TLabel", background=C.panel, foreground=C.ink, font=C.h2)
    st.configure("H3.TLabel", background=C.panel, foreground=C.ink, font=C.h3)

    st.configure("TEntry", fieldbackground=C.inset, foreground=C.ink,
                 insertcolor=C.hot, bordercolor=C.line)
    st.map("TEntry", bordercolor=[("focus", C.hot)])

    st.configure("TCombobox", fieldbackground=C.inset, background=C.panel2,
                 foreground=C.ink, arrowcolor=C.ink_dim, bordercolor=C.line)
    st.map("TCombobox", fieldbackground=[("readonly", C.inset)],
           foreground=[("readonly", C.ink)])

    # buttons
    st.configure("TButton", background=C.panel2, foreground=C.ink,
                 bordercolor=C.line, focuscolor=C.hot, font=C.sans_b, padding=(12, 7))
    st.map("TButton", background=[("active", C.line)], foreground=[("active", C.ink)])
    st.configure("Primary.TButton", background=C.hot, foreground="#160B02",
                 font=C.sans_b, padding=(14, 8))
    st.map("Primary.TButton", background=[("active", C.hot2)])
    st.configure("Ghost.TButton", background=C.panel, foreground=C.ink_dim,
                 padding=(8, 5))
    st.map("Ghost.TButton", background=[("active", C.panel2)],
           foreground=[("active", C.ink)])

    # transport buttons (compact, monospace glyphs)
    st.configure("Trans.TButton", background=C.panel2, foreground=C.ink,
                 font=("Segoe UI", 12), padding=(9, 4), bordercolor=C.line)
    st.map("Trans.TButton", background=[("active", C.line)])
    st.configure("TransPlay.TButton", background=C.hot, foreground="#160B02",
                 font=("Segoe UI", 12, "bold"), padding=(11, 4))
    st.map("TransPlay.TButton", background=[("active", C.hot2)])

    # rail nav
    st.configure("Rail.TButton", background=C.bg, foreground=C.ink_dim,
                 font=C.sans_b, padding=(14, 11), anchor="w", bordercolor=C.bg)
    st.map("Rail.TButton", background=[("active", C.panel)], foreground=[("active", C.ink)])
    st.configure("RailOn.TButton", background=C.panel, foreground=C.hot,
                 font=C.sans_b, padding=(14, 11), anchor="w", bordercolor=C.hot)
    st.map("RailOn.TButton", background=[("active", C.panel)], foreground=[("active", C.hot2)])

    # notebook (used by Data preview table container)
    st.configure("Treeview", background=C.inset, fieldbackground=C.inset,
                 foreground=C.ink, bordercolor=C.line, rowheight=22, font=C.mono_s)
    st.configure("Treeview.Heading", background=C.panel2, foreground=C.ink_dim,
                 font=C.sans_b, relief="flat")
    st.map("Treeview.Heading", background=[("active", C.line)])
    st.map("Treeview", background=[("selected", C.hot_soft)],
           foreground=[("selected", C.ink)])

    st.configure("Vertical.TScrollbar", background=C.panel2, troughcolor=C.bg2,
                 bordercolor=C.bg, arrowcolor=C.ink_dim)
    st.configure("Horizontal.TScrollbar", background=C.panel2, troughcolor=C.bg2,
                 bordercolor=C.bg, arrowcolor=C.ink_dim)
    return st
