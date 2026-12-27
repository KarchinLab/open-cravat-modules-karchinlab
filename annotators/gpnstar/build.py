"""Build one validated chromosome at a time, keeping partial files out of OC."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from gpnstar import BASES, CHROMS, HEADER, MAGIC, REVISION, STRIDE

ROOT = Path(__file__).resolve().parent
URL = ("https://huggingface.co/datasets/songlab/gpn-star-scores/resolve/"
       f"{REVISION}/data/gpn-star-hg38-m447-200m/llr/")
HASHES = json.loads((ROOT / "sha256.json").read_text())
FIELDS = ["chrom", "pos", "ref", "alt", "llr_calibrated", "abs_llr_calibrated"]
BASE_ARRAY = pa.array(list(BASES))
RECORD = np.dtype([("flag", "u1"), ("scores", "<f4", (3, 2))])
assert RECORD.itemsize == STRIDE


def verify(path, chrom):
    sha = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 << 20), b""):
            sha.update(block)
    if sha.hexdigest() != HASHES[chrom]:
        raise ValueError(f"Source SHA-256 mismatch: {path}")


def convert(source, chrom, destination):
    parquet = pq.ParquetFile(source)
    for name in FIELDS:
        if name not in parquet.schema_arrow.names:
            raise ValueError(f"Missing column {name}")
    col = parquet.schema_arrow.names.index("pos")
    meta = parquet.metadata
    length = max(meta.row_group(i).column(col).statistics.max for i in range(meta.num_row_groups))
    if not isinstance(length, int) or not 1 <= length <= 250_000_000:
        raise ValueError("Invalid hg38 position range")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as temp:
        tmp = Path(temp.name)
    try:
        with tmp.open("wb") as handle:
            handle.write(HEADER.pack(MAGIC, chrom.encode(), REVISION.encode(), length))
            handle.truncate(HEADER.size + STRIDE * length)
        records = np.memmap(tmp, dtype=RECORD, offset=HEADER.size, mode="r+")
        for batch in parquet.iter_batches(393216, columns=FIELDS):
            if any(c.null_count for c in batch.columns):
                raise ValueError("Null value in source")
            if not pc.all(pc.equal(batch["chrom"], chrom)).as_py():
                raise ValueError("Chromosome mismatch")
            pos = batch["pos"].to_numpy() - 1
            if pos.dtype.kind != "i" or pos.min() < 0 or pos.max() >= length:
                raise ValueError("Invalid position")
            ref, alt = [pc.index_in(batch[k], value_set=BASE_ARRAY).fill_null(-1).to_numpy()
                        for k in ("ref", "alt")]
            if np.any((ref < 0) | (alt < 0) | (ref == alt)):
                raise ValueError("Invalid substitution")
            scores = np.column_stack([batch[k].to_numpy() for k in FIELDS[-2:]])
            if not np.isfinite(scores).all():
                raise ValueError("Non-finite score")
            for a in range(4):
                mask = alt == a
                p, r = pos[mask], ref[mask]
                if not len(p):
                    continue
                flags = records["flag"][p]
                bit = 16 << a
                if (len(np.unique(p)) != len(p) or np.any(flags & bit)
                        or np.any((flags != 0) & ((flags & 15) != r + 1))):
                    raise ValueError("Duplicate ALT or inconsistent reference")
                records["scores"][p, a - (a > r).astype(int)] = scores[mask]
                records["flag"][p] = flags | bit | (r + 1)
        records.flush()
        del records
        os.replace(tmp, destination)
    finally:
        tmp.unlink(missing_ok=True)
    print(f"chr{chrom}: {meta.num_rows:,} alleles -> {destination}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chrom", nargs="+", choices=(*CHROMS, "all"))
    parser.add_argument("--source", type=Path, required=True, help="Parquet cache directory")
    parser.add_argument("--out", type=Path, default=ROOT / "data")
    parser.add_argument("--download", action="store_true", help="Fetch missing public shards")
    args = parser.parse_args()
    for chrom in CHROMS if "all" in args.chrom else args.chrom:
        path = args.source / f"llr_chr{chrom}.parquet"
        if not path.exists() and args.download:
            path.parent.mkdir(parents=True, exist_ok=True)
            part = path.with_suffix(".part")
            subprocess.run(["curl", "-fLsS", "--retry", "3", "-C", "-", URL + path.name,
                            "-o", str(part)], check=True)
            verify(part, chrom)
            part.replace(path)
        else:
            verify(path, chrom)
        convert(path, chrom, args.out / f"chr{chrom}.gpn")
