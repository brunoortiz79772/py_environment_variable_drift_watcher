"""Core drift-detection logic.

Design choices worth stating up front:

* Only string values are supported. ``os.environ`` maps names to strings, and the
  watcher is meant to observe the real process environment, so anything that is not
  a string is rejected at snapshot time rather than coerced. Coercion would hide
  bugs in callers who inject a fake environment.
* A missing variable is represented as ``None``, not as an empty string. "unset"
  and "set to empty" are different states and the drift event keeps them apart.
* Events are emitted as plain dictionaries with string keys, so they can be
  serialized without a custom encoder.
"""

from __future__ import annotations

import os
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional


class DriftWatcher:
    """Snapshot a mapping of environment variables and detect later changes.

    The watcher is intentionally not a background thread. Callers decide when a
    snapshot is taken, which keeps the class deterministic and testable. A clock
    function is accepted so tests never depend on wall-clock time.

    Args:
        environ: The mapping to observe. Defaults to ``os.environ``.
        clock: Zero-argument callable returning a comparable timestamp. Defaults
            to ``time.monotonic``.
    """

    def __init__(
        self,
        environ: Optional[Mapping[str, str]] = None,
        clock: Optional[Callable[[], float]] = None,
    ) -> None:
        if clock is None:
            import time

            clock = time.monotonic
        self._environ: Mapping[str, str] = os.environ if environ is None else environ
        self._clock: Callable[[], float] = clock
        self._baseline: Dict[str, Optional[str]] = {}
        self._has_baseline: bool = False

    def snapshot(self) -> None:
        """Capture the current environment as the baseline.

        Calling this again replaces the baseline entirely, including dropping
        names that are no longer present.
        """
        self._baseline = self._read()
        self._has_baseline = True

    def baseline(self) -> Dict[str, Optional[str]]:
        """Return a copy of the baseline snapshot.

        Raises:
            RuntimeError: if no snapshot has been taken yet.
        """
        if not self._has_baseline:
            raise RuntimeError("no snapshot has been taken")
        return dict(self._baseline)

    def check(self) -> List[Dict[str, Any]]:
        """Compare the live environment against the baseline.

        Returns:
            A list of drift events, one per variable whose value changed. Each
            event is a dict with keys ``name``, ``old``, ``new``, and ``at``.
            ``old`` and ``new`` are ``None`` when the variable was absent.

        Raises:
            RuntimeError: if no snapshot has been taken yet.
        """
        if not self._has_baseline:
            raise RuntimeError("no snapshot has been taken")
        current = self._read()
        events: List[Dict[str, Any]] = []
        for name in self._changed_names(current):
            events.append(
                {
                    "name": name,
                    "old": self._baseline.get(name),
                    "new": current.get(name),
                    "at": self._clock(),
                }
            )
        return events

    def _read(self) -> Dict[str, Optional[str]]:
        out: Dict[str, Optional[str]] = {}
        for name, value in self._environ.items():
            if not isinstance(name, str):
                raise TypeError("environment variable names must be strings")
            if not isinstance(value, str):
                raise TypeError(
                    "environment variable values must be strings, got %r for %r"
                    % (value, name)
                )
            out[name] = value
        return out

    def _changed_names(self, current: Mapping[str, Optional[str]]) -> Iterable[str]:
        names = set(self._baseline) | set(current)
        for name in sorted(names):
            if self._baseline.get(name) != current.get(name):
                yield name
