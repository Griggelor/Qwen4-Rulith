import unittest

from cache_smoke import execute, prefix_length, validate


def response(prompt, cached, tokens):
    return {"truncated": False, "tokens_evaluated": len(prompt),
            "tokens_predicted": len(tokens), "stop_type": "limit", "tokens": tokens,
            "timings": {"cache_n": cached, "prompt_n": len(prompt)-cached,
                        "predicted_n": len(tokens), "prompt_ms": 0 if cached == len(prompt) else 5,
                        "predicted_ms": 10}}


class CacheSmokeTests(unittest.TestCase):
    def test_prefix(self):
        self.assertEqual(prefix_length([1,2,3], [1,2,4]), 2)
        self.assertEqual(prefix_length([1,2], [1,2,3]), 2)

    def test_cached_bounds_and_counters(self):
        prompt = [1,2,3,4]
        self.assertEqual(validate(response(prompt, 4, [9]), prompt, 1, "off", 4, 1)[0]["cached_tokens"], 4)
        with self.assertRaises(ValueError):
            validate(response(prompt, 3, [9]), prompt, 1, "off", 2, 1)
        r = response(prompt, 2, [9])
        r["timings"]["prompt_n"] = 1
        with self.assertRaises(ValueError):
            validate(r, prompt, 1, "off", 2, 1)
        with self.assertRaises(ValueError):
            validate(response(prompt, 1, [9]), prompt, 1, "off", 0, 1)

    def simulate(self, reuse=True, divergent=False, overreuse=False):
        previous = []
        calls = []
        def request(prompt, cache):
            nonlocal previous
            cached = prefix_length(previous, prompt) if cache and reuse else 0
            if overreuse and len(calls) == 4:
                cached = len(prompt)
            tokens = [100,101] if not (divergent and len(calls)==4) else [200,201]
            previous = prompt + tokens
            calls.append(cache)
            return response(prompt, cached, tokens), 1
        r = execute(list(range(20)), [100,22], 99, 2, "off", request)
        self.assertEqual(calls, [False, True, True, False, True, False])
        return r

    def test_identical_append_edit(self):
        r = self.simulate()
        self.assertEqual(r["state"], "GREEDY_MATCH_WITH_REUSE")
        self.assertEqual([x["reused_tokens"] for x in r["cases"]], [20,21,18])
        self.assertNotIn("tokens", r["rows"]["edit_warm"])

    def test_legitimate_reprocessing(self):
        self.assertEqual(self.simulate(reuse=False)["state"], "GREEDY_MATCH_REUSE_INCOMPLETE")

    def test_divergence_and_stale_cache(self):
        self.assertEqual(self.simulate(divergent=True)["state"], "OUTPUT_DIVERGENCE_REVIEW_REQUIRED")
        with self.assertRaises(ValueError):
            self.simulate(overreuse=True)


if __name__ == "__main__":
    unittest.main()
