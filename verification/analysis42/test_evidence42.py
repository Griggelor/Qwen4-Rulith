import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from evidence42 import analyze

ADMIT = 'Q4R_AUTO35 stage=admission requested=7 initialized=7 effective=3 eligible=1 wide=0'
FLASH = 'Q4R_FLASH_CHAT41 schema=1 active=1 lex=0 phrase=0 suffix=1 projector=0 shadow=0'
GATE = 'Q4R_GATE32 rate=0 lookup=1 fit=0 shadow=0'
INDEX = 'Q4R_FLASH_INDEX41 builds=1 visited=100 media=0 barriers=0'
ROUND = 'Q4R_ROUND36 source=lookup width=5 rounds=1 offered=5 kept=4 through_us=39000 reached=1,1,1 hit=1,1,1'
TOTAL = 'Q4R_TOTAL36 rounds=1 verified_yield=5 timed=5 second=1 recovered=0 longer=0'
MARKER = ('Q4R_COPY42 schema=1 active=1 cap=7 long_hits=1 chain_hits=0 wide=1 wide_draft=5 '
          'wide_keep=4 reach=1,1,0,0 hit=1,0,0,0')
BOOK = 'Q4R_RESULT32 searches=1 matches=1 verified=1 drafted=5 accepted=4'
REQ = 'Q4R_REQUEST cached=0 pp=100 pp_ms=400 gen=6 gen_ms=40 drafted=5 accepted=4 verifies=1 restores=0'
WIDE = [ADMIT, FLASH, GATE, ROUND, TOTAL, MARKER, INDEX, BOOK, REQ]


def short_log():
    return [ADMIT, FLASH, GATE,
            ROUND.replace('width=5', 'width=2').replace('offered=5', 'offered=2')
                 .replace('kept=4', 'kept=1').replace('reached=1,1,1', 'reached=1,1,0')
                 .replace('hit=1,1,1', 'hit=1,0,0'),
            TOTAL.replace('verified_yield=5', 'verified_yield=2').replace('timed=5', 'timed=2'),
            MARKER.replace('wide=1', 'wide=0').replace('wide_draft=5', 'wide_draft=0')
                  .replace('wide_keep=4', 'wide_keep=0').replace('reach=1,1,0,0', 'reach=0,0,0,0')
                  .replace('hit=1,0,0,0', 'hit=0,0,0,0'), INDEX,
            BOOK.replace('drafted=5', 'drafted=2').replace('accepted=4', 'accepted=1'),
            REQ.replace('gen=6', 'gen=3').replace('drafted=5', 'drafted=2').replace('accepted=4', 'accepted=1')]


def miss_log():
    return [ADMIT, FLASH, GATE,
            'Q4R_ROUND36 source=mtp width=1 rounds=1 offered=1 kept=0 through_us=100 reached=1,0,0 hit=0,0,0',
            TOTAL.replace('verified_yield=5', 'verified_yield=1').replace('timed=5', 'timed=1'),
            MARKER.replace('wide=1', 'wide=0').replace('wide_draft=5', 'wide_draft=0')
                  .replace('wide_keep=4', 'wide_keep=0').replace('reach=1,1,0,0', 'reach=0,0,0,0')
                  .replace('hit=1,0,0,0', 'hit=0,0,0,0'), INDEX,
            BOOK.replace('matches=1', 'matches=0').replace('verified=1', 'verified=0')
                .replace('drafted=5', 'drafted=0').replace('accepted=4', 'accepted=0'),
            REQ.replace('gen=6', 'gen=2').replace('drafted=5', 'drafted=1').replace('accepted=4', 'accepted=0')]


