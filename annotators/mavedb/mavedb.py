import json
import os
import sqlite3
import sys
from urllib.parse import quote

from cravat import BaseAnnotator


class CravatAnnotator(BaseAnnotator):
    def setup(self):
        path = os.path.join(self.data_dir, "mavedb.sqlite")
        if not os.path.isfile(path):
            raise FileNotFoundError("Build the combined MaveDB snapshot first: see README.md")
        self.snapshot = sqlite3.connect("file:" + path + "?mode=ro", uri=True)

    def annotate(self, input_data):
        chrom = str(input_data["chrom"]).removeprefix("chr")
        if chrom == "23":
            chrom = "X"
        elif chrom == "24":
            chrom = "Y"
        ref = str(input_data["ref_base"]).upper()
        alt = str(input_data["alt_base"]).upper()
        rows = self.snapshot.execute(
            "SELECT score_set_urn, variant_urn, title, gene, score, se, extra_scores "
            "FROM scores WHERE chrom=? AND pos=? AND ref=? AND alt=? "
            "ORDER BY score_set_urn, variant_urn",
            (chrom, int(input_data["pos"]), ref, alt),
        ).fetchall()
        matches = [
            {
                "match_type": "genomic",
                "score_set_urn": urn,
                "variant_urn": variant_urn,
                "title": title,
                "gene": gene,
                "score": score,
                "score_status": "scored" if score not in (None, "", "NA") else "unscored",
                "se": se,
                "extra_scores": json.loads(extra_scores),
                "score_set_url": "https://www.mavedb.org/score-sets/" + quote(urn, safe=""),
                "variant_url": "https://www.mavedb.org/score-sets/" + quote(urn, safe="") + "?variant=" + quote(variant_urn, safe=""),
            }
            for urn, variant_urn, title, gene, score, se, extra_scores in rows
        ]
        seen = {match["variant_urn"] for match in matches}
        mappings = input_data.get("all_mappings") or {}
        if isinstance(mappings, str):
            mappings = json.loads(mappings)
        protein_keys = {(entry[0], entry[1])
                        for entries in mappings.values() for entry in entries
                        if len(entry) >= 2 and entry[0] and entry[1]}
        for protein, change in sorted(protein_keys):
            protein_rows = self.snapshot.execute(
                "SELECT score_set_urn, variant_urn, title, gene, score, se, extra_scores "
                "FROM protein_scores WHERE uniprot=? AND pchange=? ORDER BY score_set_urn, variant_urn",
                (protein, change),
            )
            for urn, variant_urn, title, gene, score, se, extra_scores in protein_rows:
                if variant_urn in seen:
                    continue
                seen.add(variant_urn)
                matches.append({
                        "match_type": "protein", "protein": protein, "protein_change": change,
                        "score_set_urn": urn, "variant_urn": variant_urn, "title": title,
                        "gene": gene, "score": score, "se": se,
                        "score_status": "scored" if score not in (None, "", "NA") else "unscored",
                        "extra_scores": json.loads(extra_scores),
                        "score_set_url": "https://www.mavedb.org/score-sets/" + quote(urn, safe=""),
                        "variant_url": "https://www.mavedb.org/score-sets/" + quote(urn, safe="") + "?variant=" + quote(variant_urn, safe=""),
                })
        if not matches:
            return {}

        scored_count = sum(match["score_status"] == "scored" for match in matches)
        unscored_count = len(matches) - scored_count
        score_set_count = len({match["score_set_urn"] for match in matches})
        return {"score_set_count": score_set_count,
                "match_count": scored_count,
                "unscored_count": unscored_count,
                "matches": json.dumps(matches, separators=(",", ":"))}

    def cleanup(self):
        self.snapshot.close()


if __name__ == "__main__":
    annotator = CravatAnnotator(sys.argv)
    annotator.run()
