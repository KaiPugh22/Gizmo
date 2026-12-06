"""OSC output. The address map is documented in the README."""

from __future__ import annotations

import logging
import time

from pythonosc.udp_client import SimpleUDPClient

from crown.cards.mapping import Reading
from crown.config import OscOutputConfig
from crown.state.features import StateFeatures
from crown.types import ChannelQuality, Event, WindowFeatures

log = logging.getLogger(__name__)


class OscOutput:
    """Fire-and-forget UDP. Nothing has to be listening."""

    def __init__(self, cfg: OscOutputConfig) -> None:
        self.cfg = cfg
        self._client: SimpleUDPClient | None = None
        # OSC floats are 32-bit, which cannot hold a unix timestamp to better
        # than a second, so event times go out relative to this epoch.
        self._t0 = time.time()

    def open(self) -> None:
        if not self.cfg.enabled:
            return
        self._t0 = time.time()
        self._client = SimpleUDPClient(self.cfg.host, self.cfg.port)
        log.info("OSC -> %s:%d", self.cfg.host, self.cfg.port)

    def close(self) -> None:
        self._client = None

    def _send(self, address: str, args: list) -> None:
        if self._client is None:
            return
        try:
            self._client.send_message(address, args)
        except OSError as err:  # a missing receiver must never kill a reading
            log.debug("OSC send failed: %s", err)

    # -- messages ----------------------------------------------------------
    def bands(self, window: WindowFeatures) -> None:
        for band in window.absolute:
            self._send(
                f"/crown/band/{band}",
                [window.mean_relative(band), window.mean_absolute(band)]
                + [float(v) for v in window.relative[band]],
            )
        self._send("/crown/bands", [window.mean_relative(b) for b in window.relative])

    def quality(self, quality: tuple[ChannelQuality, ...]) -> None:
        args: list[float | str] = []
        for q in quality:
            args += [q.channel, q.score, q.rms_uv, q.line_noise_ratio, int(q.railed)]
        overall = sum(q.score for q in quality) / len(quality) if quality else 0.0
        self._send("/crown/quality", [overall, *args])

    def event(self, event: Event) -> None:
        self._send(
            f"/crown/event/{event.kind}",
            [event.t - self._t0, event.magnitude, event.duration, event.channel],
        )

    def phase(self, name: str, seconds_remaining: float) -> None:
        self._send("/crown/phase", [name, float(seconds_remaining)])

    def state(self, features: StateFeatures) -> None:
        self._send(
            "/crown/state",
            [
                features.dominant_band,
                features.relative_change_db.get("delta", 0.0),
                features.relative_change_db.get("theta", 0.0),
                features.relative_change_db.get("alpha", 0.0),
                features.relative_change_db.get("beta", 0.0),
                features.stability,
                features.movement_g,
                float(features.heart_rate_bpm or 0.0),
            ],
        )

    def card(self, reading: Reading) -> None:
        card = reading.card
        self._send(
            "/crown/card",
            [
                card.name,
                card.arcana,
                card.suit or "",
                card.rank or "",
                int(card.rank_index or 0),
                int(card.reversed),
                reading.explanation,
                reading.draw_probability,
                reading.margin_db,
            ],
        )
