import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from startup import start, StartupError, HERE
from src.pure_memory import PureMemoryStore

DATA = HERE / 'data'
SEED = (DATA/'continuity.jsonl').read_text(encoding='utf-8')


class Continuity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_restore(self):
        def read(name):
            return [json.loads(x) for x in (DATA/name).read_text(encoding='utf-8').splitlines()]
        recall = read('ma_original_traces.jsonl')
        past = read('history/045f72f87262faf5da8893382d59ce0682ecbf04.jsonl')
        last = read('history/9e1d9b104db6ce4f4a77a43f8f50b57023869886.jsonl')
        self.assertEqual(past[:7], recall[:7])
        merged = read('continuity.jsonl')
        self.assertEqual(merged[:10], recall)
        for original, row in zip([past[7], last[0]], merged[10:12], strict=True):
            raw = dict(row)
            raw['trace_id'] = raw['trace_id'].removeprefix('phase1-3/')
            raw['related_trace_ids'] = [x.removeprefix('phase1-3/') for x in raw['related_trace_ids']]
            self.assertEqual(original, raw)
        self.assertIn('phase1-3/ma-008', merged[11]['related_trace_ids'])
        store = start(self.root, seed_text=SEED)['store']
        self.assertEqual(len(store.traces()), len(merged))
        self.assertIsNone(store.traces()[7].one_off)
        self.assertEqual(start(self.root, seed_text=SEED)['sync']['added'], 0)

    def test_no_partial_write(self):
        for tail in ['{', json.dumps(dict(json.loads(SEED.splitlines()[0]), tags=[]))]:
            with self.assertRaises(StartupError):
                start(self.root, seed_text=SEED+tail)
            self.assertEqual(PureMemoryStore(self.root).traces(), [])

    def test_loss(self):
        start(self.root, seed_text=SEED)
        with self.assertRaises(StartupError):
            start(self.root, seed_text=SEED.splitlines()[0])

    def test_remote_first_load(self):
        with patch('startup.fetch_seed_text', return_value=SEED.splitlines()[0]):
            with self.assertRaises(StartupError):
                start(self.root)

    def test_unknown_and_view(self):
        store = start(self.root, seed_text='{"trace_id":"t","event":"a","source":"b"}')['store']
        self.assertIsNone(store.traces()[0].one_off)
        store.add_memory(memory_id='m', summary='s', source_trace_ids=['t'])
        self.assertEqual(store.startup_view(0)['unintegrated_trace_ids'], [])
        self.assertEqual(store.startup_view(0)['current_memories'], [])
