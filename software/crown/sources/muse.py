"""Muse 2 / Muse S over native BLE, via BrainFlow.

Chosen over muse-lsl because BrainFlow talks CoreBluetooth directly on macOS
(no liblsl, no separate streaming process), and because the same BoardShim API
will cover the custom ADS1299 board later.
"""

from __future__ import annotations

import fcntl
import logging
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

import numpy as np

from crown.config import MuseConfig
from crown.sources.base import Source
from crown.types import Chunk

log = logging.getLogger(__name__)

BOARD_NAMES = {"muse_2": "MUSE_2_BOARD", "muse_s": "MUSE_S_BOARD", "muse_2016": "MUSE_2016_BOARD"}

# The config string that turns PPG on differs by model: p50 for the Muse 2, p61 for
# the Muse S. config_board() does NOT raise for a string the device simply ignores,
# so sending the wrong one looks like success and silently leaves PPG off - which is
# why this sends every candidate and then checks whether data actually arrived.
PPG_COMMANDS = {"muse_2": ("p50", "p61"), "muse_s": ("p61", "p50"), "muse_2016": ()}

# One BLE link, one owner. Two processes streaming the same Muse silently starve each
# other: both connect, then one stops receiving packets and looks like a dead headset.
_LOCK_PATH = Path(tempfile.gettempdir()) / "crown-muse.lock"

# BrainFlow's Muse::prepare_session can deadlock on macOS: it registers its scan callback
# while holding its own lock, and if CoreBluetooth reports the headset at that moment, the
# callback thread waits for that lock while holding the one prepare_session needs. Nothing
# in-process can recover, so the process exits with this code and the caller can retry
# (seen twice in a row on 2026-10-24, with the headset advertising next to the Mac).
CONNECT_HUNG_EXIT = 75


class HeadsetBusy(RuntimeError):
    """Another crown process already holds the headset."""


