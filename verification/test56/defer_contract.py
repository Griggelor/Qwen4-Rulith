#!/usr/bin/env python3
"""Model-free regression guard. Real model parity is still required."""
from pathlib import Path
import unittest

import sys
ROOT=Path(sys.argv.pop(1)).resolve()
CPP = (ROOT / 'common/speculative.cpp').read_text()
HDR = (ROOT / 'common/speculative.h').read_text()

def section(start, end):
    return CPP[CPP.index(start):CPP.index(end, CPP.index(start) + len(start))]

class DeferredContract(unittest.TestCase):
    def test_exact_accepted_rows_and_copy(self):
        c = section('bool common_speculative_pair_driver_result::defer56_capture',
                    'bool common_speculative_pair_driver_result::configure_cold_ring_prefill')
        self.assertIn('llama_get_embeddings_layer_inp(ctx_tgt_', c)
        self.assertIn('std::memcpy(', c)
        self.assertIn('row_limit = 32', c)
        self.assertIn('size_t(16)*1024*1024', c)
        self.assertIn('pending + count > row_limit', c)
        self.assertIn('!defer56_flush()', c)
        self.assertNotIn('prompt', c)

    def test_native_commit_and_eager_fallback(self):
        c = section('bool common_speculative_pair_driver_result::catch_up_selected_rows',
                    'bool common_speculative_pair_driver_result::verify_selected_target')
        self.assertIn('defer56_enabled_ && selected_owner_ != COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH', c)
        self.assertIn('defer56_capture(count)', c)
        self.assertIn('!defer && !common_speculative_process(dflash_.get(), committed)', c)
        self.assertIn('!defer56_aligned(last + 1)', c)
        c = section('bool common_speculative_pair_driver_result::begin_cycle_impl',
                    'bool common_speculative_pair_driver_result::propose_selected')
        self.assertIn('!selected_only || owner == COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH', c)
        self.assertIn('!defer56_flush()', c)

    def test_flush_preserves_positions_and_checkpoints(self):
        c = section('bool common_speculative_pair_driver_result::defer56_flush',
                    'bool common_speculative_pair_driver_result::defer56_capture')
        self.assertIn('defer56_first_ + (llama_pos) (offset + i)', c)
        self.assertIn('llama_process(dflash_context(), LLAMA_PROCESS_TYPE_DECODE', c)
        self.assertIn('llama_synchronize(dflash_context())', c)
        for start, end in [('save_resident_checkpoint', 'restore_resident_checkpoint'),
                           ('restore_resident_checkpoint', 'process_target_prefill'),
                           ('process_target_prefill', 'begin_generation')]:
            c = section('bool common_speculative_pair_driver_result::' + start,
                        'bool common_speculative_pair_driver_result::' + end)
            self.assertIn('!defer56_flush()', c)
        self.assertIn('flush_us', HDR)

    def test_explicit_admission_and_reset(self):
        c = section('bool common_speculative_pair_driver_result::configure_defer56',
                    'common_speculative_pair_driver_result::defer56_stats')
        for text in ['Q4R_DEFER56', 'flash_family_', 'df->q4r_flash45', 'df->is_dflash2', '!df->is_mrope']:
            self.assertIn(text, c)
        c = section('bool common_speculative_pair_driver_result::reset_prefix',
                    'bool common_speculative_pair_driver_result::save_resident_checkpoint')
        self.assertIn('defer56_features_.clear()', c)
        self.assertIn('defer56_first_ = -1', c)

if __name__ == '__main__':
    unittest.main()
