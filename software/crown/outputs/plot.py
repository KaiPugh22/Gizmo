"""Live plot of raw EEG and band powers (pyqtgraph). Optional dependency."""

from __future__ import annotations

import logging
import os
import stat
import sys
from collections import deque
from pathlib import Path

import numpy as np

from crown.config import Config
from crown.processing.pipeline import PipelineOutput
from crown.sources.base import Source

log = logging.getLogger(__name__)

_PEN_COLOURS = ["#7fd1ff", "#ffd479", "#ff8fa3", "#9effa0", "#d1b3ff", "#ffffff"]
_INSTALL_HINT = (
    "live plotting needs the Qt extras:  uv pip install -e '.[plot]'\n"
    "If they are installed and Qt still refuses to start ('could not find the Qt "
    "platform plugin'), try again from Terminal.app - some editor and agent shells "
    "cannot load Qt's plugin bundles. `crown stream` needs no Qt at all."
)


def _unhide(directory: Path) -> bool:
    """Clear the macOS UF_HIDDEN flag on a Qt plugin tree.

    uv marks everything it installs into a venv as hidden. Qt enumerates its
    plugin directories with QDir, which skips hidden entries by default, so it
    finds no platform plugin and aborts with "could not find the Qt platform
    plugin" - even though the files are present, readable and loadable. Clearing
    the flag on the plugin tree is the whole fix; it is reapplied on reinstall,
    so this runs every time rather than once by hand.
    """
    if sys.platform != "darwin" or not hasattr(os, "chflags"):
        return False
    changed = False
    for path in [directory, *directory.rglob("*")]:
        try:
            flags = path.stat().st_flags
        except OSError:
            continue
        if flags & stat.UF_HIDDEN:
            try:
                os.chflags(path, flags & ~stat.UF_HIDDEN)
                changed = True
            except OSError as err:
                log.debug("could not unhide %s: %s", path, err)
    return changed


def _ensure_qt_plugin_path() -> None:
    """Point Qt at the plugins shipped with the installed binding, and unhide them.

    Two separate problems, both of which stop Qt starting: under a uv-managed
    interpreter Qt looks next to the python executable instead of inside the
    wheel, and uv's installed files carry the macOS hidden flag, which makes Qt
    enumerate an empty plugin directory.
    """
    for package in ("PyQt6", "PySide6"):
        try:
            module = __import__(package)
        except ImportError:
            continue
        root = Path(module.__file__).parent
        for candidate in (root / "Qt6" / "plugins", root / "Qt" / "plugins", root / "plugins"):
            if not (candidate / "platforms").is_dir():
                continue
            if _unhide(candidate):
                log.info("cleared the macOS hidden flag on %s so Qt can see its plugins", candidate)
            os.environ.setdefault("QT_QPA_PLATFORM_PLUGIN_PATH", str(candidate / "platforms"))
            os.environ.setdefault("QT_PLUGIN_PATH", str(candidate))
            return


class LivePlot:
    """A two-panel window: raw traces on top, relative band powers below."""

    def __init__(self, source: Source, cfg: Config, seconds: float = 5.0) -> None:
        _ensure_qt_plugin_path()
        try:
            import pyqtgraph as pg
            from pyqtgraph.Qt import QtWidgets
        except ImportError as err:  # pragma: no cover - depends on the environment
            raise SystemExit(f"{_INSTALL_HINT}\n({err})") from err

        self.pg = pg
        self.cfg = cfg
        self.channels = source.eeg_channels
        self.fs = source.eeg_sample_rate
        self.n = int(seconds * self.fs)
        self._raw = np.zeros((len(self.channels), self.n))
        self._offset = 150.0  # uV between stacked traces
        self._band_history: dict[str, deque[float]] = {
            b: deque(maxlen=400) for b in cfg.processing.bands
        }

        pg.setConfigOptions(antialias=True, background="#12101a", foreground="#c8c2d8")
        self.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
        self.win = pg.GraphicsLayoutWidget(title="Tarot Crown - live EEG")
        self.win.resize(1100, 720)

        top = self.win.addPlot(row=0, col=0, title="Raw EEG (filtered, stacked)")
        top.setYRange(-self._offset, self._offset * len(self.channels))
        top.showGrid(x=True, y=True, alpha=0.2)
        top.getAxis("left").setTicks(
            [[(i * self._offset, c) for i, c in enumerate(self.channels)]]
        )
        self._curves = [
            top.plot(pen=pg.mkPen(_PEN_COLOURS[i % len(_PEN_COLOURS)], width=1))
            for i in range(len(self.channels))
        ]

        bottom = self.win.addPlot(row=1, col=0, title="Relative band power")
        bottom.addLegend(offset=(-10, 10))
        bottom.setYRange(0, 1)
        bottom.showGrid(x=True, y=True, alpha=0.2)
        self._band_curves = {
            band: bottom.plot(
                pen=pg.mkPen(_PEN_COLOURS[i % len(_PEN_COLOURS)], width=2), name=band
            )
            for i, band in enumerate(cfg.processing.bands)
        }
        self.win.show()

    def update(self, out: PipelineOutput) -> None:
        for chunk in out.eeg:
            n = min(chunk.n_samples, self.n)
            self._raw = np.roll(self._raw, -n, axis=1)
            self._raw[:, -n:] = chunk.data[:, -n:]
        if out.eeg:
            centred = self._raw - np.mean(self._raw, axis=1, keepdims=True)
            for i, curve in enumerate(self._curves):
                curve.setData(centred[i] + i * self._offset)
        for window in out.windows:
            for band in self._band_history:
                self._band_history[band].append(window.mean_relative(band))
        if out.windows:
            for band, curve in self._band_curves.items():
                curve.setData(np.array(self._band_history[band]))
        self.app.processEvents()

    @property
    def closed(self) -> bool:
        return not self.win.isVisible()

    def close(self) -> None:
        self.win.close()
