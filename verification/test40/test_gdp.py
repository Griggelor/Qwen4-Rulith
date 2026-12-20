import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('gdp', ROOT / 'research/test40/gdp.py')
gdp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gdp)


class Staging(unittest.TestCase):
    def fixture(self, path):
        model = path / 'src/models/nemochonk.cpp'
        cuda = path / 'ggml/src/ggml-cuda/gated_delta_net.cu'
        model.parent.mkdir(parents=True)
        cuda.parent.mkdir(parents=True)
        model.write_text('    value = ggml_pad(ctx0, value, d - v, 0, 0, 0);\n')
        cuda.write_text('#include "gdn-wy.cuh"\n'
                        "    // strixllama: upstream's chunked MMA kernel takes q, k and the states from the tensors - not when they come from\n")
        return model, cuda

    def test_strict_anchors_and_no_partial_write(self):
        with tempfile.TemporaryDirectory() as d:
            src = pathlib.Path(d)
            self.fixture(src)
            paths = gdp.apply(src)
            self.assertEqual(len(paths), 3)
            self.assertTrue(all((src / p).is_file() for p in paths))
            before = [(src / p).read_bytes() for p in paths]
            with self.assertRaises(ValueError):
                gdp.apply(src)
            self.assertEqual(before, [(src / p).read_bytes() for p in paths])

    def test_missing_anchor_does_not_write_any_file(self):
        with tempfile.TemporaryDirectory() as d:
            src = pathlib.Path(d)
            model, cuda = self.fixture(src)
            cuda.write_text('incompatible')
            before = model.read_bytes()
            with self.assertRaises(ValueError):
                gdp.apply(src)
            self.assertEqual(before, model.read_bytes())
            self.assertEqual(cuda.read_text(), 'incompatible')
            self.assertFalse((cuda.parent / 'gdp_nano40.cuh').exists())


if __name__ == '__main__':
    unittest.main()
