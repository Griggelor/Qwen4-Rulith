import unittest
from state_r6 import Positions, WINDOWS, INPUTS, TAPS, BLOCK
import json
from pathlib import Path


def add(p,i):
    p.stage(i,{k:(i,k) for k in INPUTS})


class StateTest(unittest.TestCase):
    def test_metadata(self):
        c=json.loads(Path(__file__).with_name('metadata.json').read_bytes())['CONFIG']
        self.assertEqual(list(TAPS),c['dflash_config']['target_layer_ids'])
        self.assertEqual(BLOCK,c['dflash_config']['block_size'])
        self.assertEqual(c['no_rope_layers'],[4])
        self.assertEqual(c['layer_types'],['sliding_attention']*4+['full_attention'])
        self.assertEqual(c['sliding_window'],WINDOWS[0])

    def test_edges(self):
        p=Positions()
        for i in range(16385):
            add(p,i)
            p.resolve(1)
            if i+1 in (1,4095,4096,4097,16383,16384,16385):
                self.assertEqual(p.ready(i+1,p.epoch),i+1<=16384)
                self.assertTrue(p.ready(i+1,p.epoch,full_history=False))
                for k,r,w in zip(INPUTS,p.rings,WINDOWS):
                    self.assertEqual(list(r),[(j,(j,k)) for j in range(max(0,i+1-w),i+1)])
        self.assertFalse(p.rewind(16384))
        self.assertFalse(p.ready(16384,p.epoch))

    def test_every_prefix(self):
        for accepted in range(BLOCK+1):
            p=Positions()
            add(p,0)
            p.resolve(1)
            for i in range(BLOCK):
                add(p,i+1)
            self.assertFalse(p.ready(1,p.epoch))
            p.resolve(accepted)
            self.assertTrue(p.ready(1+accepted,p.epoch))
            epoch=p.epoch
            self.assertTrue(p.rewind(1))
            self.assertEqual(p.ready(1,epoch),not accepted)
            p.reset()
            self.assertFalse(p.ready(1,epoch))

    def test_reject_gaps_and_missing_taps(self):
        p=Positions()
        with self.assertRaises(ValueError): add(p,1)
        with self.assertRaises(ValueError): p.stage(0,{1:0})
        for i in range(BLOCK): add(p,i)
        with self.assertRaises(ValueError): add(p,BLOCK)
        self.assertEqual(p.end,0)
        with self.assertRaises(ValueError): p.resolve(1)
