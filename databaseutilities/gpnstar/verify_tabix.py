"""Verify installed OC Tabix results directly against pinned upstream Parquet."""
import argparse
from pathlib import Path
import struct
import sys

import pyarrow.parquet as pq

from build import verify


def check(root, source, chromosomes):
    sys.path.insert(0, str(root.resolve()))
    from gpnstar import CravatAnnotator
    oc = CravatAnnotator.__new__(CravatAnnotator)
    oc.data_dir = str(root / 'data')
    oc.setup()
    checked = 0
    try:
        for chrom in chromosomes:
            name = 'chr' + chrom
            path = source / ('llr_' + name + '.parquet')
            verify(path, chrom)
            f = pq.ParquetFile(path)
            assert name in oc.supported_chroms, name
            n = 0
            # Check both ends and alternate-allele runs across each chromosome.
            for group in sorted({i * (f.num_row_groups - 1) // 6 for i in range(7)}):
                rows = f.read_row_group(group)
                for start in (0, len(rows)//2, len(rows)-6):
                    for row in rows.slice(max(0, start), 6).to_pylist():
                        query = dict(chrom=name, pos=row['pos'], ref_base=row['ref'],
                                     alt_base=row['alt'])
                        assert row['chrom'] == chrom
                        data = oc.annotate(query)
                        # The source stores binary32. The TSV uses round-trip decimals.
                        assert data and struct.pack('<ff', data['llr'], data['abs_llr']) == struct.pack(
                            '<ff', row['llr_calibrated'], row['abs_llr_calibrated']), query
                        assert oc.annotate(dict(query, alt_base='-')) is None
                        assert oc.annotate(dict(query, ref_base=row['alt'], alt_base=row['ref'])) is None
                        n += 1
            checked += n
            print(name, f.metadata.num_rows, n, 'OK', flush=True)
        print(checked, 'exact score pairs plus', 2*checked, 'negative controls')
    finally:
        oc.cleanup()


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--module', type=Path, required=True)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('chrom', nargs='+')
    args = parser.parse_args()
    check(args.module, args.source, args.chrom)
