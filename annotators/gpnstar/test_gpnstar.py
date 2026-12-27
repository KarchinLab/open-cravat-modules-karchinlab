"""Synthetic, offline regression tests for the importer and annotator."""
import tempfile
import unittest
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from build import convert, verify, FIELDS
from gpnstar import BASES, CravatAnnotator, open_table


class TestGPNStar(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source.parquet"
        self.dest = self.root / "chr21.gpn"
        self.oc = CravatAnnotator.__new__(CravatAnnotator)
        self.oc.data_dir = str(self.root)

    def write(self, rows):
        table = pa.Table.from_pylist([dict(zip(FIELDS, r)) for r in rows])
        pq.write_table(table, self.source, row_group_size=2)
        convert(self.source, "21", self.dest)

    def lookup(self, pos, ref, alt, chrom="chr21"):
        return self.oc.annotate(dict(chrom=chrom, pos=pos, ref_base=ref, alt_base=alt))

    def test_substitutions(self):
        rows = [("21", 2*i+1, r, a, float(i-j), -0.125)
                for i, r in enumerate(BASES) for j, a in enumerate(BASES) if r != a]
        rows.append(("21", 10, "A", "C", 0.0, 0.0))
        self.write(rows[::-1])
        self.oc.setup()
        self.addCleanup(self.oc.cleanup)
        for _, p, r, a, x, y in rows:
            self.assertEqual(self.lookup(p, r, a), {"llr": x, "abs_llr": y})
        for p, r, a in [(2,"A","C"), (10,"A","G"), (1,"G","C"), (1,"A","N"),
                        (1,"A","A"), (1,"A","-"), (1,"A","AC"), (1,"AC","GT"),
                        (1,"A","*"), (0,"A","C"), (11,"A","C")]:
            self.assertIsNone(self.lookup(p, r, a))
        self.assertIsNone(self.lookup(1, "A", "C", "chr1"))

    def test_bad_source_preserves_output(self):
        row = ("21", 1, "C", "G", -1.0, 0.5)
        self.write([row])
        old = self.dest.read_bytes()
        for bad in [row, ("21",1,"T","A",0.,0.), ("22",1,"C","T",0.,0.),
                    ("21",0,"C","T",0.,0.), ("21",1,"N","G",0.,0.),
                    ("21",2,"A","T",float("nan"),0.)]:
            with self.assertRaises(ValueError):
                self.write([row, bad])
            self.assertEqual(old, self.dest.read_bytes())
        with self.assertRaises(ValueError):
            verify(self.source, "21")

    def test_wrong_table(self):
        self.write([("21", 1, "G", "A", -1., 1.)])
        with self.assertRaises(ValueError):
            open_table(self.dest, "22")
        self.dest.write_bytes(self.dest.read_bytes()[:-1])
        with self.assertRaises(ValueError):
            self.oc.setup()


if __name__ == "__main__":
    unittest.main()
