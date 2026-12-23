import json,unittest
import check
class TestF0(unittest.TestCase):
    def load(self): return json.loads((check.HERE/'metadata.json').read_bytes())
    def test_schema(self):
        result=check.verify(self.load())
        self.assertEqual(result['tensors'],81)
        self.assertEqual(result['active_loader'],'BLOCKED')
    def test_wrong_inputs(self):
        for fn in (lambda d:d['TENSORS'].pop('fc.weight'),
                   lambda d:d['TENSORS']['fc.weight'].update(shape=[15360,3072]),
                   lambda d:d['TENSORS']['norm.weight'].update(dtype='F16'),
                   lambda d:d['TENSORS']['norm.weight'].update(data_offsets=[0,6144]),
                   lambda d:d['CONFIG'].update(no_rope_layers=[]),
                   lambda d:d['CONFIG']['dflash_config'].update(block_size=4),
                   lambda d:d['CONFIG']['dflash_config'].update(target_layer_ids=[1,11,20,30,40]),
                   lambda d:d.update(WEIGHT_METADATA='bad')):
            data=self.load()
            fn(data)
            with self.assertRaises(ValueError): check.verify(data)
if __name__=='__main__': unittest.main()
