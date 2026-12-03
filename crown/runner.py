"""The shared acquisition loop: source -> pipeline -> outputs."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from crown.config import Config
from crown.outputs.osc import OscOutput
from crown.outputs.recorder import Recorder
from crown.processing.pipeline import Pipeline, PipelineOutput
from crown.sources.base import Source

POLL_SECONDS = 0.05


@dataclass
class Runner:
    """Owns the source, pipeline, recorder and OSC client for one run."""

    source: Source
    cfg: Config
    recorder: Recorder | None = None
    osc: OscOutput | None = None

    def __post_init__(self) -> None:
        self.pipeline: Pipeline | None = None

    def open(self) -> None:
        self.source.open()
        self.pipeline = Pipeline(self.source.eeg_channels, self.source.eeg_sample_rate, self.cfg)
        if self.osc is not None:
            self.osc.open()

    def close(self) -> None:
        self.source.close()
        if self.osc is not None:
            self.osc.close()
        if self.recorder is not None:
            self.recorder.close()

    def step(self) -> PipelineOutput:
        """Pull whatever is available and push it through the pipeline once."""
        assert self.pipeline is not None, "call open() first"
        out = self.pipeline.push(self.source.read())
        if self.recorder is not None:
            for chunk in (*out.eeg, *out.imu, *out.ppg):
                self.recorder.write_chunk(chunk)
            for window in out.windows:
                self.recorder.write_window(window)
            for event in out.events:
                self.recorder.write_event(event)
        if self.osc is not None:
            for window in out.windows:
                self.osc.bands(window)
                self.osc.quality(window.quality)
            for event in out.events:
                self.osc.event(event)
        return out

    def run(
        self,
        on_output: Callable[[PipelineOutput], None],
        *,
        seconds: float | None = None,
        until: Callable[[], bool] | None = None,
    ) -> None:
        """Loop until `seconds` elapse, `until()` is true, or the source runs dry."""
        started = time.time()
        while True:
            out = self.step()
            on_output(out)
            if seconds is not None and time.time() - started >= seconds:
                return
            if until is not None and until():
                return
            if self.source.exhausted and not out.eeg:
                return
            time.sleep(POLL_SECONDS)

    def __enter__(self) -> "Runner":
        self.open()
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def build_runner(
    cfg: Config,
    source: Source,
    *,
    record_dir: str | None = None,
    osc: bool | None = None,
) -> Runner:
    enable_osc = cfg.outputs.osc.enabled if osc is None else osc
    return Runner(
        source=source,
        cfg=cfg,
        recorder=Recorder(record_dir) if record_dir else None,
        osc=OscOutput(cfg.outputs.osc) if enable_osc else None,
    )
