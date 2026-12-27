"""Allele-specific, calibrated GPN-Star-M scores for GRCh38 SNVs."""
import math
from pathlib import Path
import sys

from cravat import BaseAnnotator
import tabix


CHROMS = tuple("chr" + c for c in [*map(str, range(1, 23)), "X", "Y"])
BASES = frozenset("ACGT")


class CravatAnnotator(BaseAnnotator):
    def setup(self):
        self.archives = {}
        for chrom in CHROMS:
            path = Path(self.data_dir) / (chrom + ".tsv.gz")
            index = Path(str(path) + ".tbi")
            if not path.exists() and not index.exists():
                continue
            for item in (path, index):
                if not item.is_file() or not item.stat().st_size:
                    raise FileNotFoundError(f"Missing or empty GPN-Star-M file: {item}")
            self.archives[chrom] = tabix.open(str(path))
        if not self.archives:
            raise FileNotFoundError(f"No GPN-Star-M data in {self.data_dir}")
        self.supported_chroms = set(self.archives)
        if len(self.archives) != len(CHROMS) and getattr(self, "logger", None):
            self.logger.warning("Partial GPN-Star-M installation. Available: %s",
                                ", ".join(self.archives))

    def annotate(self, input_data, secondary_data=None):
        chrom, pos = input_data["chrom"], int(input_data["pos"])
        ref, alt = input_data["ref_base"], input_data["alt_base"]
        archive = self.archives.get(chrom)
        if (archive is None or not 1 <= pos <= 248956422 or ref == alt
                or ref not in BASES or alt not in BASES):
            return None
        # Tabix queries use zero-based half-open intervals. Rows use 1-based POS.
        for row in archive.query(chrom, pos - 1, pos):
            if row[0] != chrom or int(row[1]) != pos or row[2] != ref:
                continue
            if len(row) != 10 or len(row[3]) != 3 or set(row[3]) != BASES - {ref}:
                raise ValueError(f"Malformed allele record at {chrom}:{pos}")
            # The three alternate alleles determine the order of the score pairs.
            start = 4 + 2 * row[3].index(alt)
            llr, magnitude = map(float, row[start:start + 2])
            if not (math.isfinite(llr) and math.isfinite(magnitude)):
                raise ValueError(f"Non-finite GPN-Star-M score at {chrom}:{pos}")
            return {"llr": llr, "abs_llr": magnitude}
        return None

    def cleanup(self):
        self.archives.clear()


if __name__ == "__main__":
    CravatAnnotator(sys.argv).run()
