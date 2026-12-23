import itertools
import json
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

from reference import Evidence, Proposal, State, build_tree, choose, serial, verify_chain, walk_tree
from tool_mock import MockStore, TOOL, parse_call

HERE = Path(__file__).resolve().parent
P = lambda x, src='mtp': Proposal(x, src, ((x, F(1)),))


class ChainTest(unittest.TestCase):
    def test_all_acceptance_lengths_mtp_then_text(self):
        base = serial(State(), [7, 8])
        for mtp_count in (1, 2):
            for length in range(mtp_count, 4):
                proposals = [P(i, 'mtp' if i < mtp_count else 'text') for i in range(length)]
                for matched in range(length + 1):
                    draws = list(range(matched)) + [9] + [99] * (length - matched)
                    state, emitted, pending, reason = verify_chain(base, proposals, draws)
                    self.assertEqual(state, serial(base, range(matched)))
                    self.assertEqual(emitted, tuple(draws[:matched + 1]))
                    self.assertEqual(pending, 9)
                    self.assertEqual(reason, 'bonus' if matched == length else 'mismatch')
                    self.assertEqual(state.step(pending), serial(base, emitted))
                    for cut in range(length + 1):
                        # Only abort points reached before a mismatch take effect.
                        if cut <= matched:
                            self.assertEqual(verify_chain(base, proposals, draws, abort_at=cut),
                                             (base, (), None, 'abort'))

    def test_eos_repeated_ids_and_missing_q(self):
        base = State()
        proposals = [Proposal(2, 'mtp', ((2, F(1,3)), (4, F(2,3)))), P(2, 'text'), P(3, 'text')]
        state, out, pending, reason = verify_chain(base, proposals, [2, 2, 3, 5], eos=2)
        self.assertEqual((state, out, pending, reason), (base, (2,), 2, 'eos'))
        for bad in (Proposal(2, 'mtp', ()), Proposal(2, 'text', ((2, F(1,2)), (4, F(1,2)))),
                    Proposal(2, 'mtp', ((2, F(1,2)), (2, F(1,2)))),
                    Proposal(2, 'mtp', ((4, F(1)),))):
            with self.assertRaises(ValueError):
                verify_chain(base, [bad], [2, 3])
        with self.assertRaises(ValueError):
            verify_chain(base, [P(1, 'text'), P(2)], [1, 2, 3])


class TreeTest(unittest.TestCase):
    def test_serial_nodes_and_all_draw_sequences(self):
        shapes = [(-1, 0, 1, 2), (-1, 0, 1, 0), (-1, 0, 1, 1)]
        tokens = (None, 0, 1, 2)
        for shape in shapes:
            for initial in range(6):
                base = serial(State(), [initial, 8])
                paths, states = build_tree(base, shape, tokens)
                for path, state in zip(paths, states):
                    self.assertEqual(state, serial(base, path))
                    for cut in range(len(path)):
                        self.assertEqual(walk_tree(base, shape, tokens, path, abort_at=cut), ((), base, None))
                total_probability = F(0)
                # Target is a tiny conditional model. Test 3**5 complete outputs,
                # replaying rounds from the committed state, with no extra draws.
                for sequence in itertools.product(range(3), repeat=5):
                    prob, state = F(1), base
                    for token in sequence:
                        weight = [1, 2, 3]
                        shift = state.gdp % 3
                        weight = weight[shift:] + weight[:shift]
                        prob *= F(weight[token], sum(weight))
                        state = state.step(token)
                    total_probability += prob
                    generated, state = [], base
                    while len(generated) < len(sequence):
                        remaining = sequence[len(generated):]
                        out, committed, pending = walk_tree(state, shape, tokens, remaining)
                        generated.extend(out)
                        state = serial(state, out)
                        self.assertEqual(committed if pending is None else committed.step(pending), state)
                        if len(out) == len(remaining):
                            break
                    self.assertEqual(tuple(generated), sequence)
                    self.assertEqual(state, serial(base, sequence))
                self.assertEqual(total_probability, 1)

    def test_swapped_siblings_and_invalid_parent(self):
        base = serial(State(), [5])
        _, a = build_tree(base, (-1, 0, 1, 0), (None, 10, 11, 12))
        _, b = build_tree(base, (-1, 0, 0, 2), (None, 12, 10, 11))
        self.assertEqual((a[1], a[2], a[3]), (b[2], b[3], b[1]))
        with self.assertRaises(ValueError):
            build_tree(base, (-1, 0, 3, 0), (None, 1, 2, 3))
        with self.assertRaises(ValueError):
            build_tree(base, (-1, 0, 0, 1), (None, 1, 1, 2))


