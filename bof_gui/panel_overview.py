"""Overview (dashboard) tab: converter synoptic + operator advisory on the
left; nine live KPI tiles and the Live-Trend strip on the right.  Everything
is redrawn from the single controller position, so it animates in lock-step
with every other screen."""
from __future__ import annotations
import tkinter as tk
from .theme import C, level_colour
from .widgets import Card, KPI, Advice
from .synoptic import SynopticCanvas
from .charts import BlitChart, draw_strip


class OverviewPanel(tk.Frame):
    def __init__(self, master, heat, controller):
        super().__init__(master, bg=C.bg)
        self.heat = heat; self.ctl = controller

        self.grid_columnconfigure(0, weight=1, uniform="c")
        self.grid_columnconfigure(1, weight=1, uniform="c")
        self.grid_rowconfigure(0, weight=1)

        # ---- left column: synoptic + advisory ----
        left = tk.Frame(self, bg=C.bg); left.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        syn_card = Card(left, "Converter Synoptic", note="Live")
        syn_card.pack(fill="both", expand=True)
        self.syn = SynopticCanvas(syn_card.body, height=340)
        self.syn.pack(fill="both", expand=True)
        legend = tk.Frame(syn_card.body, bg=C.panel); legend.pack(fill="x", pady=(8, 0))
        for sw, txt in [(C.syn_fire, "O\u2082 jet / fire spot"), (C.syn_foam, "Foamy slag"),
                        (C.syn_dry, "Dry / crusted slag"), (C.syn_glow, "Post-combustion glow")]:
            chip = tk.Frame(legend, bg=C.panel); chip.pack(side="left", padx=(0, 12))
            tk.Frame(chip, bg=sw, width=11, height=11).pack(side="left", padx=(0, 4))
            tk.Label(chip, text=txt, bg=C.panel, fg=C.ink_dim, font=C.sans_s).pack(side="left")

        adv_card = Card(left, "Operator Advisory"); adv_card.pack(fill="x", pady=(12, 0))
        self.advice = Advice(adv_card.body, big=True); self.advice.pack(fill="x")

        # ---- right column: KPIs + strip ----
        right = tk.Frame(self, bg=C.bg); right.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        kwrap = tk.Frame(right, bg=C.bg); kwrap.pack(fill="x")
        for c in range(3):
            kwrap.grid_columnconfigure(c, weight=1, uniform="k")
        self.kpi = {}
        specs = [
            ("kC", "Carbon in bath", "%", True), ("kSi", "Silicon in bath", "%", False),
            ("kT", "Decarb rate dC/dt", "kg/s", False),
            ("kFeO", "FeO in slag", "%", False), ("kB", "Basicity (V)", "", False),
            ("kSlag", "Slag weight", "t", False),
            ("kPCR", "Actual PCR", "%", True), ("kRel", "Relative PCR", "", False),
            ("kWG", "Waste-gas @ mouth", "NM\u00b3/min", False),
        ]
        for n, (key, lab, unit, acc) in enumerate(specs):
            k = KPI(kwrap, lab, unit, accent=acc)
            k.grid(row=n // 3, column=n % 3, sticky="nsew", padx=3, pady=3)
            self.kpi[key] = k

        strip_card = Card(right, "Live Trend \u2014 Post-Combustion & Slag Signals",
                          note="x: oxygen blown (NM\u00b3)")
        strip_card.pack(fill="both", expand=True, pady=(9, 0))
        self.strip = BlitChart(strip_card.body, heat, draw_strip, height=2.9)
        self.strip.widget.pack(fill="both", expand=True)
        leg = tk.Frame(strip_card.body, bg=C.panel); leg.pack(fill="x", pady=(4, 0))
        for col, txt in [(C.t_relpcr, "Rel-PCR (sm.)"), (C.t_pcr, "PCR \u00f715"),
                         (C.t_gas, "Gas \u00f71000"), (C.t_lance, "Lance \u00f7300"),
                         (C.t_feo, "%FeO \u00f740")]:
            chip = tk.Frame(leg, bg=C.panel); chip.pack(side="left", padx=(0, 10))
            tk.Frame(chip, bg=col, width=11, height=11).pack(side="left", padx=(0, 4))
            tk.Label(chip, text=txt, bg=C.panel, fg=col, font=("Segoe UI", 8)).pack(side="left")
        # scrub slider
        self.scrub = tk.Scale(strip_card.body, from_=0, to=1000, orient="horizontal",
                              showvalue=False, bg=C.panel, troughcolor=C.inset,
                              highlightthickness=0, sliderrelief="flat", bd=0,
                              activebackground=C.hot, sliderlength=22, width=12,
                              command=self._on_scrub)
        self.scrub.pack(fill="x", pady=(6, 0))
        self._scrubbing = False
        # the Scale's command fires asynchronously (during update()), so a flag
        # set around a programmatic .set() is already cleared by the time it
        # runs.  Track real mouse interaction instead: programmatic .set() never
        # generates Button events, so playback cannot trigger a scrub.
        self._user_drag = False
        self.scrub.bind("<Button-1>", lambda e: setattr(self, "_user_drag", True))
        self.scrub.bind("<ButtonRelease-1>",
                        lambda e: setattr(self, "_user_drag", False))

        controller.subscribe(self.on_frame)

    def build_charts(self):
        self.strip.build()

    def _on_scrub(self, val):
        if not self._user_drag:
            return
        self.ctl.scrub_to(float(val) / 1000.0)

    def on_frame(self, i):
        h = self.heat; col = h.col
        self.syn.render(h, i)
        self.strip.on_frame(i)
        lvl = int(h.lvl[i])

        def g(name, d=0.0):
            v = float(col[name][i]); return d if v != v else v
        self.kpi["kC"].set(f"{g('cBath'):.2f}", g('cBath') / 4.4)
        self.kpi["kSi"].set(f"{g('siBath'):.3f}", g('siBath') / 0.51)
        self.kpi["kT"].set(f"{g('dCdt'):.2f}", g('dCdt') / 12.0)
        feo = g('feoPct')
        self.kpi["kFeO"].set(f"{feo:.1f}", feo / 40.0,
                             colour=(C.alarm if feo < 8 else C.warn if feo < 14 else C.ink))
        self.kpi["kB"].set(f"{g('basicity'):.2f}", g('basicity') / 4.0)
        self.kpi["kSlag"].set(f"{g('slagWt')/1000:.1f}", (g('slagWt') - 2000) / 12000.0)
        self.kpi["kPCR"].set(f"{g('pcrActual'):.1f}", g('pcrActual') / 8.0)
        self.kpi["kRel"].set(f"{g('relPCRsm'):.2f}", g('relPCRsm') / 0.6)
        self.kpi["kWG"].set(f"{g('wgMouthMin'):.0f}", g('wgMouthMin') / 1300.0)

        self._set_advice(lvl)
        if not self._scrubbing:
            self._scrubbing = True
            self.scrub.set(int(round(i / max(1, h.n - 1) * 1000)))
            self._scrubbing = False

    def _set_advice(self, lvl):
        wc = self.heat.watch_cum()
        wtxt = f"Advised: raise lance at ~{wc:.0f} NM\u00b3 O\u2082" if wc else ""
        if lvl == 0:
            self.advice.set(0, "Slag foaming normally",
                            "Post-combustion and FeO are in the healthy band. "
                            "No corrective action required.", "")
        elif lvl == 1:
            self.advice.set(1, "Foam thinning \u2014 stage the correction",
                            "Relative PCR is falling and FeO is dropping. "
                            "Prepare to raise the lance.", wtxt)
        else:
            self.advice.set(2, "Dry / slopping risk",
                            "Slag is losing FeO and the foam is collapsing. Raise the "
                            "lance now; trim oxygen flow if spitting continues.", wtxt)
