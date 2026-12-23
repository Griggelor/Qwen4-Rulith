import unittest
from vision_r6 import audit, GRIDS


def lines():
    yield 'Q4R_VISION63R4 stage=config gpu_requested=1'
    for i,(x,y) in enumerate(GRIDS):
        n=4*x*y
        r=(x+1)*y-1
        if i in (0,7,9):
            yield f'Q4R_HIP63R6 route=sgemm_f32 patches={n} lhs=0 rhs=0 dst=0 k=6144 m=2048 mmb=1 split=2 mmb_eligible=1 blas_override=0'
        yield f'Q4R_PIXTRAL63R5 stage=graph backend=ROCm0 grid_x={x} grid_y={y} layers=30 weight=1 lhs=0 rhs=0'
        for stage,k in (('down_in',6144),('down_out',2048)):
            yield f'Q4R_PIXTRAL63R5 stage={stage} checked=1 elements={n*k} max_abs=66650 overflow_f16=2 above_f16=2 nonfinite=0 first_patch=3 first_nonfinite_patch=-1'
        yield 'Q4R_IMAGE57 phase=encode chunks=1 us=22 status=0'
        yield f'Q4R_VISION63R4 stage=predecode route=gpu idx=1 rows={r} width=3072 ok=1'
        yield f'Q4R_CARRY63R3 phase=image rows={r} expected={r} actual={r} equal=1'
        yield f'Q4R_IMAGE57 phase=decode rows={r} pos_start=1 pos_end={r+1} us=1 status=0'
        if i>=8:
            yield 'Q4R_END55 gen=50 cancelled=0 stream_through=50'


class Vision6(unittest.TestCase):
    def test_graph_reuse(self):
        r=audit(lines())
        self.assertEqual((r['rows'],r['encode_us'],r['decode_us'],r['third_input_overflow']),(7108,220,10,True))
        self.assertFalse(audit([s.replace('max_abs=66650 overflow_f16=2 above_f16=2 nonfinite=0 first_patch=3','max_abs=45 overflow_f16=0 above_f16=0 nonfinite=0 first_patch=-1') for s in lines()])['third_input_overflow'])

    def test_reject(self):
        raw='\n'.join(lines())
        for a,b in [('equal=1','equal=0'),('route=gpu','route=cpu_retry'),('backend=ROCm0','backend=CPU'),
                    ('patches=3328','patches=352'),('nonfinite=0','nonfinite=2'),('idx=1','idx=2'),
                    ('phase=image','phase=text'),('actual=857','actual=856'),('stream_through=50','stream_through=49'),
                    ('elements=6815744','elements=128'),('status=0','status=1'),('stage=graph','stage=retry')]:
            with self.subTest(a=a), self.assertRaises((ValueError,KeyError)):
                audit(raw.replace(a,b,1).splitlines())
        for i in range(len(list(lines()))):
            with self.assertRaises((ValueError,KeyError)):
                audit(list(lines())[:i])
