import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'recall.py'


def row(index, content='marker', kind='USER_INPUT', **fields):
    return dict(step_index=index, content=content, type=kind, **fields)


class RecallTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.log = Path(temp.name).resolve() / 'transcript_full.jsonl'

    def transcript(self, *rows):
        self.log.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')

    def cli(self, *args, reject=False):
        result = subprocess.run(
            [sys.executable, '-I', '-B', SCRIPT, '--transcript', self.log, *args],
            capture_output=True, text=True,
        )
        if reject:
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_sparse_catalog_in_file_order(self):
        self.transcript(*(row(i) for i in (9, 0, 5, 2)))
        for flags, expected in [
            ([], [9, 0, 5, 2]), (['--range=0-0'], [0]),
            (['--range=2-5'], [5, 2]), (['--range=5-'], [9, 5]),
            (['--range=-2'], [0, 2]), (['--range=5-999999999999'], [9, 5]),
            (['--range=3-4'], []), (['--range=10-'], []),
        ]:
            with self.subTest(flags=flags):
                result = self.cli('catalog', *flags)
                self.assertEqual([int(m['id'].split(':')[0]) for m in result['matches']], expected)
                self.assertIsNone(result['next'])
        self.assertIn('Unavailable', self.cli('search', 'marker', '--first-page', '--range=10-', reject=True))

    def test_invalid_ranges(self):
        self.transcript(row(0))
        for value in ('', '-', '5-2', 'a-2', '1-２', '-1-2', '1--2', '1', ' 1-'):
            with self.subTest(value=value):
                self.assertIn('--range', self.cli('catalog', '--range=' + value, reject=True))
        handle = self.cli('catalog')['matches'][0]['id']
        self.assertIn('--range', self.cli('page', handle, '--range=0-', reject=True))

    def test_pagination_counts_only_in_range_hits(self):
        self.transcript(row(0), row(1, 'other'), *(row(i) for i in range(2, 12)))
        args = ('search', 'MARKER', '--range=1-10')
        first = self.cli(*args)
        self.assertEqual(first['next'], 8)
        second = self.cli(*args, '--offset', str(first['next']))
        self.assertIsNone(second['next'])
        self.assertEqual([len(p['matches']) for p in (first, second)], [8, 1])
        hits = first['matches'] + second['matches']
        self.assertEqual([int(m['id'].split(':')[0]) for m in hits], list(range(2, 11)))
        self.assertIsNone(self.cli('search', 'marker', '--range=2-9')['next'])

    def test_first_page_continues_by_handle(self):
        self.transcript(row(0), row(7, '🌏 marker continues'), row(5, 'marker later'))
        first = self.cli('search', '--first-page', 'marker', '--range=5-', '--max-bytes', '6')
        self.assertEqual(first['id'], self.cli('catalog')['matches'][1]['id'])
        self.assertEqual((first['offset'], first['text'], first['next']), (2, 'marker', 8))
        rest = self.cli('page', first['id'], '--offset', str(first['next']))
        self.assertEqual(rest, {'text': ' continues', 'next': None})
        self.assertIn('Unavailable', self.cli('page', first['id'] + '0', reject=True))

    def test_visibility_uses_producer_outside_range(self):
        self.transcript(
            row(3, kind='PLANNER_RESPONSE', tool_calls=[{'name': 'read_file'}]),
            row(4, 'marker file', 'GENERIC', source='read_file'),
            row(4, 'marker duplicate'),
            row(5, kind='PLANNER_RESPONSE', tool_calls=[{'name': 'run_command'}]),
            row(6, kind='GENERIC', source='run_command'),
            row(7, kind='HIDDEN'),
        )
        hits = self.cli('search', 'marker', '--range=4-')['matches']
        self.assertEqual([m['preview'] for m in hits], ['marker file'])
