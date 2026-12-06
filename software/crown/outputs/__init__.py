"""Outputs: OSC, console, CSV recording and the live plot."""

from crown.outputs.osc import OscOutput
from crown.outputs.recorder import Recorder, new_recording_dir

__all__ = ["OscOutput", "Recorder", "new_recording_dir"]
