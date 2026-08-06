"""
Matplotlib charts embedded in Tk, with a blitted playback cursor so every
chart can advance in lock-step with the global controller without a full
redraw each frame.  Trace sets, colours and normalisations reproduce the
six figures + live-trend strip + risk trajectory of the web console exactly.
"""
from __future__ import annotations
import matplotlib
matplotlib.use("Agg")  # backend set to TkAgg by app before canvas creation
from matplotlib.figure import Figure

from .theme import C


class BlitChart:
    """A figure with static trajectories and one blitted vertical cursor."""

    def __init__(self, parent, heat, draw_fn, height=2.6, cursor=True,
                 legend_below=None):
        self.heat = heat
        self.draw_fn = draw_fn
        self.cursor = cursor
        self.fig = Figure(figsize=(4.2, height), facecolor=C.panel)
        self.ax = self.fig.add_subplot(111)
        self.ax2 = None
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        self.canvas = FigureCanvasTkAgg(self.fig, master=parent)
        self.widget = self.canvas.get_tk_widget()
        self.widget.configure(bg=C.panel, highlightthickness=0)
        self._bg = None
        self._cursor = None
        self._built = False
        self._resize_job = None
        self.target_x = None      # blow setpoint (NM3 O2) drawn as a marker line
        self.canvas.mpl_connect("draw_event", self._on_draw)
        # add our handler WITHOUT replacing the backend's own <Configure> binding
        # (matplotlib's resize handler updates the figure size to fill the widget;
        # replacing it would pin every chart to its initial figsize -> tiny plots)
        self.widget.bind("<Configure>", self._on_resize, add="+")

    # -- build / rebuild ---------------------------------------------
    def build(self):
        self.ax.clear()
        if self.ax2 is not None:
            try:
                self.ax2.remove()
            except Exception:
                pass
            self.ax2 = None
        res = self.draw_fn(self)
        for spine in self.ax.spines.values():
            spine.set_color(C.line)
        self.ax.tick_params(colors=C.ink_faint, labelsize=9.5)
        if self.target_x is not None:
            self.ax.axvline(self.target_x, color=C.t_slag, lw=1.3, ls=(0, (5, 3)),
                            alpha=0.9, zorder=6)
        if self.cursor:
            x0 = self.heat.cum_at(0)
            self._cursor = self.ax.axvline(x0, color=C.hot, lw=1.4,
                                           alpha=0.95, animated=True, zorder=20)
        self.fig.subplots_adjust(left=0.11, right=0.90 if self.ax2 else 0.965,
                                 top=0.93, bottom=0.135)
        self.canvas.draw()
        self._built = True

    def twin(self):
        self.ax2 = self.ax.twinx()
        for spine in self.ax2.spines.values():
            spine.set_color(C.line)
        self.ax2.tick_params(colors=C.ink_faint, labelsize=9.5)
        self.ax2.grid(False)
        return self.ax2

    # -- blitting -----------------------------------------------------
    def _on_draw(self, _evt):
        self._bg = self.canvas.copy_from_bbox(self.fig.bbox)
        if self._cursor is not None:
            self.ax.draw_artist(self._cursor)

    def _on_resize(self, _evt):
        if not self._built:
            return
        if self._resize_job:
            self.widget.after_cancel(self._resize_job)
        self._resize_job = self.widget.after(120, self.canvas.draw_idle)

    def on_frame(self, idx):
        if not (self._built and self._bg is not None and self._cursor is not None):
            return
        x = self.heat.cum_at(idx)
        self.canvas.restore_region(self._bg)
        self._cursor.set_xdata([x, x])
        self.ax.draw_artist(self._cursor)
        self.canvas.blit(self.fig.bbox)


# ---------------- individual chart drawing functions -----------------
def _x(h):
    return h.cumO2


def draw_c6(ch: BlitChart):
    h = ch.heat; a = ch.ax; x = _x(h)
    a.plot(x, h.col["relPCRsm"],       color=C.t_relpcr, label="Rel-PCR (sm.)")
    a.plot(x, h.col["lanceHt"] / 300.0, color=C.t_lance, label="Lance /300")
    a.plot(x, h.col["wgMouthMin"] / 1000.0, color=C.t_gas, label="Waste-gas /1000")
    a.plot(x, h.col["pcrActual"] / 15.0, color=C.t_pcr, label="Actual PCR /15")
    a.set_ylim(0, 1.4)
    a.set_xlabel("oxygen blown, NM\u00b3")


