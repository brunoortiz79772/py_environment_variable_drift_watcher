import unittest

from py_environment_variable_drift_watcher import DriftWatcher


class FakeClock:
    def __init__(self, start=0.0, step=1.0):
        self.now = start
        self.step = step

    def __call__(self):
        value = self.now
        self.now += self.step
        return value


class DriftWatcherTests(unittest.TestCase):
    def test_check_before_snapshot_raises(self):
        watcher = DriftWatcher(environ={})
        with self.assertRaises(RuntimeError):
            watcher.check()

    def test_baseline_before_snapshot_raises(self):
        watcher = DriftWatcher(environ={})
        with self.assertRaises(RuntimeError):
            watcher.baseline()

    def test_no_changes_yields_no_events(self):
        env = {"A": "1", "B": "2"}
        watcher = DriftWatcher(environ=env, clock=FakeClock())
        watcher.snapshot()
        self.assertEqual(watcher.check(), [])

    def test_value_change_is_reported(self):
        env = {"A": "1"}
        clock = FakeClock(start=10.0, step=0.0)
        watcher = DriftWatcher(environ=env, clock=clock)
        watcher.snapshot()
        env["A"] = "2"
        events = watcher.check()
        self.assertEqual(
            events,
            [{"name": "A", "old": "1", "new": "2", "at": 10.0}],
        )

    def test_unset_variable_is_reported_as_none(self):
        env = {"A": "1"}
        watcher = DriftWatcher(environ=env, clock=FakeClock())
        watcher.snapshot()
        del env["A"]
        events = watcher.check()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["name"], "A")
        self.assertEqual(events[0]["old"], "1")
        self.assertIsNone(events[0]["new"])

    def test_new_variable_is_reported_as_none_old(self):
        env = {}
        watcher = DriftWatcher(environ=env, clock=FakeClock())
        watcher.snapshot()
        env["NEW"] = "x"
        events = watcher.check()
        self.assertEqual(len(events), 1)
        self.assertIsNone(events[0]["old"])
        self.assertEqual(events[0]["new"], "x")

    def test_empty_string_is_distinct_from_unset(self):
        env = {"A": ""}
        watcher = DriftWatcher(environ=env, clock=FakeClock())
        watcher.snapshot()
        del env["A"]
        events = watcher.check()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["old"], "")
        self.assertIsNone(events[0]["new"])

    def test_events_are_sorted_by_name(self):
        env = {"Z": "1", "A": "1", "M": "1"}
        watcher = DriftWatcher(environ=env, clock=FakeClock())
        watcher.snapshot()
        env["Z"] = "2"
        env["A"] = "2"
        env["M"] = "2"
        names = [event["name"] for event in watcher.check()]
        self.assertEqual(names, ["A", "M", "Z"])

    def test_baseline_returns_copy(self):
        env = {"A": "1"}
        watcher = DriftWatcher(environ=env, clock=FakeClock())
        watcher.snapshot()
        copy = watcher.baseline()
        copy["A"] = "mutated"
        self.assertEqual(watcher.baseline(), {"A": "1"})

    def test_re_snapshot_replaces_baseline(self):
        env = {"A": "1"}
        watcher = DriftWatcher(environ=env, clock=FakeClock())
        watcher.snapshot()
        env["A"] = "2"
        watcher.snapshot()
        self.assertEqual(watcher.check(), [])

    def test_non_string_value_rejected(self):
        watcher = DriftWatcher(environ={"A": 1}, clock=FakeClock())
        with self.assertRaises(TypeError):
            watcher.snapshot()

    def test_non_string_name_rejected(self):
        watcher = DriftWatcher(environ={1: "x"}, clock=FakeClock())
        with self.assertRaises(TypeError):
            watcher.snapshot()

    def test_clock_is_used_per_event(self):
        env = {"A": "1", "B": "1"}
        clock = FakeClock(start=0.0, step=5.0)
        watcher = DriftWatcher(environ=env, clock=clock)
        watcher.snapshot()
        env["A"] = "2"
        env["B"] = "2"
        events = watcher.check()
        self.assertEqual([event["at"] for event in events], [0.0, 5.0])


if __name__ == "__main__":
    unittest.main()
