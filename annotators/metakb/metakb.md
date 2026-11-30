# VICC MetaKB

The VICC MetaKB annotator shows what CIViC and Molecular Oncology Almanac (MOAlmanac) report about a variant in a particular cancer. It uses a local snapshot of MetaKB Jr., the pediatric cancer resource from the Variant Interpretation for Cancer Consortium. A single variant can have several assertions about different diseases, therapies or outcomes. [Explore MetaKB Jr.](https://pediatric.metakb.org/)

## Reading a result

Select a variant in the OpenCRAVAT Results Viewer and open the **VICC MetaKB** widget. Each row is one assertion. Read the **Effect** and **Direction** together with the **Disease**. For a therapy assertion, these fields show the reported response, the cancer in which it was described, and whether the evidence supports that relationship. Follow **Sources** to inspect the underlying records.

| Variant column | What it shows |
| --- | --- |
| **Assertions** | Number of distinct matching MetaKB assertions. Each assertion is counted once, even when it matches in several ways. |
| **Top Rating** | Highest MetaKB star rating among the matched assertions. Each widget row shows its own rating. |
| **Therapeutic** | Therapies, reported responses and diseases from supporting assertions. |
| **Diagnostic** | Diseases and reported diagnostic relationships from supporting assertions. |
| **Prognostic** | Diseases and reported outcomes from supporting assertions. |
| **Assertions (JSON)** | All matching assertions, including their direction, evidence, match type and source records. |

A variant can have a positive assertion count and a blank summary column. Each summary includes only assertions in that category whose direction is `supports`. The widget includes every matched assertion.

## How variants match

The widget’s **Match** column identifies the most specific successful match in the following order.

1. **Genomic** matches the GRCh38 allele. For supported insertions and deletions in repeats, equivalent placements can describe the same allele.
2. **Transcript** matches a change on a specific transcript accession and version. The annotator uses verified genomic placements for edits that can be written in multiple ways.
3. **Protein** matches the mapped amino acid change. Different DNA variants can produce the same protein change.

## Snapshot coverage

The November 20, 2026 snapshot contains 2,734 assertions. The annotator indexes all 2,551 that specify an allele. Of these, 2,456 have a tested matching route with the OpenCRAVAT hg38 mapper, and 95 require an input mapping with the exact RefSeq transcript accession and version. The other 183 assertions describe a gene-level finding without specifying an allele. A blank result means the input had no match in this snapshot.

## Citation

Wagner AH et al. *A harmonized meta-knowledgebase of clinical interpretations of somatic genomic variants in cancer*. Nature Genetics 52, 448–457 (2020). [Read the VICC publication](https://doi.org/10.1038/s41588-020-0603-8).
