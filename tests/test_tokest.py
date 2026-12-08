import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from tokest.cli import main, render_text
from tokest.estimator import HeuristicV1, WordRatioV1, estimate_text, get_heuristic, scan


class EstimatorTest(unittest.TestCase):
    def test_heuristic_v1_rounds_up(self):
        self.assertEqual(HeuristicV1().estimate('abcde'), 2)

    def test_word_ratio_handles_empty_text(self):
        self.assertEqual(WordRatioV1().estimate('   '), 0)

    def test_unknown_model_raises(self):
        with self.assertRaises(ValueError):
            get_heuristic('missing')

    def test_estimate_text_counts(self):
        item = estimate_text('a.md', 'one two\nthree', HeuristicV1())
        self.assertEqual(item.words, 3)
        self.assertEqual(item.lines, 2)
        self.assertEqual(item.tokens, 4)

    def test_scan_excludes_and_skips_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.md').write_text('hello world', encoding='utf-8')
            (root / 'skip.md').write_text('nope', encoding='utf-8')
            (root / 'blob.bin').write_bytes(b'\xff\xfe')
            result = scan([root], exclude=['*skip.md'])
            self.assertEqual([item.path for item in result.files], [f'{root}/a.md'])
            self.assertEqual(result.skipped, [f'{root}/blob.bin'])
            self.assertGreater(result.total_tokens, 0)


class CliTest(unittest.TestCase):
    def run_cli(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(argv)
        return code, out.getvalue()

    def test_text_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'doc.md'
            path.write_text('alpha beta gamma', encoding='utf-8')
            code, out = self.run_cli([str(path)])
            self.assertEqual(code, 0)
            self.assertIn('TOTAL', out)
            self.assertIn('doc.md', out)

    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'doc.md'
            path.write_text('alpha beta gamma', encoding='utf-8')
            code, out = self.run_cli([str(path), '--json'])
            payload = json.loads(out)
            self.assertEqual(code, 0)
            self.assertEqual(payload['model'], 'heuristic-v1')
            self.assertEqual(len(payload['files']), 1)

    def test_min_tokens_hides_small_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            small = Path(tmp) / 'small.md'
            big = Path(tmp) / 'big.md'
            small.write_text('tiny', encoding='utf-8')
            big.write_text('x' * 500, encoding='utf-8')
            code, out = self.run_cli([str(small), str(big), '--min-tokens', '100'])
            self.assertEqual(code, 0)
            self.assertNotIn('small.md', out)
            self.assertIn('big.md', out)

    def test_json_reports_skipped_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'good.md').write_text('hello', encoding='utf-8')
            (root / 'bad.bin').write_bytes(b'\xff')
            code, out = self.run_cli([str(root), '--json'])
            payload = json.loads(out)
            self.assertEqual(code, 0)
            self.assertEqual(len(payload['skipped']), 1)

    def test_missing_path_exits_two(self):
        with self.assertRaises(SystemExit) as ctx:
            main(['/definitely/missing'])
        self.assertEqual(ctx.exception.code, 2)

    def test_render_text_lists_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = root / 'good.md'
            bad = root / 'bad.bin'
            good.write_text('hello', encoding='utf-8')
            bad.write_bytes(b'\xff')
            result = scan([root])
            text = render_text(result, 0)
            self.assertIn('skipped', text)
