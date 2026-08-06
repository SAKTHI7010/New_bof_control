"""Reusable UI widgets styled to match the web console (cards, KPIs, advisory,
signal meters, parameter fields).  Built on raw tk for precise colour control."""
from __future__ import annotations
import tkinter as tk
from .theme import C, level_colour


class Card(tk.Frame):
    """Panel with a header (title + optional note) and a .body frame."""
    def __init__(self, master, title, note=None, **kw):
        super().__init__(master, bg=C.panel, highlightbackground=C.line,
                         highlightthickness=1, bd=0, **kw)
        hd = tk.Frame(self, bg=C.panel)
        hd.pack(fill="x", padx=14, pady=(11, 8))
        tk.Label(hd, text=title, bg=C.panel, fg=C.ink, font=C.h3).pack(side="left")
        self.note_var = tk.StringVar(value=note or "")
        self.note_lbl = tk.Label(hd, textvariable=self.note_var, bg=C.panel,
                                 fg=C.ink_faint, font=C.sans_s)
        if note is not None:
            self.note_lbl.pack(side="right")
        tk.Frame(self, bg=C.line, height=1).pack(fill="x")
        self.body = tk.Frame(self, bg=C.panel)
        self.body.pack(fill="both", expand=True, padx=14, pady=12)

    def set_note(self, txt):
        self.note_var.set(txt)
        if not self.note_lbl.winfo_ismapped():
            self.note_lbl.pack(side="right")


