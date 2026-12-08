import unittest
from direct_bench import endpoint, make_prompt, token_ids, validate_response


def fixture():
    return {"truncated": False, "tokens_evaluated": 8, "tokens_predicted": 2,
            "stop_type": "limit", "tokens": [10, 11],
            "timings": {"cache_n": 0, "prompt_n": 8, "predicted_n": 2,
                        "prompt_ms": 4.0, "predicted_ms": 20.0}}


class ContractTests(unittest.TestCase):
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
        self.assertEqual(row["decode_tps"], 100)
        self.assertEqual(row["prefill_tps"], 2000)
        self.assertNotIn("tokens", row)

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
