"""
BOF Control Suite -- desktop application shell.

One window, one global playback position.  The header transport drives a single
PlaybackController; every screen subscribes and advances in lock-step, exactly
like the single-DOM web console.  The left rail switches the active panel; the
charts on a panel are built lazily the first time that panel is shown so their
blit backgrounds capture at the correct size.

Cross-panel handoffs:
  * Model tab  -> apply parameters   : recompute the whole heat, rebuild charts
  * Charge tab -> set blow target     : draw the O2 setpoint on every chart
  * Data tab   -> load / reload heat  : rebuild everything
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import theme
from .theme import C, level_colour
from .engine_bridge import Heat, Charge
from .controller import PlaybackController, SPEEDS

from .panel_overview import OverviewPanel
from .panel_charge import ChargePanel
from .panel_charts import ChartsPanel
from .panel_dry import DryBlowPanel
from .panel_model import ModelPanel
from .panel_data import DataPanel
from .panel_validation import ValidationPanel
from .panel_help import HelpPanel

# The charts embed FigureCanvasTkAgg directly, so the process-wide matplotlib
# backend is irrelevant to rendering - we only need the chart styling applied.
theme.apply_mpl_rc()

try:
    from bof_control_model import __version__ as ENGINE_VERSION
except Exception:            # pragma: no cover
    ENGINE_VERSION = "?"

APP_VERSION = "1.0.0"

# rail entries: (key, label)
NAV = [
    ("over",  "Overview"),
    ("charge", "Charge"),
    ("charts", "Charts"),
    ("dry",   "Dry blow"),
    ("model", "Model"),
    ("data",  "Data"),
    ("help",  "Help"),
    ("valid", "Validation"),
]

LEVEL_NAME = ("STABLE", "WATCH", "RISK")
PLAY_GLYPH, PAUSE_GLYPH = "\u25b6", "\u23f8"


class BOFApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BOF Control Suite \u2014 Converter Console  \u00b7  "
                   "Extractmet Private Limited")
        self.configure(bg=C.bg)
        self.geometry("1360x860")
        self.minsize(1120, 720)
        theme.style_ttk(self)

        # ---- engine / state --------------------------------------------
        self.heat = Heat()
        self.charge = Charge()
        self.controller = PlaybackController(self, self.heat)
        self.blow_target = None
        self._built_panels = set()

        # ---- layout scaffold -------------------------------------------
        self._build_header()
        body = tk.Frame(self, bg=C.bg)
        body.pack(fill="both", expand=True)
        self._build_statusbar()               # pack status bar before content
        self._build_rail(body)
        self.content = tk.Frame(body, bg=C.bg)
        self.content.pack(side="left", fill="both", expand=True, padx=12, pady=10)

        # ---- panels ----------------------------------------------------
        self.p_over = OverviewPanel(self.content, self.heat, self.controller)
        self.p_charge = ChargePanel(self.content, self.charge, self.on_set_target)
        self.p_charts = ChartsPanel(self.content, self.heat, self.controller)
        self.p_dry = DryBlowPanel(self.content, self.heat, self.controller)
        self.p_model = ModelPanel(self.content, self.heat,
                                  self.on_model_apply, self.on_risk_apply)
        self.p_data = DataPanel(self.content, self.heat, self.controller, self)
        self.p_help = HelpPanel(self.content)
        self.p_valid = ValidationPanel(self.content, self.heat)
        self.panels = {
            "over": self.p_over, "charge": self.p_charge, "charts": self.p_charts,
            "dry": self.p_dry, "model": self.p_model, "data": self.p_data,
            "help": self.p_help, "valid": self.p_valid,
        }

        # ---- transport wiring ------------------------------------------
        self.controller.subscribe(self._on_frame)          # header clock/pill
        self.controller.on_playstate(self._on_playstate)

        # keyboard shortcuts (match the web console)
        self.bind_all("<space>", lambda e: self._space(e))
        self.bind("<Left>", lambda e: self.controller.step(-1))
        self.bind("<Right>", lambda e: self.controller.step(1))
        self.bind("<Home>", lambda e: self.controller.reset())

        self.current = None
        self._show("over")
        # render frame 0 everywhere, then build the first panel's charts
        self.controller.refresh()
        self.after(140, lambda: self._ensure_charts("over"))
        self.protocol("WM_DELETE_WINDOW", self._quit)

    # ==================================================================
    #  header  (logo + title + status pill + transport + speed)
    # ==================================================================
    def _build_header(self):
        h = tk.Frame(self, bg=C.panel, height=66,
                     highlightbackground=C.line, highlightthickness=1)
        h.pack(fill="x", side="top")
        h.pack_propagate(False)

        # -- brand / logo slot --
        brand = tk.Frame(h, bg=C.panel)
        brand.pack(side="left", padx=(16, 10), pady=8)
        logo = tk.Frame(brand, bg=C.hot_soft, highlightbackground=C.hot,
                        highlightthickness=1)
        logo.pack(side="left", padx=(0, 12))
        tk.Label(logo, text="EXTRACTMET", bg=C.hot_soft, fg=C.hot,
                 font=("Segoe UI Semibold", 11)).pack(padx=10, pady=(4, 0))
        tk.Label(logo, text="PRIVATE  LIMITED", bg=C.hot_soft, fg=C.ink_dim,
                 font=("Segoe UI", 7)).pack(padx=10, pady=(0, 4))
        titles = tk.Frame(brand, bg=C.panel)
        titles.pack(side="left")
        tk.Label(titles, text="BOF Control Suite", bg=C.panel, fg=C.ink,
                 font=C.h1).pack(anchor="w")
        tk.Label(titles, text="Integrated static + dynamic converter control",
                 bg=C.panel, fg=C.ink_dim, font=C.sans_s).pack(anchor="w")

        # -- transport cluster (right) --
        cluster = tk.Frame(h, bg=C.panel)
        cluster.pack(side="right", padx=(10, 16))

        # status pill
        pill = tk.Frame(cluster, bg=C.ok_soft, highlightbackground=C.ok,
                        highlightthickness=1)
        pill.pack(side="left", padx=(0, 14))
        self.pill_dot = tk.Frame(pill, bg=C.ok, width=10, height=10)
        self.pill_dot.pack(side="left", padx=(9, 6), pady=10)
        pill_txt = tk.Frame(pill, bg=C.ok_soft)
        pill_txt.pack(side="left", padx=(0, 12), pady=5)
        self.pill_main = tk.Label(pill_txt, text="STABLE", bg=C.ok_soft, fg=C.ok,
                                  font=C.sans_b)
        self.pill_main.pack(anchor="w")
        self.pill_sub = tk.Label(pill_txt, text="Si-blow", bg=C.ok_soft,
                                 fg=C.ink_dim, font=C.sans_s)
        self.pill_sub.pack(anchor="w")
        self._pill = pill

        # clock / oxygen
        clockbox = tk.Frame(cluster, bg=C.inset, highlightbackground=C.line,
                            highlightthickness=1)
        clockbox.pack(side="left", padx=(0, 14))
        self.clock = tk.Label(clockbox, text="t 00:00", bg=C.inset, fg=C.ink,
                              font=C.mono_b)
        self.clock.pack(side="left", padx=(10, 8), pady=6)
        self.o2lab = tk.Label(clockbox, text="O\u2082 0 NM\u00b3", bg=C.inset,
                              fg=C.hot2, font=C.mono)
        self.o2lab.pack(side="left", padx=(0, 10), pady=6)

        # transport buttons
        tb = tk.Frame(cluster, bg=C.panel)
        tb.pack(side="left")
        ttk.Button(tb, text="\u21ba", width=3, style="Trans.TButton",
                   command=self.controller.reset).pack(side="left", padx=2)
        ttk.Button(tb, text="\u276e", width=3, style="Trans.TButton",
                   command=lambda: self.controller.step(-1)).pack(side="left", padx=2)
        self.play_btn = ttk.Button(tb, text=PLAY_GLYPH, width=3,
                                   style="TransPlay.TButton",
                                   command=self.controller.play_pause)
        self.play_btn.pack(side="left", padx=2)
        ttk.Button(tb, text="\u276f", width=3, style="Trans.TButton",
                   command=lambda: self.controller.step(1)).pack(side="left", padx=2)

        # speed selector
        self.speed_var = tk.StringVar(value="50x")
        speeds = [lbl for lbl, _ in SPEEDS]
        sc = ttk.Combobox(cluster, values=speeds, textvariable=self.speed_var,
                          width=5, state="readonly", style="TCombobox")
        sc.pack(side="left", padx=(12, 0))
        sc.bind("<<ComboboxSelected>>", self._on_speed)

    def _on_speed(self, _e):
        for lbl, mult in SPEEDS:
            if lbl == self.speed_var.get():
                self.controller.set_speed(mult)
                break

    def _space(self, event):
        # keep space from toggling the focused button as well
        if isinstance(event.widget, (ttk.Button, tk.Button)):
            return
        self.controller.play_pause()
        return "break"

    # ==================================================================
    #  left navigation rail
    # ==================================================================
    def _build_rail(self, parent):
        rail = tk.Frame(parent, bg=C.bg, width=150,
                        highlightbackground=C.line, highlightthickness=1)
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        tk.Label(rail, text="CONSOLE", bg=C.bg, fg=C.ink_faint,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=16, pady=(14, 6))
        self.rail_btns = {}
        for key, label in NAV:
            b = ttk.Button(rail, text=label, style="Rail.TButton",
                           command=lambda k=key: self._show(k))
            b.pack(fill="x", padx=8, pady=1)
            self.rail_btns[key] = b
        # footer
        foot = tk.Frame(rail, bg=C.bg)
        foot.pack(side="bottom", fill="x", pady=12)
        tk.Label(foot, text=f"engine {ENGINE_VERSION}", bg=C.bg, fg=C.ink_faint,
                 font=C.sans_s).pack(anchor="w", padx=16)
        tk.Label(foot, text=f"app {APP_VERSION}", bg=C.bg, fg=C.ink_faint,
                 font=C.sans_s).pack(anchor="w", padx=16)

    def _show(self, key):
        if key == self.current:
            return
        if self.current is not None:
            self.panels[self.current].pack_forget()
            self.rail_btns[self.current].configure(style="Rail.TButton")
        self.panels[key].pack(fill="both", expand=True)
        self.rail_btns[key].configure(style="RailOn.TButton")
        self.current = key
        self._ensure_charts(key)

    def _ensure_charts(self, key):
        """Build a panel's charts the first time it is shown (correct size)."""
        panel = self.panels[key]
        if key in self._built_panels or not hasattr(panel, "build_charts"):
            return
        self._built_panels.add(key)
        # let geometry settle, then build and paint the current frame
        self.after(60, lambda: (panel.build_charts(), self.controller.refresh()))

    # ==================================================================
    #  bottom status bar
    # ==================================================================
    def _build_statusbar(self):
        bar = tk.Frame(self, bg=C.bg2, height=25,
                       highlightbackground=C.line, highlightthickness=1)
        bar.pack(side="bottom", fill="x")
        bar.pack_propagate(False)
        self.status_left = tk.Label(bar, text="", bg=C.bg2, fg=C.ink_faint,
                                    font=C.sans_s, anchor="w")
        self.status_left.pack(side="left", padx=12)
        tk.Label(bar, text="Space  play/pause   \u00b7   \u2190 / \u2192  step   "
                           "\u00b7   Home  reset", bg=C.bg2, fg=C.ink_faint,
                 font=C.sans_s).pack(side="right", padx=12)
        self._set_status()

    def _set_status(self):
        self.status_left.configure(
            text=f"Heat {self.heat.name}  \u00b7  {self.heat.n} s  \u00b7  "
                 f"engine {ENGINE_VERSION}  \u00b7  app {APP_VERSION}")

    # ==================================================================
    #  per-frame header update
    # ==================================================================
    def _on_frame(self, i):
        h = self.heat
        cum = h.cum_at(i)
        t = float(h.col["procMoment"][i])
        self.clock.configure(text=f"t {int(t)//60:02d}:{int(t)%60:02d}")
        self.o2lab.configure(text=f"O\u2082 {cum:,.0f} NM\u00b3")
        # phase
        si = float(h.col["siBath"][i]); frac = i / max(1, h.n - 1)
        phase = "Si-blow" if si > 0.03 else ("End-blow" if frac > 0.88 else "Main-blow")
        # level -> pill colour
        lvl = int(h.lvl[i])
        col = level_colour(lvl)
        soft = (C.ok_soft, C.warn_soft, C.alarm_soft)[lvl]
        self._pill.configure(bg=soft, highlightbackground=col)
        self.pill_dot.configure(bg=col)
        self.pill_main.configure(text=LEVEL_NAME[lvl], bg=soft, fg=col)
        self.pill_sub.configure(text=phase, bg=soft)
        for w in (self.pill_main.master,):
            w.configure(bg=soft)

    def _on_playstate(self, playing):
        self.play_btn.configure(text=PAUSE_GLYPH if playing else PLAY_GLYPH)

    # ==================================================================
    #  cross-panel handoffs
    # ==================================================================
    def _rebuild_charts(self):
        """Rebuild static trajectories on every built chart-owning panel."""
        for key in ("over", "charts", "dry"):
            if key in self._built_panels:
                self.panels[key].build_charts()

    def _all_charts(self):
        cs = []
        if hasattr(self.p_over, "strip"):
            cs.append(self.p_over.strip)
        cs += list(getattr(self.p_charts, "charts", {}).values())
        if hasattr(self.p_dry, "chart"):
            cs.append(self.p_dry.chart)
        return cs

    def on_model_apply(self):
        """Model tab already recomputed the heat; refresh every view."""
        # a shorter/longer series can leave idx past the end
        self.controller.idx = min(self.controller.idx, self.heat.n - 1)
        self._rebuild_charts()
        self.p_valid.run()
        self.p_data._populate()
        if hasattr(self.p_dry, "_update_summary"):
            self.p_dry._update_summary()
        self.controller.refresh()

    def on_risk_apply(self):
        """Model tab already re-scored risk; refresh the dry-blow views."""
        if "dry" in self._built_panels:
            self.p_dry.rebuild()
        self.controller.refresh()

    def on_set_target(self, o2: float):
        """Charge tab: publish the oxygen setpoint on every chart."""
        self.blow_target = o2
        for ch in self._all_charts():
            ch.target_x = o2
            if getattr(ch, "_built", False):
                ch.build()
        self.o2lab.configure(text=f"O\u2082 {self.heat.cum_at(self.controller.idx):,.0f}"
                                  f" / {o2:,.0f} NM\u00b3")
        self.controller.refresh()
        # surface the setpoint on the overview
        self._show("charts")

    def on_heat_reloaded(self):
        """Data tab loaded a new heat -> rebuild the world."""
        for ch in self._all_charts():
            ch.target_x = self.blow_target
        self._rebuild_charts()
        self.p_valid.run()
        if hasattr(self.p_dry, "_update_summary"):
            self.p_dry._update_summary()
        self._set_status()
        self.controller.reset()

    # ------------------------------------------------------------------
    def _quit(self):
        try:
            self.controller.pause()
            if hasattr(self.p_help, "unbind_wheel"):
                self.p_help.unbind_wheel()
        finally:
            self.destroy()


def main():
    app = BOFApp()
    app.mainloop()


if __name__ == "__main__":
    main()
