import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analysis import analyze


class ChurnTest(unittest.TestCase):
    def test_demo(self):
        with tempfile.TemporaryDirectory() as d:
            result = analyze(None, Path(d))
            self.assertEqual(sum(r['customers'] for r in result['contract_segments']), 3000)
            m = result['model_holdout'][0]
            self.assertEqual(sum(m[k] for k in ('true_positive','false_positive','true_negative','false_negative')), m['holdout'])
            self.assertTrue(0 <= m['precision'] <= 1)
            self.assertTrue((Path(d) / 'dashboard.html').exists())


if __name__ == '__main__':
    unittest.main()
