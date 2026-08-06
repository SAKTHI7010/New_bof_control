"""Charge (static model) tab: hot-metal + additions + targets on the left,
computed charge requirement with the actual B289502 values alongside, the
predicted turndown chemistry, and an input-vs-output charge-balance bar.
"Set blow target" hands the oxygen requirement to the dynamic charts."""
from __future__ import annotations
import tkinter as tk
from .theme import C
from .widgets import Card, Field


class ChargePanel(tk.Frame):
    def __init__(self, master, charge, on_set_target):
        super().__init__(master, bg=C.bg)
        self.charge = charge
        self.on_set_target = on_set_target

        self.grid_columnconfigure(0, weight=5, uniform="g")
        self.grid_columnconfigure(1, weight=5, uniform="g")
        self.grid_rowconfigure(0, weight=1)

        # ---- inputs ----
        incard = Card(self, "Charge inputs", note="per heat")
        incard.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        body = incard.body
        self.f = {}
        groups = [
            ("HOT METAL", [("hm_wt", "Weight", "t"), ("hm_T", "Temp", "\u00b0C"),
                           ("hm_C", "C", "%"), ("hm_Si", "Si", "%"),
                           ("hm_Mn", "Mn", "%"), ("hm_P", "P", "%"), ("hm_S", "S", "%")]),
            ("ADDITIONS", [("scrap", "Scrap", "t"), ("dri", "DRI", "t"),
                           ("ore", "Ore", "t"), ("millscale", "Mill scale", "t"),
                           ("rdolo", "Raw dolomite", "t")]),
            ("TARGETS", [("tgt_C", "Steel C", "%"), ("tgt_T", "Turndown T", "\u00b0C"),
                         ("slag_B", "Basicity V", ""), ("slag_FeO", "Slag FeO", "%"),
                         ("slag_MgO", "Slag MgO", "%"), ("conv_life", "Converter life", "heats")]),
        ]
        for gname, items in groups:
            tk.Label(body, text=gname, bg=C.panel, fg=C.hot,
                     font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(6, 4))
            grid = tk.Frame(body, bg=C.panel); grid.pack(fill="x")
            for c in range(2):
                grid.grid_columnconfigure(c, weight=1, uniform="fg")
            for n, (key, lab, unit) in enumerate(items):
                f = Field(grid, lab, unit)
                f.grid(row=n // 2, column=n % 2, sticky="ew", padx=(0, 8), pady=3)
                self.f[key] = f
        btns = tk.Frame(body, bg=C.panel); btns.pack(fill="x", pady=(12, 2))
        tk.Button(btns, text="Calculate charge", command=self._calc,
                  bg=C.hot, fg="#160B02", font=C.sans_b, relief="flat",
                  activebackground=C.hot2, padx=14, pady=7, cursor="hand2").pack(side="left")
        tk.Button(btns, text="Reference heat", command=self._reset,
                  bg=C.panel2, fg=C.ink, font=C.sans_b, relief="flat",
                  activebackground=C.line, padx=12, pady=7, cursor="hand2").pack(side="left", padx=(8, 0))

        # ---- outputs ----
        right = tk.Frame(self, bg=C.bg); right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self.outcard = Card(right, "Charge requirement", note="reference heat B289502")
        self.outcard.pack(fill="x")
        self.rows = {}
        hdr = tk.Frame(self.outcard.body, bg=C.panel); hdr.pack(fill="x")
        tk.Label(hdr, text="", bg=C.panel, width=16).pack(side="left")
        tk.Label(hdr, text="model", bg=C.panel, fg=C.ink_faint, font=C.sans_s, width=9,
                 anchor="e").pack(side="left")
        tk.Label(hdr, text="actual", bg=C.panel, fg=C.ink_faint, font=C.sans_s, width=9,
                 anchor="e").pack(side="left")
        for key, lab, unit in [("vol_oxygen", "Oxygen", "NM\u00b3"), ("wt_lime_t", "Lime", "t"),
                               ("wt_dolo_t", "Dolomite", "t"), ("wt_steeltapped_t", "Steel", "t"),
                               ("wt_slag_t", "Slag", "t"), ("t_steel", "Turndown T", "\u00b0C")]:
            self.rows[key] = self._out_row(self.outcard.body, lab, unit)
        tgtbtn = tk.Frame(self.outcard.body, bg=C.panel); tgtbtn.pack(fill="x", pady=(10, 0))
        tk.Button(tgtbtn, text="\u2192  Set blow target", command=self._set_target,
                  bg=C.panel2, fg=C.hot2, font=C.sans_b, relief="flat",
                  activebackground=C.line, padx=12, pady=6, cursor="hand2").pack(side="left")
        self.tgtlbl = tk.Label(tgtbtn, text="", bg=C.panel, fg=C.ink_faint, font=C.sans_s)
        self.tgtlbl.pack(side="left", padx=(10, 0))

        turn = Card(right, "Predicted steel at turndown"); turn.pack(fill="x", pady=(12, 0))
        trow = tk.Frame(turn.body, bg=C.panel); trow.pack(fill="x")
        for c in range(4):
            trow.grid_columnconfigure(c, weight=1, uniform="tn")
        self.turn = {}
        for n, (key, lab) in enumerate([("C", "C %"), ("Mn", "Mn %"), ("P", "P %"), ("S", "S %")]):
            cell = tk.Frame(trow, bg=C.inset, highlightbackground=C.line, highlightthickness=1)
            cell.grid(row=0, column=n, sticky="nsew", padx=3)
            tk.Label(cell, text=lab, bg=C.inset, fg=C.ink_dim, font=C.sans_s).pack(pady=(8, 0))
            v = tk.Label(cell, text="\u2014", bg=C.inset, fg=C.ink, font=("Consolas", 16, "bold"))
            v.pack(pady=(2, 8)); self.turn[key] = v

        bal = Card(right, "Charge balance", note="input mass vs output mass (t)")
        bal.pack(fill="both", expand=True, pady=(12, 0))
        self.balcanvas = tk.Canvas(bal.body, bg=C.panel, highlightthickness=0, height=90)
        self.balcanvas.pack(fill="both", expand=True)
        self. ballabel = tk.Label(bal.body, text="", bg=C.panel, fg=C.ink_dim, font=C.sans_s)
        self.ballabel.pack(anchor="w", pady=(6, 0))
        self.balcanvas.bind("<Configure>", lambda e: self._draw_balance())

        self._load(); self._calc()

    def _out_row(self, parent, lab, unit):
        row = tk.Frame(parent, bg=C.panel); row.pack(fill="x", pady=2)
        tk.Label(row, text=lab, bg=C.panel, fg=C.ink, font=C.sans, width=16, anchor="w").pack(side="left")
        mv = tk.Label(row, text="\u2014", bg=C.panel, fg=C.hot2, font=C.mono_b, width=9, anchor="e")
        mv.pack(side="left")
        av = tk.Label(row, text="", bg=C.panel, fg=C.ink_faint, font=C.mono_s, width=9, anchor="e")
        av.pack(side="left")
        tk.Label(row, text=" " + unit, bg=C.panel, fg=C.ink_faint, font=C.sans_s).pack(side="left")
        return (mv, av)

    def _load(self):
        for key, f in self.f.items():
            f.set(getattr(self.charge.inp, key))

    def _calc(self):
        for key, f in self.f.items():
            setattr(self.charge.inp, key, f.get_float(getattr(self.charge.inp, key)))
        r = self.charge.compute()
        a = self.charge.actual
        fmt = {"vol_oxygen": "{:.0f}", "wt_lime_t": "{:.2f}", "wt_dolo_t": "{:.2f}",
               "wt_steeltapped_t": "{:.1f}", "wt_slag_t": "{:.1f}", "t_steel": "{:.0f}"}
        for key, (mv, av) in self.rows.items():
            mv.configure(text=fmt[key].format(r[key]))
            av.configure(text=(fmt[key].format(a[key]) if key in a else "\u2014"))
        for key, v in self.turn.items():
            v.configure(text=f"{r[key]:.3f}")
        self._draw_balance()

    def _reset(self):
        self.charge.reset(); self._load(); self._calc()

    def _set_target(self):
        o2 = self.charge.result["vol_oxygen"]
        self.on_set_target(o2)
        self.tgtlbl.configure(text=f"set: {o2:.0f} NM\u00b3 shown on charts")

    def _draw_balance(self):
        cv = self.balcanvas; cv.delete("all")
        W = cv.winfo_width() or 400; b = self.charge.balance
        if not b:
            return
        tin, tout = b["totals"]["in"], b["totals"]["out"]
        mx = max(tin, tout) or 1
        x0, barw, y = 12, W - 120, None

        def bar(y, total, parts, colours):
            acc = x0
            for (name, val), col in zip(parts.items(), colours):
                w = (val / mx) * barw
                cv.create_rectangle(acc, y, acc + w, y + 26, fill=col, outline=C.bg)
                acc += w
            cv.create_text(acc + 8, y + 13, text=f"{total:.1f} t", fill=C.ink,
                           font=C.mono_s, anchor="w")
        bar(14, tin, b["input"], [C.hot, C.hot2, C.t_gas, C.t_lime, C.t_sio2, C.t_cao])
        cv.create_text(x0, 8, text="IN", fill=C.ink_faint, font=("Consolas", 7), anchor="w")
        bar(52, tout, b["output"], [C.t_si, C.t_feo, C.t_slag])
        cv.create_text(x0, 46, text="OUT", fill=C.ink_faint, font=("Consolas", 7), anchor="w")
        self.ballabel.configure(
            text=f"closure {b['totals']['closure']:+.2f} t  ({b['totals']['closure_pct']:+.2f} %)")
