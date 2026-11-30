import json
import os
import re
import sqlite3
import sys

from protein_edits import alternate_protein

from cravat import BaseAnnotator, get_wgs_reader

PREDICATES = {
    "predictsSensitivityTo": "sensitivity",
    "predictsResistanceTo": "resistance",
    "associatedWithBetterOutcomeFor": "better outcome",
    "associatedWithWorseOutcomeFor": "worse outcome",
    "isDiagnosticInclusionCriterionFor": "inclusion",
    "isDiagnosticExclusionCriterionFor": "exclusion",
}


class CravatAnnotator(BaseAnnotator):
    def setup(self):
        path = os.path.join(self.data_dir, "metakb.sqlite")
        if not os.path.isfile(path):
            raise FileNotFoundError("Build the MetaKB snapshot first: see README.md")
        self.snapshot = sqlite3.connect("file:" + path + "?mode=ro", uri=True)

        self.has_transcript_keys = self.snapshot.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='transcript_keys'"
        ).fetchone() is not None

        self.has_deletion_placements = self.snapshot.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='deletion_placements'"
        ).fetchone() is not None

        self.has_duplications = self.snapshot.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='duplication_placements'"
        ).fetchone() is not None

        self.has_edit_placements = self.snapshot.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='edit_placements'"
        ).fetchone() is not None

        self.protein_references = {}
        if self.snapshot.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='protein_edits'").fetchone():
            for gene, acc, digest, seq in self.snapshot.execute(
                    "SELECT gene,accession,digest,sequence FROM protein_accessions JOIN protein_sequences USING(digest)"):
                self.protein_references[gene, acc] = (digest, seq)

    def annotate(self, input_data):
        chrom = str(input_data["chrom"]).removeprefix("chr")
        ref = str(input_data["ref_base"]).upper()
        alt = str(input_data["alt_base"]).upper()
        reflen = 0 if ref == "-" else len(ref)
        matched = {}
        for (sid,) in self.snapshot.execute(
                "SELECT assertion_id FROM genomic_keys WHERE chrom=? AND pos=? AND alt=? "
                "AND reflen=? AND (ref='' OR ref=?)",
                (chrom, int(input_data["pos"]), alt, reflen, ref)):
            matched.setdefault(sid, {"genomic"})

        mappings = input_data.get("all_mappings") or {}
        if isinstance(mappings, str):
            mappings = json.loads(mappings)
        protein_keys = {(gene, entry[1]) for gene, entries in mappings.items()
                        for entry in entries if len(entry) >= 2 and entry[1]}
        for gene, change in sorted(protein_keys):
            for (sid,) in self.snapshot.execute(
                    "SELECT assertion_id FROM protein_keys WHERE gene=? AND pchange=?", (gene, change)):
                matched.setdefault(sid, set()).add("protein")
        if self.protein_references:
            consequences = {(gene, entry[3], entry[1]) for gene, entries in mappings.items()
                            for entry in entries if len(entry) >= 4 and entry[3] and entry[1]}
            if input_data.get("hugo") and input_data.get("transcript") and input_data.get("achange"):
                consequences.add((input_data["hugo"], input_data["transcript"], input_data["achange"]))
            for gene, accession, change in consequences:
                reference = self.protein_references.get((gene, accession))
                if reference is None:
                    continue
                digest, sequence = reference
                alt_protein = alternate_protein(sequence, change)
                if alt_protein is not None:
                    for (sid,) in self.snapshot.execute(
                            "SELECT assertion_id FROM protein_edits WHERE digest=? AND alternate=?", (digest, alt_protein)):
                        matched.setdefault(sid, set()).add("protein")
        is_snv = len(ref) == len(alt) == 1 and ref in "ACGT" and alt in "ACGT" and ref != alt
        is_deletion = alt == "-" and re.fullmatch(r"[ACGT]+", ref) is not None
        is_insertion = ref == "-" and re.fullmatch(r"[ACGT]+", alt) is not None
        if self.has_transcript_keys:
            tx_keys = {(entry[3], entry[4]) for entries in mappings.values() for entry in entries
                       if len(entry) >= 5 and entry[3] and entry[4]}
            if input_data.get("transcript") and input_data.get("cchange"):
                tx_keys.add((input_data["transcript"], input_data["cchange"]))
            if self.has_edit_placements:
                accessions = {tx for tx, _ in tx_keys}
                for sid, accession in self.snapshot.execute(
                        "SELECT p.assertion_id,t.accession FROM edit_placements p JOIN transcript_keys t "
                        "ON t.assertion_id=p.assertion_id WHERE p.chrom=? AND p.pos=? AND p.ref=? AND p.alt=?",
                        (chrom, int(input_data["pos"]), ref, alt)):
                    if accession in accessions:
                        matched.setdefault(sid, set()).add("transcript")
            complement = str.maketrans("ACGT", "TGCA")
            alleles = (f"{ref}>{alt}", f"{ref}>{alt}".translate(complement))
            for accession, change in tx_keys:
                if is_insertion:
                    if not self.has_duplications:
                        continue
                    if not re.fullmatch(r"c\.(?:[1-9][0-9]*(?:_[1-9][0-9]*)?dup|[1-9][0-9]*_[1-9][0-9]*ins[ACGT]+)", change):
                        continue
                    pos = int(input_data["pos"])
                    hits = self.snapshot.execute(
                        "SELECT t.assertion_id FROM duplication_placements p JOIN transcript_keys t "
                        "ON p.assertion_id=t.assertion_id WHERE t.accession=? AND p.chrom=? AND p.pos=? AND p.alt=?",
                        (accession, chrom, pos, alt))
                    for (sid,) in hits:
                        matched.setdefault(sid, set()).add("transcript")
                    direct = self.snapshot.execute(
                        "SELECT t.assertion_id FROM transcript_keys t JOIN direct_duplications d "
                        "ON d.assertion_id=t.assertion_id WHERE t.accession=? AND t.cchange=? AND d.motif IN (?,?)",
                        (accession, change, alt, alt.translate(complement)[::-1])).fetchall()
                    if direct and self.is_adjacent_copy(chrom, pos, alt):
                        for (sid,) in direct:
                            matched.setdefault(sid, set()).add("transcript")
                    continue
                if is_deletion:
                    deletion = re.fullmatch(r"c\.([1-9][0-9]*)(?:_([1-9][0-9]*))?del", change)
                    if not deletion or int(deletion[2] or deletion[1]) - int(deletion[1]) + 1 != reflen:
                        continue
                elif not is_snv or not change.endswith(alleles):
                    continue
                if is_deletion and self.has_deletion_placements:
                    # The mapper can give equivalent repeat placements different
                    # coding coordinates. Require the version and verified allele.
                    hits = self.snapshot.execute(
                        "SELECT t.assertion_id FROM deletion_placements p JOIN transcript_keys t "
                        "ON p.assertion_id=t.assertion_id WHERE t.accession=? AND p.chrom=? AND p.pos=? AND p.ref=? "
                        "UNION ALL SELECT t.assertion_id FROM transcript_keys t WHERE t.accession=? AND t.cchange=? "
                        "AND NOT EXISTS (SELECT 1 FROM deletion_placements p WHERE p.assertion_id=t.assertion_id)",
                        (accession, chrom, int(input_data["pos"]), ref, accession, change))
                elif self.has_edit_placements:
                    # Positioned edits were already tested against the exact genomic allele above.
                    hits = self.snapshot.execute(
                        "SELECT t.assertion_id FROM transcript_keys t WHERE accession=? AND cchange=? "
                        "AND NOT EXISTS (SELECT 1 FROM edit_placements p WHERE p.assertion_id=t.assertion_id)",
                        (accession, change))
                else:
                    hits = self.snapshot.execute(
                        "SELECT assertion_id FROM transcript_keys WHERE accession=? AND cchange=?", (accession, change))
                for (sid,) in hits:
                    matched.setdefault(sid, set()).add("transcript")
        if not matched:
            return {}

        records = []
        for sid, how in matched.items():
            (record,) = self.snapshot.execute("SELECT record FROM assertions WHERE id=?", (sid,)).fetchone()
            record = json.loads(record)
            record["match_type"] = next(kind for kind in ("genomic", "transcript", "protein") if kind in how)
            records.append(record)
        records.sort(key=lambda r: (-(r["stars"] or 0), r["category"], r["disease"] or "", r["therapy"] or ""))

        def collect(category, label):
            items = []
            for r in records:
                if r["category"] != category or r["direction"] != "supports":
                    continue
                text = label(r)
                if text and text not in items:
                    items.append(text)
            return "; ".join(items) or None

        def therapy(r):
            return f"{r['therapy']} ({PREDICATES.get(r['predicate'], r['predicate'])}, {r['disease']})"

        def disease(r):
            return f"{r['disease']} ({PREDICATES.get(r['predicate'], r['predicate'])})"

        stars = [r["stars"] for r in records if r["stars"] is not None]
        return {
            "assertion_count": len(records),
            "max_stars": max(stars) if stars else None,
            "therapeutic": collect("therapeutic", therapy),
            "diagnostic": collect("diagnostic", disease),
            "prognostic": collect("prognostic", disease),
            "assertions": json.dumps(records, separators=(",", ":")),
        }

    def is_adjacent_copy(self, chrom, pos, inserted):
        if getattr(self, "hg38", None) is None:
            self.hg38 = get_wgs_reader("hg38")
        if self.hg38 is None:
            return False
        sequence = self.hg38["chr" + chrom]
        boundary = pos - 1
        size = len(inserted)
        if not 0 <= boundary <= len(sequence):
            return False
        return (sequence[max(0, boundary - size):boundary].upper() == inserted
                or sequence[boundary:boundary + size].upper() == inserted)


    def cleanup(self):
        self.snapshot.close()


if __name__ == "__main__":
    annotator = CravatAnnotator(sys.argv)
    annotator.run()
