import unittest

from cache_sim.models import Request, Resource
from cache_sim.simulator import simulate


class SizeGatedSieveTests(unittest.TestCase):
    def replay(self, sizes, trace, policy="size-gated-sieve"):
        resources = {key: Resource(key, size, 80) for key, size in sizes.items()}
        events = []
        summary = simulate(resources, [Request("reader", key) for key in trace],
                           capacity_bytes=100, policy=policy, on_event=events.append)
        return events, summary

    def test_gate_threshold_and_second_request_is_still_a_miss(self):
        events, summary = self.replay({"a": 25, "b": 26}, "aabbb")
        self.assertEqual([e.hit for e in events], [False, True, False, False, True])
        self.assertEqual([e.cache_used_bytes for e in events], [25, 25, 25, 51, 51])
        self.assertEqual(summary.overall.origin_bytes, 77)

    def test_ghost_window_and_oversized_bypass(self):
        keys = [str(i) for i in range(65)]
        sizes = dict.fromkeys(keys, 30)
        sizes["oversized"] = 101
        events, _ = self.replay(sizes, keys + ["oversized", "0", "2", "2"])
        self.assertEqual([e.cache_used_bytes for e in events[-4:]], [0, 0, 30, 30])
        self.assertTrue(events[-1].hit)

    def test_hand_wrap_and_multiple_evictions(self):
        # Every resident was revisited. The hand clears all four bits, wraps,
        # then removes the oldest two to fit a twice-requested 50-byte file.
        events, _ = self.replay({"a":25, "b":25, "c":25, "d":25, "x":50}, "abcdabcdxx")
        self.assertEqual(events[-2].evicted, ())
        self.assertEqual(events[-1].evicted, ("a", "b"))
        self.assertEqual(events[-1].cache_contents_oldest_first, ("c", "d", "x"))

    def test_scan_displaces_cold_pages_after_free_space_runs_out(self):
        hot = [f"p{i}" for i in range(20)]
        cold = [f"s{i}" for i in range(6)]
        events, _ = self.replay(dict.fromkeys(hot + cold, 4), hot + hot + cold)
        self.assertEqual(events[-2].evicted, ())
        self.assertEqual(events[-1].evicted, ("s0",))

    def test_plain_sieve_admits_on_first_miss(self):
        events, _ = self.replay({"x": 50}, "xx", policy="sieve")
        self.assertEqual([e.hit for e in events], [False, True])
