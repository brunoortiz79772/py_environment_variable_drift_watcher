"""Public API for py_environment_variable_drift_watcher.

Exports:
    DriftWatcher: snapshots os.environ and reports structured change events.
"""

from .core import DriftWatcher

__all__ = ["DriftWatcher"]
