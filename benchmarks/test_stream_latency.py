import json
import unittest

from stream_latency import observe


def frame(**kw):
    return b"data: " + json.dumps(dict(stop=False,tokens_evaluated=128,**kw)).encode()


def final(**kw):
    row=dict(stop=True,tokens_evaluated=128,tokens_predicted=3,tokens=[],id_slot=0,
             truncated=False,stop_type="limit",
             timings=dict(cache_n=0,prompt_n=128,predicted_n=3,prompt_ms=20,predicted_ms=10))
    row.update(kw)
    return b"data: "+json.dumps(row).encode()


def sample():
    return [frame(tokens_predicted=0,tokens=[-1],prompt_progress={}),
            frame(tokens_predicted=0,tokens=[],content=""),
            frame(tokens_predicted=1,tokens=[9],content=""),
            frame(tokens_predicted=3,tokens=[11],content="private-content"),
            final(),b"data: [DONE]"]


def measure(lines,mode="off",limit=0):
    return observe(lines,started=0,clock=iter(range(1,100)).__next__,
                   prompt_tokens=128,output_tokens=3,mode=mode,cached_limit=limit)


class StreamLatencyTests(unittest.TestCase):
    def test_delivery_is_not_prompt_progress_or_begin(self):
        result=measure(sample())
        self.assertEqual(result["first_delivered_token_seconds"],3)
        self.assertEqual(result["first_nonempty_content_seconds"],4)
        self.assertEqual(result["request_to_final_seconds"],5)
        self.assertEqual(result["delivered_token_events"],2)
        self.assertEqual(result["prompt_progress_events"],1)
        self.assertEqual(result["decode_tps"],200)
        self.assertNotIn("private-content",json.dumps(result))

    def test_warm_counters(self):
        lines=sample()
        lines[4]=final(timings=dict(cache_n=120,prompt_n=8,predicted_n=3,prompt_ms=2,predicted_ms=10))
        with self.assertRaises(ValueError):
            measure(lines)
        result=measure(lines,limit=128)
        self.assertEqual(result["cached_tokens"],120)
        self.assertEqual(result["processed_tokens"],8)

    def test_declared_mtp_requires_draft_evidence(self):
        with self.assertRaises(ValueError):
            measure(sample(),mode="fixed2")
        lines=sample()
        lines[4]=final(timings=dict(cache_n=0,prompt_n=128,predicted_n=3,prompt_ms=20,
                                     predicted_ms=10,draft_n=4,draft_n_accepted=2))
        with self.assertRaises(ValueError):
            measure(lines)
        self.assertEqual(measure(lines,mode="fixed2")["speculation"]["accepted"],2)

    def test_missing_or_wrong_final(self):
        for lines in (sample()[:4],sample()[:4]+[b"data: [DONE]"],
                      [final()],sample()[:4]+[final(id_slot=1)],
                      sample()[:4]+[final(tokens_predicted=2)],
                      sample()[:4]+[final(truncated=True)],
                      sample()[:4]+[final(tokens=[1,2,3])]):
            with self.subTest(lines=lines),self.assertRaises(ValueError):
                measure(lines)

    def test_invalid_framing_and_counts(self):
        for line in (b"event: other",b"data: {",frame(tokens_predicted=4,tokens=[7],content="x"),
                     frame(tokens_predicted=0,tokens=[7],content="x"),
                     frame(tokens_predicted=1,tokens=[-1],content="x")):
            with self.subTest(line=line),self.assertRaises(ValueError):
                measure([line]+sample())


if __name__=="__main__":
    unittest.main()
