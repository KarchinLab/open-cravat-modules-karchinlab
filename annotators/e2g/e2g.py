import json
import sys

from cravat import BaseAnnotator


class CravatAnnotator(BaseAnnotator):
    def setup(self):
        if self.dbconn is None:
            raise FileNotFoundError("Build data/e2g.sqlite as described in e2g.md")
        self.spans = dict(self.dbconn.execute("SELECT chrom, length FROM spans"))

    def annotate(self, input_data):
        chrom = input_data["chrom"].removeprefix("chr")
        if chrom not in self.spans:
            return {}
        start = int(input_data["pos"]) - 1
        ref = input_data["ref_base"]
        end = start + (1 if ref in ("", "-") else len(ref))
        rows = self.dbconn.execute("""
            SELECT start, end, class, element_id FROM enhancers
            WHERE chrom=? AND start BETWEEN ? AND ? AND end>?
            ORDER BY start, end, class, element_id
        """, (chrom, start - self.spans[chrom] + 1, end - 1, start))
        keys = ("start0", "end0", "element_class", "enhancer_id")
        matches = [dict(zip(keys, row), chrom="chr" + chrom) for row in rows]
        if not matches:
            return {}
        classes = sorted({m["element_class"] for m in matches if m["element_class"]})
        return {"overlap_count": len(matches), "classes": ", ".join(classes),
                "matches": json.dumps(matches, separators=(",", ":"))}


if __name__ == "__main__":
    CravatAnnotator(sys.argv).run()
