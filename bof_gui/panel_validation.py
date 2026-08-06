"""Validation tab (bonus): runs the reference heat B289502 live through the
engine and self-tests the computed results against the workbook's cached
values and the published lance-raise recommendation."""
from __future__ import annotations
import tkinter as tk
from .theme import C
import bof_control_model as m


class ValidationPanel(tk.Frame):
    def __init__(self, master, heat):
        super().__init__(master, bg=C.bg)
        self.heat = heat
        top = tk.Frame(self, bg=C.bg); top.pack(fill="x", pady=(0, 8))
        tk.Label(top, text="Model validation \u2014 reference heat B289502", bg=C.bg,
                 fg=C.ink, font=C.h2).pack(side="left")
        self.badge = tk.Label(top, text="", bg=C.bg, font=C.sans_b); self.badge.pack(side="right")

        wrap = tk.Frame(self, bg=C.panel, highlightbackground=C.line, highlightthickness=1)
        wrap.pack(fill="both", expand=True)
        self.body = tk.Frame(wrap, bg=C.panel); self.body.pack(fill="both", expand=True, padx=16, pady=14)
        tk.Button(self, text="Run self-test", command=self.run, bg=C.hot, fg="#160B02",
                  font=C.sans_b, relief="flat", activebackground=C.hot2, padx=14, pady=7,
                  cursor="hand2").pack(anchor="w", pady=(10, 0))
        self.run()

    def run(self):
        for w in self.body.winfo_children():
            w.destroy()
        st = m.run_static(m.static_defaults())
        se = self.heat.series; rk = self.heat.risk
        a = m.ACTUAL_B289502
        end = -1
        checks = [
            ("Static oxygen requirement", st["vol_oxygen"], a["vol_oxygen"], "NM\u00b3", 1.0),
            ("Static lime", st["wt_lime_t"], a["wt_lime_t"], "t", 0.02),
            ("Static calcined dolomite", st["wt_dolo_t"], a["wt_dolo_t"], "t", 0.02),
            ("Static steel tapped", st["wt_steeltapped_t"], a["wt_steeltapped_t"], "t", 0.5),
            ("Static turndown C", st["C"], 0.068, "%", 0.01),
            ("Dynamic rows computed", float(self.heat.n), 903.0, "", 0.5),
            ("Dynamic final basicity", float(se["basicity"].iloc[end]), 3.93, "", 0.05),
            ("Dynamic final %FeO", float(se["feoPct"].iloc[end]), 31.85, "%", 1.0),
            ("Dynamic final %C", float(se["cBath"].iloc[end]), 0.068, "%", 0.01),
            ("Detector Watch at", self.heat.watch_cum() or 0, 2097.0, "NM\u00b3", 30.0),
            ("Detector Risk at", self.heat.risk_cum() or 0, 2870.0, "NM\u00b3", 40.0),
        ]
        npass = 0
        for name, got, exp, unit, tol in checks:
            ok = abs(got - exp) <= tol
            npass += ok
            row = tk.Frame(self.body, bg=C.panel); row.pack(fill="x", pady=2)
            tk.Label(row, text="\u2713" if ok else "\u2717", bg=C.panel,
                     fg=C.ok if ok else C.alarm, font=C.mono_b, width=2).pack(side="left")
            tk.Label(row, text=name, bg=C.panel, fg=C.ink, font=C.sans, width=28,
                     anchor="w").pack(side="left")
            tk.Label(row, text=f"{got:.3g} {unit}", bg=C.panel, fg=C.hot2, font=C.mono,
                     width=14, anchor="e").pack(side="left")
            tk.Label(row, text=f"vs {exp:.3g}", bg=C.panel, fg=C.ink_faint, font=C.mono_s,
                     width=12, anchor="e").pack(side="left")
        allok = npass == len(checks)
        self.badge.configure(text=f"{npass}/{len(checks)} PASSED",
                             fg=C.ok if allok else C.warn)
