import tempfile
import unittest
from pathlib import Path
from direct_bench import endpoint, make_prompt, token_ids, validate_response, validate_speculation, sampling_settings, suffix_identity


def fixture():
    return {"truncated": False, "tokens_evaluated": 8, "tokens_predicted": 2,
            "stop_type": "limit", "tokens": [10, 11],
            "timings": {"cache_n": 0, "prompt_n": 8, "predicted_n": 2,
                        "prompt_ms": 4.0, "predicted_ms": 20.0}}


class ContractTests(unittest.TestCase):
    def test_sampling_profiles_and_suffix(self):
        g, s = sampling_settings("greedy",512,42), sampling_settings("sampled",512,42)
        self.assertEqual({k for k in g if g[k] != s[k]}, {"temperature","top_k","top_p"})
        for seed in (-1,2**32-1,True):
            with self.assertRaises(ValueError):
                sampling_settings("sampled",512,seed)
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)/"task.txt"
            p.write_text("write code",encoding="utf-8")
            self.assertNotEqual(suffix_identity(p),suffix_identity())
            p.write_text("",encoding="utf-8")
            with self.assertRaises(ValueError):
                suffix_identity(p)

    def test_exact_context(self):
        self.assertEqual(make_prompt(list(range(10)), [30, 31], 8), [0, 1, 2, 3, 4, 5, 30, 31])

    def test_no_padding(self):
        with self.assertRaises(ValueError):
            make_prompt([1], [2], 8)

    def test_local_only(self):
        self.assertEqual(endpoint("http://127.0.0.1:8080/"), "http://127.0.0.1:8080")
        for url in ["https://example.com", "http://localhost@example.com", "http://localhost/path"]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                endpoint(url)

    def test_tokens(self):
        for value in [[], [True], [-1], ["1"]]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                token_ids({"tokens": value})

    def test_rate(self):
        row = validate_response(fixture(), 8, 2, 0.05)
        self.assertEqual(row["decode_tps"], 50)
        self.assertEqual(row["decode_steps"],1)
        self.assertEqual(row["end_to_end_output_tps"],40)
        self.assertEqual(row["prefill_tps"], 2000)
        self.assertNotIn("tokens", row)
        result = fixture()
        result["timings"]["private"] = "secret path"
        self.assertNotIn("private", validate_response(result,8,2,0.05)["timings"])

    def test_server_rate_and_first_token_contract(self):
        r=fixture()
        r["timings"]["predicted_per_second"]=50.
        self.assertEqual(validate_response(r,8,2,.05)["decode_tps"],50.)
        r["timings"]["predicted_per_second"]=100.
        with self.assertRaises(ValueError):validate_response(r,8,2,.05)
        r=fixture();r["tokens_predicted"]=1;r["tokens"]=[10];r["timings"]["predicted_n"]=1
        with self.assertRaises(ValueError):validate_response(r,8,1,.05)
        with self.assertRaises(ValueError):validate_response(fixture(),8,2,float("nan"))

    def test_speculation_present(self):
        result = fixture()
        result["timings"].update(draft_n=3, draft_n_accepted=2)
        row = validate_response(result, 8, 2, 0.05, "fixed2")
        self.assertAlmostEqual(row["speculation"]["acceptance_fraction"], 2 / 3)
        self.assertEqual(row["speculation"]["evidence"], "DRAFT_COUNTERS_PRESENT")

    def test_speculation_off(self):
        self.assertIsNone(validate_speculation({}, "off")["acceptance_fraction"])
        with self.assertRaises(ValueError):
            validate_speculation({"draft_n": 1, "draft_n_accepted": 0}, "off")

    def test_missing_draft_not_active(self):
        for mode in ("fixed1", "fixed2", "adaptive"):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                validate_speculation({}, mode)

    def test_invalid_speculation_counters(self):
        for counters in ({"draft_n": 1}, {"draft_n_accepted": 0},
                         {"draft_n": 0, "draft_n_accepted": 0},
                         {"draft_n": 1, "draft_n_accepted": 2},
                         {"draft_n": True, "draft_n_accepted": 0},
                         {"draft_n": 2, "draft_n_accepted": -1}):
            with self.subTest(counters=counters), self.assertRaises(ValueError):
                validate_speculation(counters, "fixed1")

    def test_invalid_result(self):
        for key, value in [("truncated", True), ("tokens_evaluated", 7),
                           ("tokens_predicted", 1), ("stop_type", "eos"), ("tokens", [10])]:
            result = fixture()
            result[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_response(result, 8, 2, 0.05)

    def test_invalid_timing(self):
        for key, value in [("cache_n", 1), ("prompt_n", 7), ("predicted_n", 1),
                           ("predicted_ms", 0), ("prompt_ms", float("nan"))]:
            result = fixture()
            result["timings"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_response(result, 8, 2, 0.05)


if __name__ == "__main__":
    unittest.main()
