import unittest

from evidence41 import analyze

FLASH = 'Q4R_FLASH_CHAT41 schema=1 active=1 lex=1 phrase=1 suffix=1 projector=1 shadow=0'
OFF = 'Q4R_FLASH_CHAT41 schema=1 active=0 lex=0 phrase=0 suffix=0 projector=1 shadow=0'
GATE = 'Q4R_GATE32 rate=1 lookup=1 fit=0 shadow=0'
INDEX = 'Q4R_FLASH_INDEX41 builds=1 visited=134000 media=510 barriers=530'
BOOK = 'Q4R_RESULT32 searches=1 matches=0 verified=0 drafted=0 accepted=0'
TOTAL = 'Q4R_TOTAL36 rounds=1 verified_yield=2 timed=2 second=1 recovered=0 longer=0'
ROUND = 'Q4R_ROUND36 source=lexicon width=2 rounds=1 offered=2 kept=1 through_us=39000 reached=1,1,0 hit=1,0,0'
CHAT = ('Q4R_CHAT37 lex=1 phrase=1 shadow=0 lex_search=1 lex_match=1 lex_verified=1 '
        'lex_draft=2 lex_keep=1 phrase_search=0 phrase_match=0 phrase_verified=0 '
        'phrase_draft=0 phrase_keep=0 repairs=0 search_us=1 updates=80 collisions=0 skipped=0')
REQ = 'Q4R_REQUEST cached=0 pp=134000 pp_ms=400 gen=3 gen_ms=40 drafted=2 accepted=1 verifies=1 restores=0'
TLAR = ['Q4R_TLAR40 model=flash searches=0 collisions=0 search_us=0 ingest_us=1'] + [
        f'Q4R_TLAR40 variant={i} offered=0 first=0 false_first=0 prefix=0 complete=0 incomplete=0 '
        'target=0 draft=0 text=0 replay=0' for i in range(4)]
ON_LOG = [FLASH, 'Q4R_RATE30 enabled=1', GATE, ROUND, TOTAL, INDEX, CHAT, BOOK, REQ] + TLAR
OFF_LOG = [OFF, GATE, ROUND.replace('lexicon','mtp'), TOTAL.replace('second=1','second=0'), BOOK, REQ]


class Evidence41(unittest.TestCase):
    def accept(self, records):
        r = analyze(iter(records), expect_flash=True)
        self.assertFalse(r['exclude_timing41'],r)
        return r

    def test_confirmed(self):
        r = self.accept(ON_LOG + ON_LOG)
        self.assertTrue(r['requests'][0]['chat_draft_observed'])
        self.assertEqual(r['observations41']['flash_index'][1]['media'],510)
        self.assertEqual(r['observations40']['shadows'][0]['model'],'flash')

    def test_controls(self):
        self.accept(OFF_LOG)
        self.accept([x.replace('projector=1','projector=0').replace('media=510','media=0')
                      .replace('phrase=1','phrase=0') for x in ON_LOG])
        self.accept([x.replace('shadow=0','shadow=1') for x in OFF_LOG])
        self.accept([OFF,GATE.replace('lookup=1','lookup=0'),REQ])
        self.assertFalse(analyze([REQ])['exclude_timing41'])
        self.assertTrue(analyze([REQ],expect_flash=True)['exclude_timing41'])

    def test_incomplete(self):
        for log in (ON_LOG[:-1], ON_LOG+[FLASH], OFF_LOG+OFF_LOG[1:], OFF_LOG+TLAR,
                    [x for x in ON_LOG if x not in (GATE,INDEX)], ON_LOG+[INDEX]):
            self.assertTrue(analyze(log)['exclude_timing41'])

    def test_inconsistent(self):
        for x,y in [('lex=1','lex=2'),('media=510','media=999'),('second=1','second=0'),
                    ('lookup=1','lookup=0'),('model=flash','model=oops'),
                    ('kept=1','kept=2'),('verified=0 drafted','verified=1 drafted')]:
            self.assertTrue(analyze([line.replace(x,y) for line in ON_LOG])['exclude_timing41'],x)
        self.assertTrue(analyze([OFF.replace('lex=0','lex=1')]+OFF_LOG[1:])['exclude_timing41'])


if __name__ == '__main__':
    unittest.main()
