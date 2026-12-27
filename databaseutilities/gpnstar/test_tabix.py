"""Local indexed lookups, including unsupported and missing alleles."""
from pathlib import Path
import sys
import tempfile
import unittest

import pysam

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "annotators/gpnstar"))
from gpnstar import CravatAnnotator


class IndexedTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        tsv = self.root / 'chr21.tsv'
        self.expected = {}
        with tsv.open('w') as f:
            for i, ref in enumerate('ACGT'):
                alts = 'TGCA'.replace(ref, '')
                pos = i + 1
                scores = []
                for j, alt in enumerate(alts):
                    x = i - j
                    y = -0.125 * (i + j)
                    scores.extend([x, y])
                    self.expected[pos, ref, alt] = {'llr': x, 'abs_llr': y}
                print('chr21', pos, ref, alts, *scores, sep='\t', file=f)
            print('chr21', 6, 'A', 'CCC', *([1] * 6), sep='\t', file=f)
            print('chr21', 7, 'G', 'ACT', *(['nan'] * 6), sep='\t', file=f)
        pysam.tabix_index(str(tsv), seq_col=0, start_col=1, end_col=1)
        self.oc = CravatAnnotator.__new__(CravatAnnotator)
        self.oc.data_dir = str(self.root)
        self.oc.setup()
        self.addCleanup(self.oc.cleanup)

    def query(self, pos, r, a, chrom='chr21'):
        return self.oc.annotate(dict(chrom=chrom, pos=pos, ref_base=r, alt_base=a))

    def test_all_substitutions(self):
        for key, expected in self.expected.items():
            self.assertEqual(self.query(*key), expected)

    def test_unscored(self):
        for args in [(0,'A','C'), (5,'A','T'), (1,'G','T'), (1,'A','A'),
                     (1,'A','N'), (1,'A','-'), (1,'-','C'), (1,'A','*'),
                     (1,'AA','CC'), (1,'A','T','chrM'), (1,'A','C','chr2')]:
            self.assertIsNone(self.query(*args))

    def test_corruption(self):
        for args in [(6,'A','C'), (7,'G','C')]:
            with self.assertRaises(ValueError):
                self.query(*args)

    def test_no_index(self):
        self.oc.cleanup()
        (self.root/'chr21.tsv.gz.tbi').rename(self.root/'hold')
        with self.assertRaises(FileNotFoundError):
            self.oc.setup()


if __name__ == '__main__':
    unittest.main()
