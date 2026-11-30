"""Sequence-checked in-frame protein changes on an identified reference isoform."""
import re

AA = dict(zip("ACDEFGHIKLMNPQRSTVWY",
              "Ala Cys Asp Glu Phe Gly His Ile Lys Leu Met Asn Pro Gln Arg Ser Thr Val Trp Tyr".split()))
ONE = {label: aa for aa, label in AA.items()}
CHANGE = re.compile(r"p\.([A-Z][a-z]{2})([1-9][0-9]*)(?:_([A-Z][a-z]{2})([1-9][0-9]*))?"
                    r"(delins|del|ins|dup)((?:[A-Z][a-z]{2})*)")


def alternate_protein(sequence, change):
    """Apply HGVS after checking the residue labels and insertion boundaries."""
    m = CHANGE.fullmatch(change)
    if not m:
        return None
    first, last = int(m[2]), int(m[4] or m[2])
    if (not 1 <= first <= last <= len(sequence) or ONE.get(m[1]) != sequence[first - 1]
            or (m[3] and (first == last or ONE.get(m[3]) != sequence[last - 1]))):
        return None
    op, residues = m[5], m[6]
    if bool(residues) != (op in ("ins", "delins")):
        return None
    try:
        inserted = "".join(ONE[residues[i:i+3]] for i in range(0, len(residues), 3))
    except KeyError:
        return None
    if op == "ins":
        if last != first + 1:
            return None
        return sequence[:first] + inserted + sequence[first:]
    if op == "dup":
        return sequence[:last] + sequence[first-1:last] + sequence[last:]
    return sequence[:first-1] + inserted + sequence[last:]
