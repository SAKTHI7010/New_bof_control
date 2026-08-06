"""Data tab: the computed heat table (windowed around the cursor), with
Load CSV and Export controls.  The highlighted row follows playback."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from .theme import C

COLS = [("procMoment", "t s"), ("cumO2", "O\u2082 NM\u00b3"), ("lanceHt", "lance"),
        ("pcrActual", "PCR"), ("relPCRsm", "relPCR"), ("dCdt", "dC/dt"),
        ("cBath", "%C"), ("feoPct", "%FeO"), ("basicity", "V"), ("slagWt", "slag kg")]


class DataPanel(tk.Frame):
    def __init__(self, master, heat, controller, app):
        super().__init__(master, bg=C.bg)
        self.heat = heat; self.ctl = controller; self.app = app

        bar = tk.Frame(self, bg=C.bg); bar.pack(fill="x", pady=(0, 8))
        tk.Label(bar, text="Heat log & computed results", bg=C.bg, fg=C.ink,
                 font=C.h2).pack(side="left")
        tk.Button(bar, text="Export results\u2026", command=self._export, bg=C.panel2,
                  fg=C.ink, font=C.sans_b, relief="flat", activebackground=C.line,
                  padx=12, pady=6, cursor="hand2").pack(side="right")
        tk.Button(bar, text="Load heat CSV\u2026", command=self._load, bg=C.panel2,
                  fg=C.ink, font=C.sans_b, relief="flat", activebackground=C.line,
                  padx=12, pady=6, cursor="hand2").pack(side="right", padx=(0, 8))

        wrap = tk.Frame(self, bg=C.panel, highlightbackground=C.line, highlightthickness=1)
        wrap.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(wrap, columns=[c[0] for c in COLS], show="headings", height=22)
        for key, lab in COLS:
            self.tree.heading(key, text=lab)
            self.tree.column(key, width=78, anchor="e", stretch=True)
        vs = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vs.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vs.pack(side="right", fill="y")
        self.tree.tag_configure("cursor", background=C.hot_soft, foreground=C.ink)

        self.info = tk.Label(self, text="", bg=C.bg, fg=C.ink_faint, font=C.sans_s)
        self.info.pack(anchor="w", pady=(6, 0))
        self._populate()
        controller.subscribe(self.on_frame)

    def _populate(self):
        self.tree.delete(*self.tree.get_children())
        h = self.heat; step = max(1, h.n // 260)  # thin to keep it responsive
        self._row_for_idx = {}
        for i in range(0, h.n, step):
            vals = []
            for key, _ in COLS:
                v = float(h.col[key][i])
                vals.append(f"{v:.3g}" if abs(v) < 1000 else f"{v:.0f}")
            iid = self.tree.insert("", "end", values=vals)
            self._row_for_idx[i] = iid
        self._step = step
        self.info.configure(text=f"{h.name}: {h.n} rows \u00b7 showing every {step} s")

    def on_frame(self, i):
        nearest = (i // self._step) * self._step
        iid = self._row_for_idx.get(nearest)
        if iid:
            for r in self.tree.get_children():
                self.tree.item(r, tags=())
            self.tree.item(iid, tags=("cursor",))
            self.tree.see(iid)

    def _load(self):
        path = filedialog.askopenfilename(title="Load heat CSV",
                                          filetypes=[("CSV", "*.csv"), ("All", "*.*")])
        if not path:
            return
        try:
            import bof_control_model as m
            df = m.load_csv(path)
            self.heat.load_inputs(df, name=path.split("/")[-1])
            self.app.on_heat_reloaded()
            self._populate()
        except Exception as e:  # noqa
            messagebox.showerror("Load failed", str(e))

    def _export(self):
        path = filedialog.asksaveasfilename(title="Export results", defaultextension=".csv",
                                            filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            import bof_control_model as m
            m.export_results(self.heat.series, self.heat.risk, path)
            self.info.configure(text=f"Exported audit trail to {path}")
        except Exception as e:  # noqa
            messagebox.showerror("Export failed", str(e))
