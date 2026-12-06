# py_environment_variable_drift_watcher

Snapshots process environment variables and reports a structured event when any
observed value changes afterwards.

```python
import os

from py_environment_variable_drift_watcher import DriftWatcher

watcher = DriftWatcher()
watcher.snapshot()

# ... later, after something may have mutated os.environ ...
os.environ["PATH"] = "/custom/bin"

for event in watcher.check():
    print(event)
    # {'name': 'PATH', 'old': '/usr/bin:/bin', 'new': '/custom/bin', 'at': 12345.678}
```

The watcher reads from the mapping passed to the constructor, which defaults to
``os.environ``. Passing a plain dict is the intended way to test it, and also the
way to observe an environment you obtained somewhere else.

## Why this exists

Long-running processes sometimes have their environment mutated in ways that are
invisible until something fails far away. The common alternative is to compare
dicts by hand at each call site, which duplicates the "was it unset or set to
empty?" decision and tends to drop the timestamp. This library makes one decision
about that edge and keeps it in one place: an absent variable is ``None``, an
empty variable is ``""``, and the two are never conflated.

The trade-off is that the watcher does not run in a background thread or install
any hooks. It only reports what you ask it to report, when you ask. That keeps it
deterministic and free of third-party dependencies, at the cost of not catching a
change that happens and is reverted between two calls to ``check``.

## API

- ``DriftWatcher(environ=None, clock=None)``: ``environ`` defaults to
  ``os.environ``; ``clock`` defaults to ``time.monotonic`` and is called once per
  emitted event.
- ``snapshot()``: records the current state as the baseline. Calling it again
  replaces the baseline.
- ``baseline()``: returns a copy of the recorded baseline. Raises
  ``RuntimeError`` if no snapshot has been taken.
- ``check()``: returns a list of event dicts, sorted by variable name. Each event
  has keys ``name``, ``old``, ``new``, and ``at``. Raises ``RuntimeError`` if no
  snapshot has been taken.

## Edge cases

Values must be strings and names must be strings; anything else raises
``TypeError`` during ``snapshot`` or ``check``. This is deliberate, because
silently coercing a value would hide a bug in the caller's fake environment.

The watcher does not detect a variable that changed and then changed back
between two calls. If you need that, call ``check`` more often.
