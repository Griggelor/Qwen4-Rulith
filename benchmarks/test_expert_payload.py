import copy,unittest
from expert_payload import payload,project,q8_bytes,SHAPES,LAYERS

def fixture(fused=False):
    return [dict(name=f"blk.{i}.ffn_{role}_exps.weight",dims=list(SHAPES[role]),type=8,
                 q8_bytes=q8_bytes(SHAPES[role]))
            for i in range(LAYERS) for role in (("gate_up","down") if fused else ("gate","up","down"))]

class ExpertPayloadTests(unittest.TestCase):
    def test_exact_fused_separate_payload(self):
        a,b=payload(fixture()),payload(fixture(True))
        self.assertEqual(a,b);self.assertEqual(a[0],3342336)
        r=project(a)
        self.assertEqual(r["one_target_row_routed_payload_bytes"],1069547520)
        self.assertAlmostEqual(r["one_row_payload_GB_s"],53.477376)
    def test_bounds_and_uniform_expectation(self):
        r=project(payload(fixture()),widths=(1,4,8,32))["scenarios"]
        self.assertEqual(r[0]["uniform_expected_reuse_fraction"],0.)
        self.assertAlmostEqual(r[1]["uniform_expected_distinct"],256*(1-(31/32)**4))
        for x in r:
            self.assertLessEqual(x["distinct_experts_min"],x["uniform_expected_distinct"])
            self.assertLessEqual(x["uniform_expected_distinct"],x["distinct_experts_max"])
            self.assertLessEqual(x["uniform_expected_reuse_fraction"],x["maximum_reuse_fraction"])
        self.assertEqual(r[-1]["distinct_experts_max"],256)
    def test_reject_incomplete_or_wrong_tensor(self):
        a=fixture()
        for b in (a[:-1],a+[a[0]],a+[fixture(True)[0]]):
            with self.assertRaises(ValueError):payload(b)
        for key,value in (("type",12),("dims",[2048,512,512]),("q8_bytes",0)):
            b=copy.deepcopy(a);b[0][key]=value
            with self.assertRaises(ValueError):payload(b)
        with self.assertRaises(ValueError):project(payload(a),target=float("nan"))

    def test_inspect_shared_split_directory_contract(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from expert_payload import inspect
        from test_model_preflight import fixture as model, directory_fixture
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"q-00001-of-00002.gguf"
            q=Path(d)/"q-00002-of-00002.gguf"
            first={"split.no":0,"split.count":2,"split.tensors.count":1}
            p.write_bytes(directory_fixture(model(**first)))
            q.write_bytes(directory_fixture(dict(first,**{"split.no":1}),"weight"))
            # Small real GGUF headers exercise the directory contract; the
            # 35B inventory check is independently tested on its exact geometry.
            with patch("expert_payload.payload",return_value=[3342336]*40) as payload_check:
                report=inspect(p,50)
                self.assertEqual(report["declared_shard_coverage"],"DECLARED_SPLIT_SET_COMPLETE")
                self.assertEqual(payload_check.call_args.args[0][0]["name"],"weight")
                q.write_bytes(directory_fixture(dict(first,**{"split.no":0}),"weight"))
                with self.assertRaises(ValueError):inspect(p,50)
