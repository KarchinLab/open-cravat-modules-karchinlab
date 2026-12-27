"""Compare every source score to its packed value and sample the OC runtime."""
import argparse
from pathlib import Path

import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq

from build import verify
from gpnstar import BASES, CHROMS, HEADER, STRIDE, CravatAnnotator


def check(chrom, source, data):
    verify(source, chrom)
    oc = CravatAnnotator.__new__(CravatAnnotator)
    oc.data_dir = str(data)
    oc.setup()
    try:
        table = oc.tables["chr" + chrom]
        records = np.frombuffer(table, dtype=np.uint8, offset=HEADER.size).reshape(-1, STRIDE)
        # Independent decode in A/C/G/T order, with the reference excluded.
        lookup = np.zeros(256, dtype=np.uint8)
        for flag in range(256):
            lookup[flag] = bin(flag >> 4).count("1")
        count = int(lookup[records[:, 0]].sum())
        packed = records[:, 1:].view("<f4").reshape(-1, 3, 2)
        total = tested = 0
        for batch in pq.ParquetFile(source).iter_batches(262144):
            pos = batch["pos"].to_numpy() - 1
            flags = records[pos, 0]
            ref = pc.utf8_length(batch["ref"]).to_numpy()
            if not np.all(ref == 1):
                raise ValueError("Malformed reference")
            # Compare nucleotide bytes independently of the builder's index_in.
            refs = batch["ref"].to_numpy(zero_copy_only=False).astype("S1")
            alts = batch["alt"].to_numpy(zero_copy_only=False).astype("S1")
            bases = np.array(list(BASES), dtype="S1")
            if not np.all((flags != 0) & (bases[(flags & 15) - 1] == refs)):
                raise ValueError("Reference mismatch")
            alt_indices = np.searchsorted(bases, alts)
            slots = np.array([[0,0,1,2],[0,0,1,2],[0,1,0,2],[0,1,2,0]])
            if not np.all((flags & (16 << alt_indices)) != 0):
                raise ValueError("Missing alternative")
            values = packed[pos, slots[(flags & 15) - 1, alt_indices]]
            for i, key in enumerate(("llr_calibrated", "abs_llr_calibrated")):
                if not np.array_equal(values[:, i], batch[key].to_numpy()):
                    raise ValueError(f"{key} mismatch after {total} alleles")
            for row in batch.slice(0, 3).to_pylist() + batch.slice(len(batch)-1).to_pylist():
                out = oc.annotate(dict(chrom="chr"+row["chrom"], pos=row["pos"],
                                       ref_base=row["ref"], alt_base=row["alt"]))
                if out != dict(llr=row["llr_calibrated"], abs_llr=row["abs_llr_calibrated"]):
                    raise ValueError(f"Runtime mismatch at {row['pos']}")
                tested += 1
            total += len(batch)
        if total != count:
            raise ValueError(f"Allele count mismatch: {count} vs {total}")
        print(f"chr{chrom}: both scores match for {total:,} alleles, {tested} runtime checks")
    finally:
        # Release NumPy views before unmapping.
        records = packed = None
        oc.cleanup()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chrom", choices=CHROMS)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    args = parser.parse_args()
    check(args.chrom, args.source / f"llr_chr{args.chrom}.parquet", args.out)
