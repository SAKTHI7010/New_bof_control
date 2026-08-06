"""
Global playback controller.

There is ONE playback position (idx) shared by every screen.  The transport
in the header drives it; panels subscribe with an on_frame(idx) callback and
are notified together, so the synoptic, KPIs, all charts and the dry-blow
gauge advance in lock-step - exactly like the single-DOM web console.
"""
from __future__ import annotations


# speed multiplier -> engine seconds advanced per real second
SPEEDS = [("20x", 20), ("50x", 50), ("120x", 120), ("300x", 300), ("Max", 600)]
FRAME_MS = 40                      # render tick ~25 fps


class PlaybackController:
    def __init__(self, root, heat):
        self.root = root
        self.heat = heat
        self.idx = 0
        self.playing = False
        self.speed = 50               # default 50x (matches web default)
        self._acc = 0.0
        self._subs = []               # list of on_frame callbacks
        self._play_cbs = []           # notified when play-state changes
        self._after = None

    # -- subscription -------------------------------------------------
    def subscribe(self, cb):
        self._subs.append(cb)

    def on_playstate(self, cb):
        self._play_cbs.append(cb)

    def _emit(self):
        i = min(self.idx, self.heat.n - 1)
        for cb in self._subs:
            cb(i)

    def _emit_playstate(self):
        for cb in self._play_cbs:
            cb(self.playing)

    # -- transport actions --------------------------------------------
    def set_speed(self, mult: int):
        self.speed = mult

    def play_pause(self):
        if self.idx >= self.heat.n - 1:
            self.idx = 0
        self.playing = not self.playing
        self._acc = 0.0
        self._emit_playstate()
        if self.playing:
            self._schedule()

    def pause(self):
        if self.playing:
            self.playing = False
            self._emit_playstate()

    def step(self, d: int):
        self.pause()
        self.idx = max(0, min(self.heat.n - 1, self.idx + d))
        self._emit()

    def reset(self):
        self.pause()
        self.idx = 0
        self._emit()

    def scrub_to(self, frac: float):
        self.pause()
        self.idx = int(round(frac * (self.heat.n - 1)))
        self._emit()

    def seek(self, idx: int):
        self.idx = max(0, min(self.heat.n - 1, idx))
        self._emit()

    # -- loop ---------------------------------------------------------
    def _schedule(self):
        self._after = self.root.after(FRAME_MS, self._tick)

    def _tick(self):
        if not self.playing:
            return
        self._acc += self.speed * (FRAME_MS / 1000.0)
        if self._acc >= 1:
            adv = int(self._acc)
            self._acc -= adv
            self.idx = min(self.heat.n - 1, self.idx + adv)
            if self.idx >= self.heat.n - 1:
                self.playing = False
                self._emit_playstate()
            self._emit()
        if self.playing:
            self._schedule()

    def refresh(self):
        """Force a redraw at the current position (e.g. after recompute)."""
        self._emit()
