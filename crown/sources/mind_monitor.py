"""Fallback source: the Mind Monitor phone app streaming OSC over wifi.

Mind Monitor sends one OSC message per EEG sample, so timestamps are
reconstructed from arrival time and the nominal sample rate.
"""

from __future__ import annotations

import logging
import threading
import time
from collections import deque

import numpy as np
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import ThreadingOSCUDPServer

from crown.config import OscSourceConfig
from crown.sources.base import Source
from crown.types import Chunk

log = logging.getLogger(__name__)

CHANNELS = ("TP9", "AF7", "AF8", "TP10")
IMU_CHANNELS = ("accel_x", "accel_y", "accel_z", "gyro_x", "gyro_y", "gyro_z")


class MindMonitorOSCSource(Source):
    name = "mind-monitor"

    def __init__(self, cfg: OscSourceConfig) -> None:
        self.cfg = cfg
        self._lock = threading.Lock()
        self._eeg: deque[tuple[float, list[float]]] = deque(maxlen=60_000)
        self._acc: deque[tuple[float, list[float]]] = deque(maxlen=10_000)
        self._gyro: deque[tuple[float, list[float]]] = deque(maxlen=10_000)
        self._ppg: deque[tuple[float, list[float]]] = deque(maxlen=10_000)
        self._server: ThreadingOSCUDPServer | None = None
        self._thread: threading.Thread | None = None
        self._n_eeg = 0
        self._t0 = 0.0

    def open(self) -> None:
        dispatcher = Dispatcher()
        dispatcher.map("/muse/eeg", self._on_eeg)
        dispatcher.map("/muse/acc", self._on_acc)
        dispatcher.map("/muse/gyro", self._on_gyro)
        dispatcher.map("/muse/ppg", self._on_ppg)
        dispatcher.set_default_handler(lambda *_: None)
        self._t0 = time.time()
        self._server = ThreadingOSCUDPServer((self.cfg.host, self.cfg.port), dispatcher)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        log.info(
            "listening for Mind Monitor OSC on %s:%d (set the app's target to this laptop)",
            self.cfg.host,
            self.cfg.port,
        )

    def close(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    # -- OSC handlers (called on the server thread) ------------------------
    def _on_eeg(self, _addr: str, *args: float) -> None:
        with self._lock:
            # Reconstruct a regular clock; Mind Monitor has no sample timestamps.
            t = self._t0 + self._n_eeg / self.cfg.sample_rate
            self._n_eeg += 1
            self._eeg.append((t, [float(a) for a in args[:4]]))

    def _on_acc(self, _addr: str, *args: float) -> None:
        with self._lock:
            self._acc.append((time.time(), [float(a) for a in args[:3]]))

    def _on_gyro(self, _addr: str, *args: float) -> None:
        with self._lock:
            self._gyro.append((time.time(), [float(a) for a in args[:3]]))

    def _on_ppg(self, _addr: str, *args: float) -> None:
        with self._lock:
            self._ppg.append((time.time(), [float(a) for a in args[:3]]))

    # -- data --------------------------------------------------------------
    def _drain(self, buf: deque) -> tuple[np.ndarray, np.ndarray]:
        if not buf:
            return np.empty(0), np.empty((0, 0))
        items = list(buf)
        buf.clear()
        ts = np.array([t for t, _ in items], dtype=float)
        data = np.array([v for _, v in items], dtype=float).T
        return ts, data

    def read(self) -> list[Chunk]:
        with self._lock:
            eeg_ts, eeg = self._drain(self._eeg)
            acc_ts, acc = self._drain(self._acc)
            gyro_ts, gyro = self._drain(self._gyro)
            ppg_ts, ppg = self._drain(self._ppg)

        chunks: list[Chunk] = []
        if eeg_ts.size and eeg.shape[0] == 4:
            chunks.append(Chunk("eeg", eeg_ts, eeg, CHANNELS, self.cfg.sample_rate))
        if acc_ts.size:
            n = acc.shape[1]
            if gyro_ts.size and gyro.shape[1] >= n:
                data = np.vstack([acc, gyro[:, :n]])
                names = IMU_CHANNELS
            else:
                data, names = acc, IMU_CHANNELS[:3]
            fs = float(1.0 / np.median(np.diff(acc_ts))) if acc_ts.size > 1 else 52.0
            chunks.append(Chunk("imu", acc_ts, data, names, fs))
        if ppg_ts.size:
            fs = float(1.0 / np.median(np.diff(ppg_ts))) if ppg_ts.size > 1 else 64.0
            names = tuple(f"ppg{i}" for i in range(ppg.shape[0]))
            chunks.append(Chunk("ppg", ppg_ts, ppg, names, fs))
        return chunks

    @property
    def eeg_channels(self) -> tuple[str, ...]:
        return CHANNELS

    @property
    def eeg_sample_rate(self) -> float:
        return self.cfg.sample_rate
