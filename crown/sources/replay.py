"""Replay a recording made by `crown record`, with no headset attached."""

from __future__ import annotations

import csv
import json
import time
from pathlib import Path

import numpy as np

from crown.config import ReplayConfig
from crown.sources.base import Source
from crown.types import Chunk, StreamKind

_FILES: dict[StreamKind, str] = {"eeg": "eeg.csv", "imu": "imu.csv", "ppg": "ppg.csv"}


def _read_csv(path: Path) -> tuple[tuple[str, ...], np.ndarray, np.ndarray]:
    with path.open(newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        rows = np.array([[float(v) for v in row] for row in reader if row], dtype=float)
    if rows.size == 0:
        return tuple(header[1:]), np.empty(0), np.empty((len(header) - 1, 0))
    return tuple(header[1:]), rows[:, 0], rows[:, 1:].T


class FileReplaySource(Source):
    """Reads back the CSVs in a recording directory at the original pace."""

    name = "replay"

    def __init__(self, path: str | Path, cfg: ReplayConfig | None = None) -> None:
        self.path = Path(path)
        self.cfg = cfg or ReplayConfig()
        self._streams: dict[StreamKind, dict] = {}
        self._t_start = 0.0
        self._wall_start = 0.0
        self._channels: tuple[str, ...] = ()
        self._fs = 256.0

    def open(self) -> None:
        directory = self.path if self.path.is_dir() else self.path.parent
        if self.path.is_file():
            # Allow pointing straight at eeg.csv.
            candidates: dict[StreamKind, Path] = {"eeg": self.path}
            for kind, name in _FILES.items():
                if kind != "eeg" and (directory / name).exists():
                    candidates[kind] = directory / name
        else:
            candidates = {
                kind: directory / name
                for kind, name in _FILES.items()
                if (directory / name).exists()
            }
        if "eeg" not in candidates:
            raise FileNotFoundError(f"no eeg.csv found in {directory}")

        # Packet arrival times imply ~265.7 Hz for a 256 Hz Muse, which would shift every
        # band edge by ~4%. Prefer the rate the recorder stored.
        nominal: float | None = None
        meta_file = directory / "session.json"
        if meta_file.exists():
            try:
                nominal = float(json.loads(meta_file.read_text())["sample_rate"])
            except (ValueError, KeyError, TypeError, OSError):
                nominal = None

        starts: list[float] = []
        for kind, file in candidates.items():
            channels, ts, data = _read_csv(file)
            if ts.size == 0:
                continue
            fs = float(1.0 / np.median(np.diff(ts))) if ts.size > 1 else 256.0
            if kind == "eeg" and nominal:
                fs = nominal
            self._streams[kind] = {
                "channels": channels,
                "ts": ts,
                "data": data,
                "fs": round(fs, 3),
                "pos": 0,
            }
            starts.append(float(ts[0]))
        eeg = self._streams["eeg"]
        self._channels = eeg["channels"]
        self._fs = eeg["fs"]
        self._t_start = min(starts)
        self._wall_start = time.time()
        self._fast_horizon = self._t_start

    def close(self) -> None:
        self._streams.clear()

    def read(self) -> list[Chunk]:
        if self.cfg.realtime:
            horizon = self._t_start + (time.time() - self._wall_start)
        else:
            # One second of every stream per read, cut by timestamp. Stepping each stream by
            # its own nominal sample count let the IMU drift behind the EEG (~0.8 s a minute).
            self._fast_horizon += 1.0
            horizon = self._fast_horizon
        chunks: list[Chunk] = []
        for kind, s in self._streams.items():
            pos = s["pos"]
            ts = s["ts"]
            if pos >= ts.size:
                continue
            end = int(np.searchsorted(ts, horizon, side="right"))
            if end <= pos:
                continue
            chunks.append(
                Chunk(
                    kind=kind,
                    timestamps=ts[pos:end].copy(),
                    data=s["data"][:, pos:end].copy(),
                    channels=s["channels"],
                    sample_rate=s["fs"],
                )
            )
            s["pos"] = end
        return chunks

    @property
    def exhausted(self) -> bool:
        return all(s["pos"] >= s["ts"].size for s in self._streams.values()) if self._streams else True

    @property
    def eeg_channels(self) -> tuple[str, ...]:
        return self._channels

    @property
    def eeg_sample_rate(self) -> float:
        return self._fs
