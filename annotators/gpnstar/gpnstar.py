"""Offline GPN-Star-M lookup. No model or Parquet dependencies at runtime."""
import mmap
import struct
import sys
from pathlib import Path

from cravat import BaseAnnotator

BASES = "ACGT"
CHROMS = tuple(map(str, range(1, 23))) + ("X", "Y")
REVISION = "204d08a92bdf07117f5d869db667c45f9029ed48"
HEADER = struct.Struct("<8s4s40sQ")
MAGIC = b"GPNM4471"
PAIR = struct.Struct("<ff")
STRIDE = 1 + 3 * PAIR.size


def open_table(path, chrom):
    with path.open("rb") as handle:
        magic, label, revision, length = HEADER.unpack(handle.read(HEADER.size))
        if (magic != MAGIC or label.rstrip(b"\0").decode() != chrom
                or revision.decode() != REVISION or length < 1
                or handle.seek(0, 2) != HEADER.size + length * STRIDE):
            raise ValueError(f"Wrong or incomplete GPN-Star-M table: {path}")
        return mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ)


class CravatAnnotator(BaseAnnotator):
    def setup(self):
        self.tables = {}
        root = Path(self.data_dir)
        try:
            for chrom in CHROMS:
                path = root / f"chr{chrom}.gpn"
                if path.exists():
                    self.tables["chr" + chrom] = open_table(path, chrom)
            if not self.tables:
                raise FileNotFoundError(f"No GPN-Star-M tables found in {root}")
            self.supported_chroms = set(self.tables)
            if len(self.tables) < len(CHROMS) and getattr(self, "logger", None):
                self.logger.warning("Partial GPN-Star-M build. Available chromosomes: %s",
                                    ", ".join(self.tables))
        except Exception:
            self.cleanup()
            raise

    def annotate(self, input_data, secondary_data=None):
        table = self.tables.get(input_data["chrom"])
        ref, alt = input_data["ref_base"], input_data["alt_base"]
        if (table is None or not ref or not alt or len(ref) != 1 or len(alt) != 1
                or ref == alt or ref not in BASES or alt not in BASES):
            return None
        pos = int(input_data["pos"])
        offset = HEADER.size + (pos - 1) * STRIDE
        if pos < 1 or offset >= len(table):
            return None
        # Low nibble: reference index + 1. High nibble: ALT presence bits.
        flag = table[offset]
        r, a = BASES.index(ref), BASES.index(alt)
        if flag & 15 != r + 1 or not flag & (16 << a):
            return None
        slot = a - int(a > r)
        llr, magnitude = PAIR.unpack_from(table, offset + 1 + slot * PAIR.size)
        return {"llr": llr, "abs_llr": magnitude}

    def cleanup(self):
        for table in self.tables.values():
            table.close()
        self.tables.clear()


if __name__ == "__main__":
    CravatAnnotator(sys.argv).run()