class Evidence42(unittest.TestCase):
    def accept(self, records, **kwargs):
        report = analyze(iter(records), expect_copy=True, **kwargs)
        self.assertFalse(report['exclude_timing42'], report)
        return report

    def test_wide_short_miss_and_repeated(self):
        for log in (WIDE, short_log(), miss_log(), WIDE + WIDE[1:]):
            self.accept(log, expect_flash=True)
        self.assertEqual(self.accept(WIDE)['observations42']['copy'][0]['wide_keep'], 4)

    def test_nano_without_flash_marker(self):
        log = [line for line in WIDE if line not in (FLASH, INDEX)]
        self.accept(log)
        wide34 = [line.replace('requested=7 initialized=7', 'requested=5 initialized=5')
                      .replace('eligible=1 wide=0', 'eligible=0 wide=1')
                      .replace('cap=7', 'cap=5') for line in log]
        self.accept(wide34)

    def test_muse_chat_without_gate(self):
        log = [line for line in WIDE if line not in (FLASH, GATE, INDEX)]
        log.insert(1, 'Q4R_MUSE_CHAT39 enabled=1 sampled=1 shadow=0')
        self.accept(log)
        self.assertTrue(analyze([line.replace('enabled=1 sampled=1', 'enabled=0 sampled=1')
                                 for line in log], expect_copy=True)['exclude_timing42'])
        self.assertTrue(analyze([line for line in log if line != MARKER], expect_copy=True)['exclude_timing42'])

    def test_legacy_and_gate(self):
        legacy = [line for line in short_log() if line != MARKER and not line.startswith('Q4R_COPY42')]
        legacy = [line.replace('rate=0', 'rate=1') for line in legacy]
        self.assertFalse(analyze(legacy)['exclude_timing42'])
        self.assertTrue(analyze(legacy, expect_copy=True)['exclude_timing42'])
        self.assertTrue(analyze([line for line in WIDE if line != ADMIT], expect_copy=True)['exclude_timing42'])
        self.assertTrue(analyze([line.replace('requested=7', 'requested=3') for line in WIDE], expect_copy=True)['exclude_timing42'])
        self.assertTrue(analyze([line.replace('lookup=1', 'lookup=0') for line in WIDE], expect_copy=True)['exclude_timing42'])
        self.assertTrue(analyze([line.replace('rate=0', 'rate=2') for line in WIDE], expect_copy=True)['exclude_timing42'])
        self.assertTrue(analyze([line.replace('initialized=7', 'initialized=5') for line in WIDE], expect_copy=True)['exclude_timing42'])

    def test_inconsistent_or_bad_marker(self):
        for before, after in [('schema=1 active=1 cap=7', 'schema=2 active=1 cap=7'),
                              ('active=1 cap=7', 'active=0 cap=7'), ('cap=7', 'cap=4'),
                              ('wide=1', 'wide=0'), ('wide_draft=5', 'wide_draft=4'),
                              ('wide_keep=4', 'wide_keep=3'), ('reach=1,1,0,0', 'reach=0,1,0,0'),
                              ('hit=1,0,0,0', 'hit=1,1,0,0'),
                              ('chain_hits=0', 'chain_hits=-1'), ('long_hits=1', 'long_hits=1 extra=1'),
                              ('reach=1,1,0,0', 'reach=1,1,0'),
                              ('width=5', 'width=8')]:
            with self.subTest(after=after):
                self.assertTrue(analyze([line.replace(before, after) for line in WIDE], expect_copy=True)['exclude_timing42'])
        for log in (WIDE[:5] + WIDE[6:], WIDE[:5] + [MARKER, MARKER] + WIDE[6:],
                    [MARKER] + WIDE, WIDE[:-1], WIDE + [MARKER]):
            self.assertTrue(analyze(log, expect_copy=True)['exclude_timing42'])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'log.txt'
            file.write_text('\n'.join(WIDE) + '\n')
            run = subprocess.run([sys.executable, str(Path(__file__).with_name('evidence42.py')),
                                  str(file), '--expect-copy'], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout)['observations42']['copy'][0]['wide'], 1)
            file.write_text(REQ + '\n')
            run = subprocess.run([sys.executable, str(Path(__file__).with_name('evidence42.py')),
                                  str(file), '--expect-copy'], capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)


if __name__ == '__main__':
    unittest.main()
