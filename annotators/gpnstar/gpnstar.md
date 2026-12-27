How unusual is a particular DNA substitution in its evolutionary context? GPN-Star-M uses a genomic language model trained on a **447-mammal alignment** to compare the alternate allele with the human reference. It can score a single-nucleotide substitution in an exon, intron or intergenic region without requiring a protein change.

## Choosing a score

| Column | How to read it |
| --- | --- |
| **Calibrated LLR** | The mutation-rate-calibrated log-likelihood ratio compares the alternate allele with the reference. Sort from lowest to highest to prioritize substitutions under stronger evolutionary constraint. |
| **Calibrated absolute LLR** | This score measures how large the effect is relative to neutral substitutions, regardless of direction. Positive values are above the neutral baseline and negative values are below it. Sort from highest to lowest to prioritize unusually large effects. |

The authors calibrate the two scores separately. Taking the absolute value of the first column will give incorrect results.

## One position, three possible substitutions

At GRCh38 **chr21:5010129**, the reference base is A. Each possible alternate allele has its own pair of scores.

| Change | Calibrated LLR | Calibrated absolute LLR |
| --- | ---: | ---: |
| A → C | 2.822 | −1.959 |
| A → G | 1.071 | −1.071 |
| A → T | 2.802 | −2.040 |

All three magnitudes fall below the neutral baseline. These scores describe evolutionary patterns. They do not establish whether a variant causes disease, alters splicing or affects a specific gene.

## Coverage

This module looks up precomputed scores locally for GRCh38 chromosomes 1–22, X and Y. It matches the chromosome, position, reference and alternate allele. Insertions, deletions, multi-base substitutions, mitochondrial variants, uncovered positions and reference mismatches return blank cells. A score of zero is a reported value.

## Model and data

- [Ye et al. Predicting genome-wide functional constraints with GPN-Star. Nature 659, 141–150 (2026).](https://doi.org/10.1038/s41586-026-11005-5)
- [Song Lab GPN-Star scores](https://huggingface.co/datasets/songlab/gpn-star-scores/tree/204d08a92bdf07117f5d869db667c45f9029ed48/data/gpn-star-hg38-m447-200m/llr) · Mammalian model gpn-star-hg38-m447-200m. This module uses the two calibrated allele-level fields from the original Parquet tables.
