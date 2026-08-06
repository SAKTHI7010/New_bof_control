"""Model tab: editable balance constants, initial slag/bath values, and
detector thresholds.  Apply & recompute re-runs the whole heat through the
engine; Restore defaults returns to the validated workbook values.  Threshold
pairs are entered as `hi / lo` (or `lo / hi` where noted)."""
from __future__ import annotations
import tkinter as tk
from .theme import C
from .widgets import Card, Field


def _pair(text, default=(0.0, 0.0)):
    try:
        parts = text.replace("/", " ").split()
        return float(parts[0]), float(parts[1])
    except (ValueError, IndexError):
        return default


class ModelPanel(tk.Frame):
    def __init__(self, master, heat, on_model_apply, on_risk_apply):
        super().__init__(master, bg=C.bg)
        self.heat = heat
        self.on_model_apply = on_model_apply
        self.on_risk_apply = on_risk_apply

        outer = tk.Frame(self, bg=C.bg); outer.pack(fill="both", expand=True)

        # ---- card 1: model parameters & charge ----
        c1 = Card(outer, "Model parameters & charge", note="edits recompute the whole heat")
        c1.pack(fill="x")
        grid = tk.Frame(c1.body, bg=C.panel); grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1, uniform="p")
        grid.grid_columnconfigure(1, weight=1, uniform="p")

        colL = tk.Frame(grid, bg=C.panel); colL.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        colR = tk.Frame(grid, bg=C.panel); colR.grid(row=0, column=1, sticky="nsew")
        tk.Label(colL, text="BALANCE CONSTANTS", bg=C.panel, fg=C.hot,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 6))
        tk.Label(colR, text="INITIAL SLAG & BATH", bg=C.panel, fg=C.hot,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 6))

        self.mf = {}
        mL = [("wt_steel", "Steel weight", "BX6 \u00b7 tonnes"),
              ("lime_factor", "Lime-dissolution factor", "BX5 \u00b7 f(FeO)"),
              ("err_flow", "Flow error factor", "BX4 \u00b7 O\u2082 balance"),
              ("n2_corr", "N\u2082 correction", "BX2 \u00b7 infiltration"),
              ("err_n2", "N\u2082 error term", "BX3")]
        for key, lab, sub in mL:
            f = Field(colL, lab, sub); f.pack(fill="x", pady=4); self.mf[key] = f
        dec = Field(colL, "Decarb. efficiency", "dC/dt \u00b7 fixed 0.86"); dec.pack(fill="x", pady=4)
        dec.set(0.86); dec.disable()

        mR = [("feo0", "Initial FeO", "BI2 \u00b7 kg"), ("sio20", "Initial SiO\u2082", "BK2 \u00b7 kg"),
              ("cao0", "Initial CaO", "BM2 \u00b7 kg"), ("c0", "Initial carbon", "BV2 \u00b7 %"),
              ("si_a", "Silicon model A\u00b7e^(\u2212k\u00b7t)", "BD \u00b7 A"),
              ("si_k", "Silicon decay k", "BD \u00b7 k")]
        for key, lab, sub in mR:
            f = Field(colR, lab, sub); f.pack(fill="x", pady=4); self.mf[key] = f

        br = tk.Frame(c1.body, bg=C.panel); br.pack(fill="x", pady=(12, 4))
        tk.Button(br, text="\u2713  Apply & recompute", command=self._apply_model,
                  bg=C.hot, fg="#160B02", font=C.sans_b, relief="flat",
                  activebackground=C.hot2, padx=14, pady=7, cursor="hand2").pack(side="left")
        tk.Button(br, text="\u21ba  Restore defaults", command=self._restore_model,
                  bg=C.panel2, fg=C.ink, font=C.sans_b, relief="flat",
                  activebackground=C.line, padx=12, pady=7, cursor="hand2").pack(side="left", padx=(8, 0))
        tk.Label(c1.body, text="Defaults reproduce the validated workbook exactly "
                 "(final C 0.068 %, slag 13.7 t, basicity 3.9). Every cell reference "
                 "(BX6, BI2, \u2026) maps to the source spreadsheet \u2014 see the Help tab "
                 "for the full formula index.", bg=C.panel, fg=C.ink_faint,
                 font=C.sans_s, justify="left", wraplength=760).pack(anchor="w", pady=(8, 0))

        # ---- card 2: detector thresholds ----
        c2 = Card(outer, "Detector thresholds", note="tune sensitivity")
        c2.pack(fill="x", pady=(14, 0))
        g2 = tk.Frame(c2.body, bg=C.panel); g2.pack(fill="x")
        g2.grid_columnconfigure(0, weight=1, uniform="t")
        g2.grid_columnconfigure(1, weight=1, uniform="t")
        t2L = tk.Frame(g2, bg=C.panel); t2L.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        t2R = tk.Frame(g2, bg=C.panel); t2R.grid(row=0, column=1, sticky="nsew")
        self.rf = {}
        rL = [("feo", "%FeO band (hi / lo)", "low-FeO signal"),
              ("dos", "dO_slag/dt floor", "kg/s"),
              ("dc", "dC/dt band (lo / hi)", "kg/s")]
        rR = [("rel", "Rel-PCR band (hi / lo)", "fall signal"),
              ("lvl", "Watch / Risk level", "score 0\u2013100"),
              ("wg", "Waste-gas band (lo / hi)", "NM\u00b3/min")]
        for key, lab, sub in rL:
            f = Field(t2L, lab, sub); f.pack(fill="x", pady=4); self.rf[key] = f
        for key, lab, sub in rR:
            f = Field(t2R, lab, sub); f.pack(fill="x", pady=4); self.rf[key] = f
        br2 = tk.Frame(c2.body, bg=C.panel); br2.pack(fill="x", pady=(12, 2))
        tk.Button(br2, text="\u2713  Apply thresholds", command=self._apply_risk,
                  bg=C.hot, fg="#160B02", font=C.sans_b, relief="flat",
                  activebackground=C.hot2, padx=14, pady=7, cursor="hand2").pack(side="left")
        tk.Button(br2, text="\u21ba  Restore", command=self._restore_risk,
                  bg=C.panel2, fg=C.ink, font=C.sans_b, relief="flat",
                  activebackground=C.line, padx=12, pady=7, cursor="hand2").pack(side="left", padx=(8, 0))

        self.status = tk.Label(outer, text="", bg=C.bg, fg=C.ok, font=C.sans_s)
        self.status.pack(anchor="w", pady=(10, 0))
        self._load_from_heat()

    # -- populate fields from current heat state ----------------------
    def _load_from_heat(self):
        mp = self.heat.model_params
        for k, f in self.mf.items():
            f.set(mp[k])
        rp = self.heat.risk_params
        self.rf["feo"].set(f"{rp['feo_hi']:g} / {rp['feo_lo']:g}")
        self.rf["dos"].set(f"{rp['dos_floor']:g}")
        self.rf["dc"].set(f"{rp['dc_lo']:g} / {rp['dc_hi']:g}")
        self.rf["rel"].set(f"{rp['rel_hi']:g} / {rp['rel_lo']:g}")
        self.rf["lvl"].set(f"{rp['watch']:g} / {rp['risk']:g}")
        self.rf["wg"].set(f"{rp['wg_lo']:g} / {rp['wg_hi']:g}")

    # -- actions ------------------------------------------------------
    def _apply_model(self):
        d = {k: f.get_float(self.heat.model_params[k]) for k, f in self.mf.items()}
        self.heat.apply_model_params(d)
        self.on_model_apply()
        self._flash("Recomputed \u2014 whole heat updated from new parameters.")

    def _restore_model(self):
        self.heat.reset_model_defaults()
        self._load_from_heat()
        self.on_model_apply()
        self._flash("Model parameters restored to validated defaults.")

    def _apply_risk(self):
        rp = self.heat.risk_params
        feo_hi, feo_lo = _pair(self.rf["feo"].var.get(), (rp["feo_hi"], rp["feo_lo"]))
        dc_lo, dc_hi = _pair(self.rf["dc"].var.get(), (rp["dc_lo"], rp["dc_hi"]))
        rel_hi, rel_lo = _pair(self.rf["rel"].var.get(), (rp["rel_hi"], rp["rel_lo"]))
        watch, risk = _pair(self.rf["lvl"].var.get(), (rp["watch"], rp["risk"]))
        wg_lo, wg_hi = _pair(self.rf["wg"].var.get(), (rp["wg_lo"], rp["wg_hi"]))
        try:
            dos = float(self.rf["dos"].var.get())
        except ValueError:
            dos = rp["dos_floor"]
        self.heat.apply_risk_params(dict(
            feo_hi=feo_hi, feo_lo=feo_lo, dos_floor=dos, dc_lo=dc_lo, dc_hi=dc_hi,
            rel_hi=rel_hi, rel_lo=rel_lo, watch=watch, risk=risk, wg_lo=wg_lo, wg_hi=wg_hi))
        self.on_risk_apply()
        self._flash("Detector thresholds applied \u2014 risk re-scored.")

    def _restore_risk(self):
        self.heat.reset_risk_defaults()
        self._load_from_heat()
        self.on_risk_apply()
        self._flash("Detector thresholds restored to defaults.")

    def _flash(self, msg):
        self.status.configure(text=msg)
        self.after(4000, lambda: self.status.configure(text=""))
