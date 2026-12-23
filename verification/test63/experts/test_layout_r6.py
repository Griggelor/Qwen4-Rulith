import unittest
from layout_r6 import tile_counts, payload_masks, route_analysis, mxfp4_zero_guard, gdp_layout

class LayoutR6Tests(unittest.TestCase):
    def test_equal_and_distinct_routes_all_widths(self):
        for t in (1, 2, 3, 4, 5, 7, 8):
            rows = [[0] * 32 for _ in range(t)]
            for i in range(t): rows[i][i] = 1
            same = route_analysis([list(range(10)) for _ in range(t)], rows, 512)
            self.assertEqual(same['multiplicity_histogram'], {t: 10})
            self.assertEqual(same['tile']['routes'], 10*t)
            distinct = route_analysis([list(range(i*10, (i+1)*10)) for i in range(t)], rows, 512)
            self.assertEqual(distinct['multiplicity_histogram'], {1: 10*t})
            self.assertEqual(distinct['groups']['32']['per_expert_union_nonempty'], 10*t)

    def test_mask_groups_and_union(self):
        a, b = [0]*32, [0]*32
        a[0], a[17], b[1], b[31] = 1, -128, -1, 127
        self.assertEqual(sum(payload_masks(a, 2)), 2)
        self.assertEqual(payload_masks(a, 16), (True, True))
        x = route_analysis([[0], [0]], [a,b], 1, 2)
        self.assertEqual(x['groups']['2']['per_assignment_nonempty'], 4)
        self.assertEqual(x['groups']['2']['per_expert_union_nonempty'], 3)
        self.assertEqual(x['groups']['16']['per_expert_union_nonempty'], 2)
        self.assertEqual(x['groups']['32']['per_expert_union_nonempty'], 1)
        self.assertEqual(x['groups']['paired_16']['per_expert_union_nonempty'], 3)
        empty = route_analysis([[0],[0]], [[0]*32,[0]*32], 1)
        self.assertEqual(empty['groups']['2']['per_expert_union_nonempty'], 0)
        full = route_analysis([[0]], [[1]*64], 1)
        self.assertEqual(full['groups']['2']['per_expert_union_nonempty'], 32)

    def test_exact_zero_guard_bytes_and_exceptional_scales(self):
        for kqs in (0, 2):
            block = [0]*32
            self.assertTrue(mxfp4_zero_guard(block, kqs, 239, 0x8000))
            for index in (4*kqs, 4*(kqs+1), 4*(kqs+4), 4*(kqs+5)):
                b = block.copy(); b[index] = -1
                self.assertFalse(mxfp4_zero_guard(b, kqs, 239, 0x3c00))
            self.assertFalse(mxfp4_zero_guard(block, kqs, 240, 0))
            for bits in (0x7c00, 0xfc00, 0x7e01):
                self.assertFalse(mxfp4_zero_guard(block, kqs, 2, bits))
        block = [0]*32; block[8] = 1
        self.assertTrue(mxfp4_zero_guard(block, 0, 1, 0))
        self.assertFalse(mxfp4_zero_guard(block, 2, 1, 0))

    def test_occupancy_real_counts_without_mean_assumptions(self):
        a = tile_counts([0,1,16,17,31,32], 16)
        self.assertEqual((a['full_tiles'],a['partial_tiles'],a['unused_slots']), (5,3,31))
        self.assertEqual(a['partial_remainder_histogram'], {1:2,15:1})
        for n in (2048,3072,3276,3277,4096):
            c = tile_counts([n, 0, 1], 48)
            self.assertEqual(c['routes'],n+1)
            self.assertEqual(c['tile_slots'],c['routes']+c['unused_slots'])
        self.assertEqual(tile_counts([1,31],16)['partial_tiles'], 2)
        self.assertEqual(tile_counts([16,16],16)['partial_tiles'], 0)

    def test_duplicate_route_count_and_union(self):
        r = route_analysis([[0,0],[0]], [[1]*32,[0]*32], 2)
        self.assertEqual(r['counts_by_expert'], [3,0])
        self.assertEqual(r['groups']['32']['per_assignment_nonempty'], 2)
        self.assertEqual(r['groups']['32']['per_expert_union_nonempty'], 1)

    def test_gdp_offsets_and_storage(self):
        r = gdp_layout(2,128,64,3,4,4,768,36)
        self.assertEqual((r['q_elements'],r['k_elements'],r['v_elements']), (256,768,384))
        self.assertEqual((r['k_offset_bytes'],r['v_offset_bytes'],r['token_stride_bytes']), (1024,4096,5632))
        self.assertEqual((r['output_bytes'],r['packed_input_once_bytes'],r['packed_input_thrice_bytes']), (22528,3456,10368))

    def test_invalid_inputs(self):
        for f, args in [(tile_counts,([1],0)), (tile_counts,([True],1)),
                        (payload_masks,([0]*31,2)), (payload_masks,([128]*32,2)),
                        (route_analysis,([[512]],[[0]*32])),
                        (route_analysis,([[0]],[[0]*31])),
                        (mxfp4_zero_guard,([0]*32,1,0,0)),
                        (gdp_layout,(1,1,1,1,1,4,33,36))]:
            with self.assertRaises(ValueError): f(*args)

if __name__ == '__main__': unittest.main()
