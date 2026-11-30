# E2G Enhancers

E2G Enhancers annotates human GRCh38 variants that overlap candidate regulatory
elements from Stanford's Enhancer2Gene portal. Use it to find variants that fall
in cataloged regulatory regions and to retrieve the source enhancer IDs for
follow-up in the portal. The dataset includes promoter, genic, and intergenic
elements. [Stanford Enhancer2Gene downloads](https://e2g.stanford.edu/downloads)

## Reading the results

| OpenCRAVAT column | What it shows |
| --- | --- |
| **Overlapping Enhancers** | Number of overlapping records in the Enhancers dataset. |
| **Element Classes** | Distinct source classes among the overlapping records. |
| **Enhancer Records (JSON)** | One object per overlapping record, with chromosome, zero-based start, exclusive end, source element class, and enhancer ID. |

Blank columns indicate that the variant has no overlapping record in this
snapshot. The lookup uses the reference span of substitutions and deletions.
For insertions, it checks the position reported by OpenCRAVAT. An overlap
identifies a candidate regulatory region. Evidence for target genes and scores
is available separately from the portal's Enhancer–Gene Predictions dataset.
[Stanford Enhancer2Gene portal](https://e2g.stanford.edu/)

## Data source

The June 15, 2026 export of `gs://e2g/enhancers.parquet` contains **59,808,958**
records. The index uses zero-based, half-open intervals, consistent with the
500-base reference interval on chromosome 5. The Parquet schema documents
GRCh38 positions and leaves the interval convention unspecified.
[Reference variant in the E2G portal](https://e2g.stanford.edu/variant/5_94621883_T_TAC)

