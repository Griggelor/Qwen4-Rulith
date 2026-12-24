"""Small synthetic fixtures. No production prompts or IDs."""
import json
import unittest

from paired import compare


def fixture():
    rows = [
        'Q4R_INPUT64 req=1 files=9 entries=2060 body_bytes=99 messages=2 rendered_bytes=70',
        'Q4R_LIMIT64 req=1 text=2051 media=9 ubatch=2048 entries=2060',
        'Q4R_SPAN63R6 req=1 phase=target round=0 rows=2048 begin_us=10 end_us=40 status=0',
        'Q4R_BLOCK64 req=1 start=2 last=2049 rows=2048 guard_begin=40 guard_end=44 end=50',
        'Q4R_SPAN63R6 req=1 phase=target round=0 rows=1 begin_us=80 end_us=82 status=0',
        'Q4R_BLOCK64 req=1 start=2059 last=2059 rows=1 guard_begin=82 guard_end=85 end=86',
        'Q4R_SPAN63R6 req=1 phase=target round=1 rows=3 begin_us=87 end_us=95 status=0',
        'Q4R_REQUEST cached=2 pp=2058 gen=2 ctx=2061 pp_ms=0.080 restores=0',
    ]
    for pos in range(2050, 2059):
        rows += [
            f'Q4R_IMAGE64 req=1 event=batch idx={pos} gpu=1 ok=1 rescued=0 chunks=1 total_us=2',
            f'Q4R_IMAGE57 phase=decode pos_start={pos} pos_end={pos+1} rows=1 status=0 us=1',
        ]
    return '\n'.join(rows)


class TestPair(unittest.TestCase):
    def setUp(self):
        self.sample = fixture()

    def test_microseconds(self):
        old, new = compare(self.sample.splitlines(), self.sample.replace('end=50', 'end=49').splitlines())
        self.assertEqual([old[k] for k in ('full_us', 'tail_us', 'image_batch_us',
                                          'image_decode_us', 'other_us')], [40, 6, 18, 9, 7])
        self.assertEqual(new['full_us'], 39)
        self.assertEqual(new['full_by_32k'][0]['median_us'], 39)

    def test_request_identifiers_and_other_text_are_private(self):
        other = 'private text\n' + self.sample.replace('req=1', 'req=88')
        output = json.dumps(compare(self.sample.splitlines(), other.splitlines()))
        for s in ('private', '88', 'messages', 'rendered_bytes'):
            self.assertNotIn(s, output)

    def test_invalid_or_different(self):
        for old, new in [('begin_us=80', 'begin_us=49'), ('end_us=40', 'end_us=43'),
                         ('round=0', 'round=1'), ('idx=2051', 'idx=2050'),
                         ('status=0', 'status=1'), ('start=2059', 'start=2060'),
                         ('pp=2058', 'pp=2000'), ('rescued=0', 'rescued=1'),
                         ('0.080', '0.070'), ('req=1 files', 'req=2 files'),
                         ('body_bytes=99', 'body_bytes=98'), ('restores=0', 'restores=1'),
                         ('idx=2050', 'idx=2050 idx=2050'), ('files=9', 'files=8')]:
            with self.subTest(field=old), self.assertRaises(ValueError):
                compare(self.sample.splitlines(), self.sample.replace(old, new, 1).splitlines())

    def test_truncated(self):
        with self.assertRaises(ValueError):
            compare(self.sample.splitlines(), self.sample.splitlines()[:-1])


if __name__ == '__main__':
    unittest.main()
