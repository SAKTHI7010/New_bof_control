"""Charts tab: the six engineering figures (c6-c10 + measured gas) in a
scrollable two-column grid, each a comfortable size with a blitted cursor that
follows the global playback position.  Matches the web console, where the
charts are ~300 px tall in a two-column layout and the page scrolls.
"""
from __future__ import annotations
import tkinter as tk
from .theme import C
from .widgets import Card, VScroll
from .charts import BlitChart, CHART_SPECS

LEGENDS = {
    "c6":  [(C.t_relpcr, "Rel-PCR (sm.)"), (C.t_lance, "Lance \u00f7300"),
            (C.t_gas, "Waste-gas \u00f71000"), (C.t_pcr, "Actual PCR \u00f715")],
    "c7":  [(C.t_relpcr, "dO_slag/dt (kg/s)"), (C.t_lime, "dC/dt (kg/s)"), (C.t_pcr, "%FeO")],
    "c8":  [(C.t_cao, "%CaO"), (C.t_sio2, "%SiO\u2082"), (C.t_feo, "%FeO"), (C.t_slag, "Slag wt (kg)")],
    "c9":  [(C.hot, "Basicity V")],
    "c10": [(C.t_si, "Silicon %"), (C.t_c, "Carbon %")],
    "cgas":[(C.t_pcr, "CO"), (C.t_si, "CO\u2082"), (C.t_lime, "O\u2082")],
}
TITLES = {
    "c6":  ("Fig. 6 \u2014 PCR, Rel-PCR, Waste-gas & Lance height", "vs oxygen moment"),
    "c7":  ("Fig. 7 \u2014 dO_slag/dt, dC/dt & FeO level", "left: kg/s \u00b7 right: wt %"),
    "c8":  ("Fig. 8 \u2014 Slag composition & weight", "left: wt % \u00b7 right: kg"),
    "c9":  ("Fig. 9 \u2014 Basicity of slag", "CaO / SiO\u2082"),
    "c10": ("Fig. 10 \u2014 Carbon & Silicon in bath", "wt %"),
    "cgas":("Waste-gas analysis \u2014 measured input", "%"),
}
ORDER = ["c6", "c7", "c8", "c9", "c10", "cgas"]

CHART_H = 3.4        # inches -> ~340 px tall per figure


class ChartsPanel(tk.Frame):
    def __init__(self, master, heat, controller):
        super().__init__(master, bg=C.bg)
        self.heat = heat
        self.ctl = controller

        self.scroll = VScroll(self, bg=C.bg)
        self.scroll.pack(fill="both", expand=True)
        grid = self.scroll.inner
        for c in range(2):
            grid.grid_columnconfigure(c, weight=1, uniform="cc")

        self.charts = {}
        for n, key in enumerate(ORDER):
            title, note = TITLES[key]
            card = Card(grid, title, note=note)
            card.grid(row=n // 2, column=n % 2, sticky="nsew", padx=5, pady=5)
            ch = BlitChart(card.body, heat, CHART_SPECS[key], height=CHART_H)
            ch.widget.configure(height=int(CHART_H * 100))
            ch.widget.pack(fill="both", expand=True)
            leg = tk.Frame(card.body, bg=C.panel)
            leg.pack(fill="x", pady=(3, 0))
            for col, txt in LEGENDS[key]:
                chip = tk.Frame(leg, bg=C.panel)
                chip.pack(side="left", padx=(0, 10))
                tk.Frame(chip, bg=col, width=11, height=11).pack(side="left", padx=(0, 4))
                tk.Label(chip, text=txt, bg=C.panel, fg=col,
                         font=("Segoe UI", 9)).pack(side="left")
            self.charts[key] = ch
        controller.subscribe(self.on_frame)

    def build_charts(self):
        for ch in self.charts.values():
            ch.build()

    def on_frame(self, i):
        for ch in self.charts.values():
            ch.on_frame(i)
