"""
Help / documentation panel.

Reproduces the reference HTML console's full documentation: ten sections with
the equation blocks, spreadsheet cell-map tables and callouts, rendered in a
scrollable pane with the exact desktop palette.  Content is faithful to
BOF_Integrated_Control_Model_v2.html.
"""
from __future__ import annotations

import tkinter as tk

from .theme import C


# ----------------------------------------------------------------------
# Documentation content.  Each item is (kind, payload):
#   h2       -> section heading            payload = str
#   h3       -> sub-heading                payload = str
#   p        -> paragraph                  payload = str
#   eq       -> monospace formula block    payload = str (multi-line, aligned)
#   table    -> grid                       payload = [header_row, *data_rows]
#   note     -> neutral callout            payload = str
#   warn     -> amber callout              payload = str
#   hint     -> faint disclaimer line      payload = str
# ----------------------------------------------------------------------
from .doc_content import DOC



class HelpPanel(tk.Frame):
    def __init__(self, master, wrap_getter=None):
        super().__init__(master, bg=C.bg)
        # wrap_getter() -> current available pixel width for paragraphs
        self._wrap_getter = wrap_getter

        head = tk.Frame(self, bg=C.bg)
        head.pack(fill="x", pady=(0, 8))
        tk.Label(head, text="Documentation", bg=C.bg, fg=C.ink,
                 font=C.h2).pack(side="left")
        tk.Label(head, text="model theory, equations, cell map and interface guide",
                 bg=C.bg, fg=C.ink_dim, font=C.sans_s).pack(side="left", padx=(10, 0))

        # scroll container -------------------------------------------------
        holder = tk.Frame(self, bg=C.panel, highlightbackground=C.line,
                          highlightthickness=1)
        holder.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(holder, bg=C.panel, highlightthickness=0, bd=0)
        vs = tk.Scrollbar(holder, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vs.set)
        vs.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.body = tk.Frame(self.canvas, bg=C.panel)
        self._win = self.canvas.create_window((0, 0), window=self.body, anchor="nw")

        self._wraps = []      # paragraph/callout labels to re-wrap on resize
        self._render()

        self.body.bind("<Configure>",
                       lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        # bind the wheel only while the pointer is over this panel
        self.canvas.bind("<Enter>", self._grab_wheel)
        self.canvas.bind("<Leave>", self._release_wheel)

    def _grab_wheel(self, _e):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.bind_all(seq, self._on_wheel)

    def _release_wheel(self, _e):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.unbind_all(seq)

    # -- rendering --------------------------------------------------------
    def _render(self):
        pad = 22
        for kind, payload in DOC:
            if kind == "h2":
                bar = tk.Frame(self.body, bg=C.panel)
                bar.pack(fill="x", padx=pad, pady=(22, 6))
                tk.Frame(bar, bg=C.hot, width=4, height=20).pack(side="left", padx=(0, 10))
                tk.Label(bar, text=payload, bg=C.panel, fg=C.ink, font=C.h2,
                         anchor="w").pack(side="left")
            elif kind == "h3":
                tk.Label(self.body, text=payload, bg=C.panel, fg=C.hot2, font=C.h3,
                         anchor="w").pack(fill="x", padx=pad, pady=(12, 3))
            elif kind == "p":
                lb = tk.Label(self.body, text=payload, bg=C.panel, fg=C.ink_dim,
                              font=C.sans, justify="left", anchor="w")
                lb.pack(fill="x", padx=pad, pady=(0, 6))
                self._wraps.append(lb)
            elif kind == "eq":
                box = tk.Frame(self.body, bg=C.inset, highlightbackground=C.line,
                               highlightthickness=1)
                box.pack(fill="x", padx=pad, pady=(4, 8))
                tk.Label(box, text=payload, bg=C.inset, fg=C.t_lime, font=C.mono_s,
                         justify="left", anchor="w").pack(fill="x", padx=12, pady=9)
            elif kind == "table":
                self._render_table(payload, pad)
            elif kind in ("note", "warn"):
                accent = C.hot if kind == "note" else C.warn
                fill = C.hot_soft if kind == "note" else C.warn_soft
                box = tk.Frame(self.body, bg=fill, highlightbackground=accent,
                               highlightthickness=1)
                box.pack(fill="x", padx=pad, pady=(6, 10))
                strip = tk.Frame(box, bg=fill)
                strip.pack(fill="x")
                tk.Frame(strip, bg=accent, width=4).pack(side="left", fill="y")
                lb = tk.Label(strip, text=payload, bg=fill, fg=C.ink, font=C.sans,
                              justify="left", anchor="w")
                lb.pack(side="left", fill="x", expand=True, padx=12, pady=10)
                self._wraps.append(lb)
            elif kind == "hint":
                lb = tk.Label(self.body, text=payload, bg=C.panel, fg=C.ink_faint,
                              font=C.sans_s, justify="left", anchor="w")
                lb.pack(fill="x", padx=pad, pady=(2, 18))
                self._wraps.append(lb)

    def _render_table(self, rows, pad):
        header, *data = rows
        ncol = len(header)
        grid = tk.Frame(self.body, bg=C.line, highlightbackground=C.line,
                        highlightthickness=1)
        grid.pack(fill="x", padx=pad, pady=(4, 10))
        # first column narrower for cell-map tables
        weights = [2] + [5] * (ncol - 1) if ncol > 1 else [1]
        for c, w in enumerate(weights):
            grid.grid_columnconfigure(c, weight=w, uniform="t")
        for c, txt in enumerate(header):
            cell = tk.Label(grid, text=txt, bg=C.panel2, fg=C.ink_dim, font=C.sans_b,
                            anchor="w", justify="left", padx=10, pady=6,
                            wraplength=1 if c else 1)
            cell.grid(row=0, column=c, sticky="nsew", padx=(0, 1), pady=(0, 1))
        for r, row in enumerate(data, start=1):
            bgc = C.panel if r % 2 else C.inset
            for c in range(ncol):
                txt = row[c] if c < len(row) else ""
                fg = C.hot2 if c == 0 and ncol > 1 else C.ink_dim
                fnt = C.mono_s if (c == 0 and ncol > 1) else C.sans_s
                cell = tk.Label(grid, text=txt, bg=bgc, fg=fg, font=fnt, anchor="nw",
                                justify="left", padx=10, pady=5)
                cell.grid(row=r, column=c, sticky="nsew", padx=(0, 1), pady=(0, 1))
                cell._is_wrapcell = (c > 0)
        grid._table_cols = ncol
        self._tables = getattr(self, "_tables", [])
        self._tables.append(grid)

    # -- resize / scroll --------------------------------------------------
    def _on_canvas_resize(self, event):
        self.canvas.itemconfigure(self._win, width=event.width)
        inner = max(320, event.width - 44)      # minus outer padding
        for lb in self._wraps:
            lb.configure(wraplength=inner)
        # wrap the descriptive column(s) of tables
        for grid in getattr(self, "_tables", []):
            ncol = grid._table_cols
            if ncol <= 1:
                col_w = inner - 20
            else:
                col_w = int(inner * 5 / (2 + 5 * (ncol - 1))) - 24
            for ch in grid.winfo_children():
                if getattr(ch, "_is_wrapcell", False):
                    ch.configure(wraplength=max(120, col_w))

    def _on_wheel(self, event):
        if getattr(event, "num", None) == 4:
            self.canvas.yview_scroll(-3, "units")
        elif getattr(event, "num", None) == 5:
            self.canvas.yview_scroll(3, "units")
        else:
            self.canvas.yview_scroll(int(-event.delta / 40), "units")

    def unbind_wheel(self):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.unbind_all(seq)