class KPI(tk.Frame):
    """A single KPI tile: label, value + unit, and a fill bar."""
    def __init__(self, master, label, unit="", accent=False):
        super().__init__(master, bg=C.inset, highlightbackground=C.line,
                         highlightthickness=1, bd=0)
        self.accent = accent
        pad = tk.Frame(self, bg=C.inset)
        pad.pack(fill="both", expand=True, padx=11, pady=9)
        tk.Label(pad, text=label, bg=C.inset, fg=C.ink_dim,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        row = tk.Frame(pad, bg=C.inset); row.pack(anchor="w", pady=(3, 5))
        self.val = tk.Label(row, text="\u2014", bg=C.inset,
                            fg=(C.hot if accent else C.ink), font=C.kpinum)
        self.val.pack(side="left")
        if unit:
            tk.Label(row, text=" " + unit, bg=C.inset, fg=C.ink_faint,
                     font=C.sans_s).pack(side="left", anchor="s", pady=(0, 4))
        track = tk.Frame(pad, bg=C.line, height=4)
        track.pack(fill="x")
        track.pack_propagate(False)
        self.bar = tk.Frame(track, bg=(C.hot if accent else C.ink_faint), height=4)
        self.bar.place(relwidth=0.0, relheight=1.0)

    def set(self, text, frac=None, colour=None):
        self.val.configure(text=text)
        if colour:
            self.val.configure(fg=colour)
            self.bar.configure(bg=colour)
        if frac is not None:
            self.bar.place_configure(relwidth=max(0.0, min(1.0, frac)))


class Advice(tk.Frame):
    """Operator-advisory block: coloured icon chip + heading + paragraph + rec."""
    def __init__(self, master, big=True):
        super().__init__(master, bg=C.inset, highlightbackground=C.line,
                         highlightthickness=1, bd=0)
        inner = tk.Frame(self, bg=C.inset)
        inner.pack(fill="both", expand=True, padx=12, pady=11)
        self.icon = tk.Label(inner, text="\u2713", bg=C.ok_soft, fg=C.ok,
                             font=("Segoe UI", 14, "bold"), width=2)
        self.icon.pack(side="left", anchor="n", padx=(0, 10), ipady=4)
        txt = tk.Frame(inner, bg=C.inset); txt.pack(side="left", fill="both", expand=True)
        self.h = tk.Label(txt, text="Slag foaming normally", bg=C.inset, fg=C.ink,
                          font=(("Segoe UI Semibold", 12) if big else ("Segoe UI Semibold", 10)),
                          anchor="w", justify="left")
        self.h.pack(fill="x", anchor="w")
        self.p = tk.Label(txt, text="", bg=C.inset, fg=C.ink_dim,
                          font=(C.sans_s if big else ("Segoe UI", 8)),
                          anchor="w", justify="left", wraplength=430)
        self.p.pack(fill="x", anchor="w", pady=(2, 0))
        self.rec = tk.Label(txt, text="", bg=C.inset, fg=C.hot2,
                            font=("Consolas", 9), anchor="w", justify="left",
                            wraplength=430)
        self.rec.pack(fill="x", anchor="w", pady=(4, 0))

    def set(self, level, heading, para, rec=""):
        c = level_colour(level)
        soft = (C.ok_soft, C.warn_soft, C.alarm_soft)[level]
        glyph = ("\u2713", "\u26a0", "\u26a0")[level]
        self.icon.configure(fg=c, bg=soft, text=glyph)
        self.h.configure(text=heading, fg=c if level else C.ink)
        self.p.configure(text=para)
        self.rec.configure(text=rec)

    def set_wrap(self, w):
        self.p.configure(wraplength=w); self.rec.configure(wraplength=w)


class SignalMeter(tk.Frame):
    """One dry-blow signal chip: name + state dot, value, meter bar, sub-label."""
    def __init__(self, master, name, sub):
        super().__init__(master, bg=C.inset, highlightbackground=C.line,
                         highlightthickness=1, bd=0)
        pad = tk.Frame(self, bg=C.inset); pad.pack(fill="both", expand=True, padx=10, pady=8)
        top = tk.Frame(pad, bg=C.inset); top.pack(fill="x")
        tk.Label(top, text=name, bg=C.inset, fg=C.ink_dim,
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        self.dot = tk.Label(top, text="\u25cf", bg=C.inset, fg=C.ink_faint,
                            font=("Segoe UI", 8))
        self.dot.pack(side="right")
        self.val = tk.Label(pad, text="\u2014", bg=C.inset, fg=C.ink,
                            font=("Consolas", 15, "bold"))
        self.val.pack(anchor="w", pady=(2, 4))
        track = tk.Frame(pad, bg=C.line, height=4); track.pack(fill="x")
        track.pack_propagate(False)
        self.bar = tk.Frame(track, bg=C.ink_faint, height=4)
        self.bar.place(relwidth=0.0, relheight=1.0)
        tk.Label(pad, text=sub, bg=C.inset, fg=C.ink_faint,
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 0))

    def set(self, text, frac, colour):
        self.val.configure(text=text, fg=colour)
        self.dot.configure(fg=colour)
        self.bar.configure(bg=colour)
        self.bar.place_configure(relwidth=max(0.0, min(1.0, frac)))


class Field(tk.Frame):
    """Labelled numeric entry for the Charge / Model tabs."""
    def __init__(self, master, label, sub="", width=12):
        super().__init__(master, bg=C.panel)
        lab = tk.Frame(self, bg=C.panel); lab.pack(fill="x")
        tk.Label(lab, text=label, bg=C.panel, fg=C.ink,
                 font=C.sans_b).pack(side="left")
        if sub:
            tk.Label(lab, text="  " + sub, bg=C.panel, fg=C.ink_faint,
                     font=("Consolas", 8)).pack(side="left")
        self.var = tk.StringVar()
        self.entry = tk.Entry(self, textvariable=self.var, width=width,
                              bg=C.inset, fg=C.ink, insertbackground=C.hot,
                              relief="flat", highlightbackground=C.line,
                              highlightthickness=1, font=C.mono,
                              disabledbackground=C.bg2, disabledforeground=C.ink_faint)
        self.entry.pack(fill="x", pady=(3, 0), ipady=3)

    def set(self, value):
        if isinstance(value, float):
            self.var.set(f"{value:g}")
        else:
            self.var.set(str(value))

    def get_float(self, default=0.0):
        try:
            return float(self.var.get())
        except (ValueError, TypeError):
            return default

    def disable(self):
        self.entry.configure(state="disabled")


class VScroll(tk.Frame):
    """A vertically scrollable region.  Add content to `.inner`.

    Mouse-wheel scrolling is bound only while the pointer is over this widget
    (via <Enter>/<Leave>), so multiple independent scroll areas never fight
    over the global wheel binding.
    """
    def __init__(self, master, bg=None, **kw):
        bg = bg or C.bg
        super().__init__(master, bg=bg, **kw)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.vs = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vs.set)
        self.vs.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self.canvas.bind("<Enter>", self._grab)
        self.canvas.bind("<Leave>", self._release)

    def _grab(self, _e):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.bind_all(seq, self._wheel)

    def _release(self, _e):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.unbind_all(seq)

    def _wheel(self, e):
        if getattr(e, "num", None) == 4:
            self.canvas.yview_scroll(-3, "units")
        elif getattr(e, "num", None) == 5:
            self.canvas.yview_scroll(3, "units")
        else:
            self.canvas.yview_scroll(int(-e.delta / 40), "units")
