# MaveDB functional assay scores

MaveDB collects measurements from multiplexed assays of variant effect. This annotator reports scores from **published human score sets** for GRCh38 variants. It uses a local snapshot of MaveDB data; results reflect the snapshot date shown in the module's data source field.

## What the results mean

**Scored Results** and **Unscored Results** count matching variant records, while **Score Sets** counts distinct score sets. Multiple records can come from one score set. When there are no matches, the MaveDB columns are blank.

**Assay Results (JSON)** contains one object per result. Select a variant in the OpenCRAVAT Results Viewer to see those results in the **MaveDB** widget, with one row per match. The table includes the score-set title, gene, match type, primary score, score status, standard error (SE), additional scores, and links to the score set and variant record.

The `match_type` field explains how the score was found:

| Match type | Meaning |
| --- | --- |
| `genomic` | Exact GRCh38 allele match using chromosome, position, reference, and alternate sequence. |
| `protein` | Match to an OpenCRAVAT-mapped protein change using the same UniProt accession and HGVS protein change. Different DNA changes can produce the same protein change. |

MaveDB scores are **assay specific**. A high or low score does not have a universal interpretation across score sets. The annotator does not average scores, report a cross-assay range, or infer agreement. Read the linked score-set methods, controls, and any calibration before interpreting a result. A missing score value means the variant was recorded but no score was calculated.

## Coverage and limitations

The snapshot includes published score sets with human targets and an unambiguous mapped genomic allele or protein target. Protein matches require an OpenCRAVAT transcript mapping and a UniProt ID. Variants that MaveDB could not map, multi-allele haplotypes, and protein score sets without a single UniProt target are not indexed. A blank result does **not** show that a variant was experimentally neutral or absent from MaveDB. One score set in this snapshot (`urn:mavedb:00000053-a-1`) reports a mapping failure in MaveDB and has no genomic records here.

Each score set retains its source license. The bundled `data/license_manifest.tsv` lists its accession, title, license, and MaveDB page.

## Source and citation

- [MaveDB](https://www.mavedb.org/)
- [MaveDB API and data access](https://mavedb.org/docs/mavedb/programmatic-access/api-quickstart.html)
- Rubin AF et al. [MaveDB 2024: a curated community database with over seven million variant effects from multiplexed functional assays](https://doi.org/10.1186/s13059-025-03476-y). *Genome Biology*. 2025;26:13.
