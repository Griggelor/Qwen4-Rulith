import unittest

from parse_gpu_timeline import parse

HEADER = "GPU_TIMELINE: [1 rows] 8 graphs, a graph: span 112 us, dispatches 4, their sum 100 us, timestamp cost 0.70 us each"
ROWS = [
    "GPU_TIMELINE:   MUL_MAT@1024/256 (fused) = MUL_MAT ADD {idx_score} x[1,1,1]  2 x 60.0 us 30.00 us each 60.0%",
    "GPU_TIMELINE:   FLASH_ATTN_EXT@256/256  1 x 40.1 us 40.10 us each 40.1%",
    "GPU_TIMELINE:   TOP_K@512/4096  1 x -0.1 us -0.10 us each -0.1%",
]


class TimelineTests(unittest.TestCase):
    def test_graph_boundary_and_negative_measurement(self):
        blocks = parse(["unrelated log", HEADER, *ROWS, HEADER.replace("[1 rows]", "[2 rows, B]"), *ROWS])
        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[1]["ab_side"], "B")
        self.assertEqual(blocks[1]["first_node_rows"], 2)
        self.assertEqual(blocks[0]["negative_class_count"], 1)
        self.assertEqual(blocks[0]["first_op_us_per_graph"]["TOP_K"], -0.1)
        self.assertTrue(blocks[0]["classes"][0]["fused"])

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            parse([HEADER, *ROWS[:1]])

    def test_empty_or_orphan(self):
        for lines in ([], ROWS, [HEADER]):
            with self.assertRaises(ValueError):
                parse(lines)

    def test_malformed_and_duplicate(self):
        for rows in ([*ROWS, ROWS[0]], [*ROWS, "GPU_TIMELINE: invalid"]):
            with self.assertRaises(ValueError):
                parse([HEADER, *rows])

    def test_rounded_average_counts(self):
        header = HEADER.replace("dispatches 4", "dispatches 3")
        self.assertEqual(parse([header, *ROWS])[0]["dispatches_per_graph"], 3)


if __name__ == "__main__":
    unittest.main()
