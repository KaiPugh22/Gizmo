"""Record raw streams, windowed features and events to CSV for later replay."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any, TextIO

from crown import DISCLAIMER, __version__
from crown.types import Chunk, Event, WindowFeatures


def new_recording_dir(root: str | Path, label: str = "session") -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = Path(root) / f"{stamp}-{label}"
    path.mkdir(parents=True, exist_ok=True)
    return path


class Recorder:
    """One directory per recording: eeg.csv, imu.csv, ppg.csv, events.csv, bands.csv."""

    def __init__(self, directory: str | Path) -> None:
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._files: dict[str, TextIO] = {}
        self._writers: dict[str, Any] = {}
        self._counts: dict[str, int] = {}

    # -- internals ---------------------------------------------------------
    def _writer(self, name: str, header: list[str]) -> Any:
        if name not in self._writers:
            fh = (self.dir / f"{name}.csv").open("w", newline="")
            writer = csv.writer(fh)
            writer.writerow(header)
            self._files[name] = fh
            self._writers[name] = writer
            self._counts[name] = 0
        return self._writers[name]

    # -- writing -----------------------------------------------------------
    def write_chunk(self, chunk: Chunk) -> None:
        writer = self._writer(chunk.kind, ["t", *chunk.channels])
        rows = zip(chunk.timestamps.tolist(), *(row.tolist() for row in chunk.data))
        for row in rows:
            writer.writerow([f"{row[0]:.6f}", *(f"{v:.4f}" for v in row[1:])])
        self._counts[chunk.kind] += chunk.n_samples

    def write_event(self, event: Event) -> None:
        writer = self._writer("events", ["t", "kind", "magnitude", "duration", "channel"])
        writer.writerow(
            [f"{event.t:.6f}", event.kind, f"{event.magnitude:.3f}", f"{event.duration:.4f}", event.channel]
        )
        self._counts["events"] += 1

    def write_window(self, window: WindowFeatures) -> None:
        bands = list(window.absolute)
        header = (
            ["t", "accepted", "reject_reason", "quality"]
            + [f"abs_{b}" for b in bands]
            + [f"rel_{b}" for b in bands]
            + [f"q_{c}" for c in window.channels]
        )
        writer = self._writer("bands", header)
        writer.writerow(
            [
                f"{window.t_end:.6f}",
                int(window.accepted),
                window.reject_reason or "",
                f"{window.overall_quality:.3f}",
                *(f"{window.mean_absolute(b):.5f}" for b in bands),
                *(f"{window.mean_relative(b):.5f}" for b in bands),
                *(f"{q.score:.3f}" for q in window.quality),
            ]
        )
        self._counts["bands"] += 1

    def write_meta(self, meta: dict[str, object]) -> None:
        payload = {
            "crown_version": __version__,
            "recorded_at": datetime.now().isoformat(timespec="seconds"),
            "disclaimer": DISCLAIMER,
            "counts": dict(self._counts),
            **meta,
        }
        (self.dir / "session.json").write_text(json.dumps(payload, indent=2, default=str))

    @property
    def counts(self) -> dict[str, int]:
        return dict(self._counts)

    def close(self) -> None:
        for fh in self._files.values():
            fh.close()
        self._files.clear()
        self._writers.clear()

    def __enter__(self) -> "Recorder":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