def draw_c7(ch: BlitChart):
    h = ch.heat; a = ch.ax; x = _x(h); a2 = ch.twin()
    a.plot(x, h.col["dOslag"], color=C.t_relpcr, label="dO_slag/dt")
    a.plot(x, h.col["dCdt"],   color=C.t_lime,   label="dC/dt")
    a.axhline(0, color=C.line2, lw=0.8)
    a.set_ylabel("kg/s", color=C.ink_dim)
    a2.plot(x, h.col["feoPct"], color=C.t_pcr, label="%FeO")
    a2.set_ylabel("wt %", color=C.ink_dim)
    a2.set_ylim(0, 45)
    a.set_xlabel("oxygen blown, NM\u00b3")


def draw_c8(ch: BlitChart):
    h = ch.heat; a = ch.ax; x = _x(h); a2 = ch.twin()
    a.plot(x, h.col["caoPct"],  color=C.t_cao,  label="%CaO")
    a.plot(x, h.col["sio2Pct"], color=C.t_sio2, label="%SiO\u2082")
    a.plot(x, h.col["feoPct"],  color=C.t_feo,  label="%FeO")
    a.set_ylabel("wt %", color=C.ink_dim)
    a.set_ylim(0, 80)
    a2.plot(x, h.col["slagWt"], color=C.t_slag, label="Slag wt (kg)")
    a2.set_ylabel("kg", color=C.ink_dim)
    a.set_xlabel("oxygen blown, NM\u00b3")


def draw_c9(ch: BlitChart):
    h = ch.heat; a = ch.ax; x = _x(h)
    a.plot(x, h.col["basicity"], color=C.hot, label="Basicity V")
    a.set_ylabel("CaO / SiO\u2082", color=C.ink_dim)
    a.set_xlabel("oxygen blown, NM\u00b3")


def draw_c10(ch: BlitChart):
    h = ch.heat; a = ch.ax; x = _x(h)
    a.plot(x, h.col["siBath"], color=C.t_si, label="Silicon %")
    a.plot(x, h.col["cBath"],  color=C.t_c,  label="Carbon %")
    a.set_ylabel("wt %", color=C.ink_dim)
    a.set_xlabel("oxygen blown, NM\u00b3")


def draw_cgas(ch: BlitChart):
    h = ch.heat; a = ch.ax; x = _x(h)
    a.plot(x, h.col["gasCO"],  color=C.t_pcr, label="CO")
    a.plot(x, h.col["gasCO2"], color=C.t_si,  label="CO\u2082")
    a.plot(x, h.col["gasO2"],  color=C.t_lime, label="O\u2082")
    a.set_ylabel("%", color=C.ink_dim)
    a.set_xlabel("oxygen blown, NM\u00b3")


def draw_strip(ch: BlitChart):
    h = ch.heat; a = ch.ax; x = _x(h)
    a.plot(x, h.col["relPCRsm"],            color=C.t_relpcr, lw=1.5)
    a.plot(x, h.col["pcrActual"] / 15.0,    color=C.t_pcr,    lw=1.3)
    a.plot(x, h.col["wgMouthMin"] / 1000.0, color=C.t_gas,    lw=1.3)
    a.plot(x, h.col["lanceHt"] / 300.0,     color=C.t_lance,  lw=1.3)
    a.plot(x, h.col["feoPct"] / 40.0,       color=C.t_feo,    lw=1.3)
    a.set_ylim(0, 1.35)
    a.set_xlabel("oxygen blown, NM\u00b3")


def draw_risk(ch: BlitChart):
    h = ch.heat; a = ch.ax; x = _x(h)
    rp = h.risk_params
    a.plot(x, h.score, color=C.hot2, lw=1.8, label="Risk score")
    a.axhline(rp["watch"], color=C.warn,  lw=1.1, ls="--")
    a.axhline(rp["risk"],  color=C.alarm, lw=1.1, ls="--")
    rc = h.risk_cum()
    if rc is not None:
        a.axvspan(rc, float(x[-1]), color=C.alarm, alpha=0.16, lw=0)
    wc = h.watch_cum()
    if wc is not None:
        a.axvline(wc, color=C.warn, lw=1.0, alpha=0.5)
    a.set_ylim(0, 100)
    a.set_ylabel("risk score", color=C.ink_dim)
    a.set_xlabel("oxygen blown, NM\u00b3")


CHART_SPECS = {
    "c6": draw_c6, "c7": draw_c7, "c8": draw_c8,
    "c9": draw_c9, "c10": draw_c10, "cgas": draw_cgas,
}