class PolicyTest(unittest.TestCase):
    def test_inclusive_measured_cost_and_override(self):
        data = {'AR': Evidence(10, 10, 100), 'mtp': Evidence(10, 20, 120),
                'mixed': Evidence(10, 25, 110, switch_ms=50)}
        eligible = {'AR', 'mtp', 'mixed'}
        self.assertEqual(choose(data, eligible, 'mtp', 100), 'mixed')
        self.assertEqual(choose(data, eligible, 'mtp', 1), 'mtp')
        self.assertEqual(choose(data, eligible, 'mtp', 100, override='AR'), 'AR')
        self.assertEqual(choose({'AR': Evidence(5, 5, 5), 'mtp': Evidence(5, 5, 5)}, {'AR', 'mtp'}, 'mtp', 100), 'mtp')
        with self.assertRaises(ValueError):
            choose(data, eligible, 'mtp', float('nan'))
        with self.assertRaises(ValueError):
            choose(data, {'mtp', 'mixed'}, 'mtp', 100)
        self.assertEqual(choose({}, eligible, 'mtp', 100, override='custom'), 'custom')
        self.assertEqual(choose({'mixed': data['mixed']}, eligible, 'mtp', 100), 'mtp')
        self.assertEqual(choose(data, {'AR', 'mtp'}, 'mtp', 100), 'mtp')
        for bad in (Evidence(2, 100, 1), Evidence(5, 1, 0), Evidence(5, 1, float('nan')),
                    Evidence(5, 1, 2, -1)):
            self.assertEqual(choose({'mtp': data['mtp'], 'mixed': bad}, eligible, 'mtp', 10), 'mtp')

    def test_y_over_total_c_not_average_per_round_rate(self):
        a = Evidence(2, 10, 100)
        b = Evidence(2, 4, 20)
        self.assertEqual(choose({'AR': a, 'mtp': b}, {'AR', 'mtp'}, 'mtp', 20, minimum_rounds=2), 'mtp')
        self.assertEqual(a.rate(20, 2), 100.0)
        self.assertEqual(b.rate(20, 2), 200.0)


class ToolTest(unittest.TestCase):
    def test_nested_template_readback_and_retry(self):
        template = '''{% set p = states("sensor.a") | float(0) %}
{% if p > 0 %}
  {% if p - 5 > 0 %}{{ "-ok\\quoted" }}{% else %}{{ p - 5 }}{% endif %}
{% else %}{{ 0 }}{% endif %}'''
        request = {'request_id': 'synthetic-1', 'action': 'update', 'enabled': False,
                   'config': {'state': template}}
        body = json.dumps(request, ensure_ascii=False)
        self.assertEqual(parse_call(TOOL, body), request)
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            path = str(Path(tmp) / 'mock.sqlite')
            store = MockStore(path)
            store.initialize()
            before = store.read()
            # A positive reply without a commit is detected by an independent read.
            self.assertTrue(store.call(TOOL, body, fault='false_success')['success'])
            self.assertEqual(store.read(), before)
            self.assertTrue(store.call(TOOL, body)['success'])
            store = MockStore(path)  # close and reopen, as in a fresh session
            after = store.read()
            self.assertEqual(after[0], before[0])  # neighboring helper unchanged
            self.assertEqual(after[1], ('target', template, 0, 'W', 1))
            self.assertTrue(store.call(TOOL, body)['replayed'])
            self.assertEqual(store.read(), after)
            modified = dict(request, enabled=True)
            with self.assertRaises(ValueError):
                store.call(TOOL, json.dumps(modified))
            self.assertEqual(store.read(), after)

    def test_reject_invalid_names_keys_types_and_json(self):
        valid = {'request_id': 'x', 'action': 'update', 'enabled': True, 'config': {'state': 'x-y'}}
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            store = MockStore(str(Path(tmp) / 'mock.sqlite'))
            store.initialize()
            before = store.read()
            for name, body in [
                ('ha_config_set_helper', json.dumps(valid)),
                (TOOL, json.dumps(dict(valid, rejected_key=True))),
                (TOOL, json.dumps(dict(valid, enabled='false'))),
                (TOOL, json.dumps(dict(valid, config={'state': 'x', 'unknown': 1}))),
                (TOOL, '{"request_id":"x","request_id":"y","action":"update","enabled":true,"config":{"state":"x"}}'),
                (TOOL, '{"request_id":"x"'),
                (TOOL, '[]'),
            ]:
                with self.assertRaises((ValueError, json.JSONDecodeError)):
                    store.call(name, body)
                self.assertEqual(store.read(), before)


if __name__ == '__main__':
    unittest.main()