class MuseSource(Source):
    name = "muse"

    def __init__(self, cfg: MuseConfig) -> None:
        self.cfg = cfg
        self._board = None
        self._eeg_names: tuple[str, ...] = ()
        self._eeg_rows: list[int] = []
        self._fs: float = 256.0
        self._ts_row: int = 0
        self._imu: tuple[list[int], tuple[str, ...], float, int] | None = None
        self._ppg: tuple[list[int], tuple[str, ...], float, int] | None = None
        self._presets = None
        self._lock = None

    # -- lifecycle ---------------------------------------------------------
    def open(self) -> None:
        from brainflow.board_shim import (
            BoardIds,
            BoardShim,
            BrainFlowInputParams,
            BrainFlowPresets,
        )
        from brainflow.exit_codes import BrainFlowError

        self._presets = BrainFlowPresets
        try:
            board_id = int(getattr(BoardIds, BOARD_NAMES[self.cfg.board]))
        except KeyError as err:
            raise ValueError(
                f"unknown muse board {self.cfg.board!r}; expected one of {sorted(BOARD_NAMES)}"
            ) from err

        # With -v, let BrainFlow say why a connection failed - its log is the only
        # place the real reason for BOARD_NOT_READY_ERROR shows up.
        if log.isEnabledFor(logging.DEBUG):
            BoardShim.enable_dev_board_logger()
        else:
            self._acquire_lock()
        BoardShim.disable_board_logger()
        params = BrainFlowInputParams()
        params.mac_address = self.cfg.mac_address
        params.serial_number = self.cfg.serial_number
        params.timeout = self.cfg.timeout

        board = BoardShim(board_id, params)
        try:
            self._prepare_with_retries(board)
        except Exception:
            # Drop this frame's reference too: the traceback keeps the frame alive, and
            # a BoardShim collected during interpreter shutdown raises a confusing
            # "sys.meta_path is None" ctypes error on top of the real one.
            board = None
            self._release_lock()
            raise
        self._board = board

        if self.cfg.enable_ppg:
            candidates = (
                (self.cfg.ppg_command,) if self.cfg.ppg_command
                else PPG_COMMANDS.get(self.cfg.board, ())
            )
            for command in candidates:
                try:
                    board.config_board(command)
                    log.debug("sent PPG config %s", command)
                except BrainFlowError as err:
                    log.debug("config_board(%s) refused: %s", command, err)

        board.start_stream(450_000)
        self._describe_board(BoardShim, board_id)
        # Muse needs a moment before the first packets arrive.
        time.sleep(1.5)
        if self.cfg.enable_ppg:
            self._verify_ppg()

    def _acquire_lock(self) -> None:
        handle = _LOCK_PATH.open("a+")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.seek(0)
            owner = handle.read().strip() or "another process"
            handle.close()
            raise HeadsetBusy(
                f"the headset is already in use by {owner}.\n"
                "  Close that window, or run:  pkill -f 'python -m crown'\n"
                "  Two processes on one Muse starve each other: both connect, then one "
                "stops receiving packets."
            ) from None
        handle.seek(0)
        handle.truncate()
        handle.write(f"pid {os.getpid()}")
        handle.flush()
        self._lock = handle

    def _release_lock(self) -> None:
        if self._lock is None:
            return
        try:
            fcntl.flock(self._lock, fcntl.LOCK_UN)
            self._lock.close()
        except OSError:
            pass
        self._lock = None

    def _prepare_with_retries(self, board, attempts: int = 3) -> None:
        """Muse BLE links fail to come up often enough that one try is not enough.

        A failed attempt can leave the link half-open, so release before retrying.
        """
        from brainflow.exit_codes import BrainFlowError

        last: Exception | None = None
        for attempt in range(1, attempts + 1):
            connected = threading.Event()
            threading.Thread(target=self._exit_if_hung, args=(connected,), daemon=True).start()
            try:
                board.prepare_session()
                return
            except BrainFlowError as err:
                last = err
                log.warning("connect attempt %d/%d failed: %s", attempt, attempts, err)
                try:
                    board.release_session()
                except Exception:  # noqa: BLE001 - nothing to release is fine
                    pass
                if attempt < attempts:
                    time.sleep(2.0)
            finally:
                connected.set()
        message = (
            f"could not connect to the Muse after {attempts} attempts ({last}).\n"
            "  - Is the headset awake? Press the button until the light pulses.\n"
            "  - Is another app holding it (Muse app, Mind Monitor, another crown)?\n"
            "  - Run `crown scan`: if it finds nothing, the headset is asleep or out of range.\n"
            "  - macOS often returns BLE scan results with no device name, and BrainFlow\n"
            "    matches on the name when source.muse.mac_address is blank. Set that\n"
            "    address in config.yaml (crown scan prints it) to connect directly."
        )
        board = None  # see the note in open(): keep the board out of the traceback
        raise RuntimeError(message) from None

    def _exit_if_hung(self, connected: threading.Event) -> None:
        """Watchdog for one prepare_session: BrainFlow gives up by itself after `timeout` s."""
        if connected.wait(self.cfg.timeout + 20.0):
            return
        sys.stderr.write(
            "\nBrainFlow hung while connecting to the Muse (a deadlock inside its Bluetooth scan;\n"
            f"it cannot recover). Exiting with code {CONNECT_HUNG_EXIT} - just run the command again.\n")
        sys.stderr.flush()
        os._exit(CONNECT_HUNG_EXIT)

    def _describe_board(self, BoardShim, board_id: int) -> None:  # noqa: N803
        presets = self._presets
        names = list(BoardShim.get_eeg_names(board_id))
        rows = list(BoardShim.get_eeg_channels(board_id))
        drop = {d.lower() for d in self.cfg.drop_channels}
        keep = [i for i, n in enumerate(names) if n.lower() not in drop]
        self._eeg_names = tuple(names[i] for i in keep)
        self._eeg_rows = [rows[i] for i in keep]
        self._fs = float(BoardShim.get_sampling_rate(board_id))
        self._ts_row = BoardShim.get_timestamp_channel(board_id)

        self._imu = self._optional_stream(BoardShim, board_id, presets.AUXILIARY_PRESET, "imu")
        self._ppg = self._optional_stream(BoardShim, board_id, presets.ANCILLARY_PRESET, "ppg")

    def _verify_ppg(self) -> None:
        """Check PPG actually started, since config_board's silence proves nothing."""
        if self._ppg is None or self._board is None:
            log.warning("no PPG stream on this board; heart rate will be unavailable")
            return
        try:
            data = self._board.get_current_board_data(8, preset=self._presets.ANCILLARY_PRESET)
        except Exception as err:  # noqa: BLE001
            log.debug("PPG check failed: %s", err)
            data = None
        if data is None or not getattr(data, "size", 0):
            self._ppg = None
            log.warning(
                "PPG did not start (tried %s) - heart rate will be unavailable, so the "
                "Wands suit falls back to movement only",
                ", ".join(PPG_COMMANDS.get(self.cfg.board, ())) or "nothing",
            )
        else:
            log.info("PPG streaming")

    def _optional_stream(self, BoardShim, board_id: int, preset, kind: str):  # noqa: N803
        """Look up the rows for accel+gyro or PPG; return None when unavailable."""
        try:
            fs = float(BoardShim.get_sampling_rate(board_id, preset))
            ts = BoardShim.get_timestamp_channel(board_id, preset)
            if kind == "imu":
                rows = list(BoardShim.get_accel_channels(board_id, preset))
                names = ("accel_x", "accel_y", "accel_z")
                try:
                    gyro = list(BoardShim.get_gyro_channels(board_id, preset))
                    rows += gyro
                    names += ("gyro_x", "gyro_y", "gyro_z")
                except Exception:  # noqa: BLE001 - board simply has no gyro
                    pass
            else:
                rows = list(BoardShim.get_ppg_channels(board_id, preset))
                names = tuple(f"ppg{i}" for i in range(len(rows)))
            if not rows:
                return None
            return rows, names, fs, ts
        except Exception as err:  # noqa: BLE001 - preset not supported on this board
            log.debug("no %s stream: %s", kind, err)
            return None

    def close(self) -> None:
        board, self._board = self._board, None
        self._release_lock()
        if board is None:
            return
        try:
            if board.is_prepared():
                board.stop_stream()
                board.release_session()
        except Exception as err:  # noqa: BLE001 - never fail a teardown
            log.debug("error closing Muse: %s", err)

    # -- data --------------------------------------------------------------
    def read(self) -> list[Chunk]:
        if self._board is None:
            return []
        chunks: list[Chunk] = []
        eeg = self._board.get_board_data()
        if eeg.size and eeg.shape[1]:
            chunks.append(
                Chunk(
                    kind="eeg",
                    timestamps=np.asarray(eeg[self._ts_row], dtype=float),
                    data=np.asarray(eeg[self._eeg_rows], dtype=float),
                    channels=self._eeg_names,
                    sample_rate=self._fs,
                )
            )
        for kind, spec, preset in (
            ("imu", self._imu, self._presets.AUXILIARY_PRESET),
            ("ppg", self._ppg, self._presets.ANCILLARY_PRESET),
        ):
            if spec is None:
                continue
            rows, names, fs, ts_row = spec
            try:
                data = self._board.get_board_data(preset=preset)
            except Exception:  # noqa: BLE001
                continue
            if data.size and data.shape[1]:
                chunks.append(
                    Chunk(
                        kind=kind,  # type: ignore[arg-type]
                        timestamps=np.asarray(data[ts_row], dtype=float),
                        data=np.asarray(data[rows], dtype=float),
                        channels=names,
                        sample_rate=fs,
                    )
                )
        return chunks

    @property
    def eeg_channels(self) -> tuple[str, ...]:
        return self._eeg_names

    @property
    def eeg_sample_rate(self) -> float:
        return self._fs
