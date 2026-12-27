# GPN-Star-M

This OpenCRAVAT annotator looks up two allele-specific scores for single-nucleotide substitutions on GRCh38. It uses the GPN-Star model trained on a 447-mammal alignment (`gpn-star-hg38-m447-200m`). Coding, intronic and intergenic substitutions use the same lookup. No model inference or network requests are needed when annotating.

## Reading the results

| Column | Interpretation |
| --- | --- |
| Calibrated LLR | Mutation-rate-calibrated log-likelihood ratio for the alternate allele versus the reference. More negative values suggest stronger evolutionary constraint. |
| Calibrated absolute LLR | Independently calibrated effect magnitude. Positive scores suggest larger effects than neutral substitutions and negative scores suggest smaller effects. |

For example, the reference at hg38 chr21 position 5010129 is A. Changing it to C gives a signed score of about 2.822 and a calibrated magnitude of about −1.959. Changing it to G gives 1.071 and −1.071. Taking the absolute value of the first column would lose information.

Neither score estimates a person's probability of disease. Neither supplies a diagnosis or a pathogenicity threshold. Use evidence for the allele, disease and inheritance pattern when interpreting a result.

The lookup requires an exact chromosome, one-based position, reference and alternate allele match on the forward strand. A blank means no matching score. Examples include an uncovered site, a different reference base, an indel, a multi-base change or an unavailable chromosome. A numeric zero is retained. A full build covers the supplied sites on chr1–22, X and Y. There is no mitochondrial table.

## Building the local data

Use Python 3.10 or later with OpenCRAVAT, NumPy and PyArrow in the same environment. Run the commands from this directory. Use an external cache for Parquet sources. Only the generated data directory and the gpnstar Python, YAML and Markdown files are needed for annotation.

```sh
python build.py --source /path/to/cache --download 21
python verify_shard.py --source /path/to/cache 21
python -m unittest -v test_gpnstar
```

The chromosome 21 build is for testing. The module logs a warning for partial installations. Verify the installed chromosome set before interpreting missing scores. To prepare all chromosomes, allow about 59 GB for source files and 77 GB for output, plus temporary space when replacing a chromosome. Run one builder at a time with curl on the path.

```sh
python build.py --source /path/to/cache --download all
for chrom in {1..22} X Y; do
  python verify_shard.py --source /path/to/cache "$chrom" || exit 1
done
```

Omit `--download` to require local source files. To resume a build, list only the remaining chromosomes. Each source must match the pinned SHA-256 in sha256.json. The builder checks the coordinates, chromosome, nucleotide identities, duplicate alleles and finite scores before replacing a table. The verifier independently decodes every score pair and exercises the runtime on samples from across each shard. The synthetic tests require no downloads. With chr21 built and this module visible to OpenCRAVAT, run `oc util test -m gpnstar` to exercise the full pipeline. Use a separate modules directory for development.

## File format and provenance

The GPNM4471 header stores a format identifier, chromosome, source revision and last position. Each 25-byte record holds the reference and ALT presence flags plus three pairs of little-endian Float32 values in A, C, G, T order with the reference omitted. Positions without scores have zero flags. The annotator memory-maps the files read-only. Missing sites do not require a numeric sentinel.

- [GPN-Star paper](https://doi.org/10.1038/s41586-026-11005-5), Nature (2026).
- [Song Lab canonical Parquet release](https://huggingface.co/datasets/songlab/gpn-star-scores/tree/204d08a92bdf07117f5d869db667c45f9029ed48/data/gpn-star-hg38-m447-200m/llr). The dataset card lists Apache-2.0. Retain the source attribution and applicable license notices with any data distribution.
- Source fields are chrom, pos, ref, alt, llr_calibrated and abs_llr_calibrated. The builder preserves source precision and score direction. It does not use rounded browser tracks.
