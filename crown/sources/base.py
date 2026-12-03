"""The data-source interface.

Everything downstream depends only on this. Swapping the Muse for the custom
ADS1299 board later means adding one file here, not touching the pipeline.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from types import TracebackType

from crown.types import Chunk


class Source(ABC):
    """A timestamped multi-stream sample source.

    Implementations must be non-blocking in :meth:`read`: return whatever is
    available right now, possibly nothing.
    """

    name: str = "source"

    # -- lifecycle ---------------------------------------------------------
    @abstractmethod
    def open(self) -> None:
        """Connect, negotiate and start streaming. Raises on failure."""

    @abstractmethod
    def close(self) -> None:
        """Stop streaming and release the device. Must be safe to call twice."""

    @abstractmethod
    def read(self) -> list[Chunk]:
        """Return all samples buffered since the last call."""

    # -- description -------------------------------------------------------
    @property
    @abstractmethod
    def eeg_channels(self) -> tuple[str, ...]:
        """Channel names in row order, e.g. ("TP9", "AF7", "AF8", "TP10")."""

    @property
    @abstractmethod
    def eeg_sample_rate(self) -> float:
        ...

    def set_condition(self, name: str) -> None:
        """Tell a *simulated* source what the wearer is being asked to do.

        Real sources ignore this. It exists so the validation tests can run
        end to end with no headset attached.
        """
        return None

    @property
    def exhausted(self) -> bool:
        """True when a finite source (a file) has nothing left to give."""
        return False

    def describe(self) -> str:
        chans = ", ".join(self.eeg_channels)
        return f"{self.name}: {len(self.eeg_channels)} EEG ch @ {self.eeg_sample_rate:g} Hz [{chans}]"

    # -- context manager ---------------------------------------------------
    def __enter__(self) -> "Source":
        self.open()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()
