"""Dry-Blow / slopping tab: composite risk gauge and five contributing-signal
meters on the left; the risk trajectory with thresholds and predicted window
on the right.  Gauge, meters and cursor advance with the global position."""
from __future__ import annotations
import numpy as np
import tkinter as tk
from .theme import C, level_colour
from .widgets import Card, Advice, SignalMeter
from .synoptic import RiskGauge
from .charts import BlitChart, draw_risk


def _sig_colour(v):
    return C.alarm if v >= 0.66 else C.warn if v >= 0.33 else C.ink_faint


class DryBlowPanel(tk.Frame):
    def __init__(self, master, heat, controller):
        super().__init__(master, bg=C.bg)
        self.heat = heat; self.ctl = controller
        self.grid_columnconfigure(0, weight=4, uniform="d")
        self.grid_columnconfigure(1, weight=6, uniform="d")
        self.grid_rowconfigure(0, weight=1)

        # ---- left: gauge + signal breakdown ----
        left_card = Card(self, "Dry-Blow / Slopping Risk", note="live")
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        gwrap = tk.Frame(left_card.body, bg=C.panel); gwrap.pack(fill="x")
        gcol = tk.Frame(gwrap, bg=C.panel); gcol.pack(side="left")
        self.gauge = RiskGauge(gcol, width=210, height=128); self.gauge.pack()
        self.riskval = tk.Label(gcol, text="0", bg=C.panel, fg=C.ok, font=C.big)
        self.riskval.pack()
        self.risklvl = tk.Label(gcol, text="Stable", bg=C.panel, fg=C.ok, font=C.sans_b)
        self.risklvl.pack()
        rcol = tk.Frame(gwrap, bg=C.panel); rcol.pack(side="left", fill="both",
                                                      expand=True, padx=(12, 0))
        tk.Label(rcol, text="Composite score from five waste-gas signals. Corrective "
                 "action is advised before the score enters the red band.",
                 bg=C.panel, fg=C.ink_dim, font=C.sans_s, wraplength=210,
                 justify="left").pack(anchor="w", pady=(6, 8))
        self.dryrec = Advice(rcol, big=False); self.dryrec.pack(fill="x")
        self.dryrec.set_wrap(200)

        tk.Label(left_card.body, text="Signal breakdown", bg=C.panel, fg=C.ink,
                 font=C.h3).pack(anchor="w", pady=(14, 6))
        srow = tk.Frame(left_card.body, bg=C.panel); srow.pack(fill="both", expand=True)
        for c in range(5):
            srow.grid_columnconfigure(c, weight=1, uniform="s")
        self.sigs = {}
        sigspec = [("rel", "Rel-PCR drop", "fall in \u03b1m/\u03b1c"),
                   ("feo", "Low FeO", "FeO consumed"),
                   ("dos", "\u2212dO_slag/dt", "slag O\u2082 falling"),
                   ("dc", "High dC/dt", "fast decarb"),
                   ("wg", "Gas-flow rise", "@ mouth")]
        for n, (key, name, sub) in enumerate(sigspec):
            sm = SignalMeter(srow, name, sub)
            sm.grid(row=0, column=n, sticky="nsew", padx=2)
            self.sigs[key] = sm

        # ---- right: risk trajectory ----
        right_card = Card(self, "Risk trajectory & predicted dry-blow window",
                          note="score vs oxygen moment")
        right_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self.chart = BlitChart(right_card.body, heat, draw_risk, height=3.8)
        self.chart.widget.pack(fill="both", expand=True)
        leg = tk.Frame(right_card.body, bg=C.panel); leg.pack(fill="x", pady=(3, 0))
        for col, txt in [(C.hot2, "Risk score"), (C.warn, "Watch level"),
                         (C.alarm, "Risk level"), (C.alarm, "Predicted window")]:
            chip = tk.Frame(leg, bg=C.panel); chip.pack(side="left", padx=(0, 10))
            tk.Frame(chip, bg=col, width=11, height=11).pack(side="left", padx=(0, 4))
            tk.Label(chip, text=txt, bg=C.panel, fg=col, font=("Segoe UI", 8)).pack(side="left")
        self.summary = tk.Label(right_card.body, text="", bg=C.inset, fg=C.ink_dim,
                                font=C.sans_s, justify="left", anchor="w", wraplength=560,
                                padx=12, pady=10)
        self.summary.pack(fill="x", pady=(12, 0))
        self._update_summary()
        controller.subscribe(self.on_frame)

    def build_charts(self):
        self.chart.build()

    def rebuild(self):
        self.chart.build()
        self._update_summary()

    def _update_summary(self):
        wc = self.heat.watch_cum(); rc = self.heat.risk_cum()
        if wc is None:
            self.summary.configure(text="Risk stays below the Watch level for the whole "
                                   "heat under the current thresholds.")
        else:
            txt = (f"Earliest advisory to raise the lance at ~{wc:.0f} NM\u00b3 O\u2082.")
            if rc is not None:
                txt += f"  Full dry-blow risk predicted from ~{rc:.0f} NM\u00b3."
            txt += "  Acting at the advisory point pre-empts the collapse."
            self.summary.configure(text=txt)

    def on_frame(self, i):
        h = self.heat
        self.chart.on_frame(i)
        score = float(h.score[i]); lvl = int(h.lvl[i]); c = level_colour(lvl)
        self.gauge.render(score, h.risk_params["watch"], h.risk_params["risk"], lvl)
        self.riskval.configure(text=f"{score:.0f}", fg=c)
        self.risklvl.configure(text=("Stable", "Watch", "Risk")[lvl], fg=c)
        sig = h.risk["signals"]; col = h.col

        def gv(name, d=0.0):
            v = float(col[name][i]); return d if v != v else v
        self.sigs["rel"].set(f"{gv('relPCRsm'):.2f}", float(sig["rel"][i]),
                             _sig_colour(sig["rel"][i]))
        self.sigs["feo"].set(f"{gv('feoPct'):.1f}%", float(sig["feo"][i]),
                             _sig_colour(sig["feo"][i]))
        self.sigs["dos"].set(f"{gv('dOslag'):.2f}", float(sig["dos"][i]),
                             _sig_colour(sig["dos"][i]))
        self.sigs["dc"].set(f"{gv('dCdt'):.2f}", float(sig["dc"][i]),
                            _sig_colour(sig["dc"][i]))
        self.sigs["wg"].set(f"{gv('wgMouthMin'):.0f}", float(sig["wg"][i]),
                            _sig_colour(sig["wg"][i]))
        if lvl == 0:
            self.dryrec.set(0, "On track", "Continue blow at current lance height.")
        elif lvl == 1:
            self.dryrec.set(1, "Stage correction", "Foam thinning \u2014 prepare to raise the lance.")
        else:
            self.dryrec.set(2, "Raise lance now", "Dry / slopping imminent \u2014 lift the lance; trim O\u2082 if needed.")
