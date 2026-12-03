"""Data sources. All of them yield :class:`crown.types.Chunk` objects."""

from __future__ import annotations

from crown.config import Config
from crown.sources.base import Source
from crown.sources.mind_monitor import MindMonitorOSCSource
from crown.sources.muse import MuseSource
from crown.sources.replay import FileReplaySource
from crown.sources.synthetic import SyntheticSource

__all__ = [
    "Source",
    "MuseSource",
    "MindMonitorOSCSource",
    "FileReplaySource",
    "SyntheticSource",
    "make_source",
]


def make_source(cfg: Config, kind: str | None = None, path: str | None = None) -> Source:
    """Build the source named by `kind` (default: whatever config.yaml says)."""
    kind = (kind or cfg.source.kind).lower()
    if kind == "muse":
        return MuseSource(cfg.source.muse)
    if kind in {"osc", "mind_monitor", "mind-monitor"}:
        return MindMonitorOSCSource(cfg.source.osc)
    if kind == "replay":
        if not path:
            raise ValueError("the replay source needs a recording path")
        return FileReplaySource(path, cfg.source.replay)
    if kind == "synthetic":
        return SyntheticSource(cfg.source.synthetic)
    raise ValueError(f"unknown source {kind!r}; expected muse, osc, replay or synthetic")
