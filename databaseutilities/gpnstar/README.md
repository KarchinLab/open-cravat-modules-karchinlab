# GPN-Star-M data build

For an existing build, place the annotator and widget under the OpenCRAVAT modules root in `annotators/gpnstar` and `webviewerwidgets/wggpnstar`. The annotator needs its 24 matching pairs of `data/chr*.tsv.gz` and `.tbi` files, OpenCRAVAT and pytabix. Keep these developer tools outside the module directory. The widget reads the two annotator fields and makes no external calls.

## Reproducing one chromosome

On little-endian Linux, use Python 3.10+, OpenCRAVAT, pytabix, NumPy, PyArrow, curl, GNU coreutils, a C++17 compiler with floating-point to_chars and HTSlib bgzip and tabix. The synthetic indexed tests additionally use pysam. Run in this directory with a fresh destination.

```bash
export CACHE=/path/to/source
export WORK=/path/to/intermediate
export MODULE=/path/to/modules/annotators/gpnstar
g++ -O3 -std=c++17 to_tsv.cpp -o to_tsv
python build.py --download --source "$CACHE" --out "$WORK" 21
python verify_shard.py --source "$CACHE" --out "$WORK" 21
bash index.sh 21 "$WORK" "$MODULE/data"
python verify_tabix.py --module "$MODULE" --source "$CACHE" 21
python test_gpnstar.py
python test_tabix.py
```

Repeat the build, verification and indexing steps for chromosomes 1 through 22, X and Y. A single chromosome is useful only for testing. Never release an incomplete set. Run `oc util test -m gpnstar` in a separate working directory with the intended modules root selected.

## Data format

The pinned SHA-256 values in sha256.json identify the mammalian model's [source shards](https://huggingface.co/datasets/songlab/gpn-star-scores/tree/204d08a92bdf07117f5d869db667c45f9029ed48/data/gpn-star-hg38-m447-200m/llr). The packed files used for validation are temporary intermediates. The OpenCRAVAT module reads only BGZF and Tabix.

Each tab-delimited row contains UCSC chromosome, one-based position, REF, the three alternative bases in order, then three pairs of calibrated LLR and calibrated absolute LLR in that same order. Both scores are supplied by the authors. The converter requires complete ALT triplets. It emits the shortest decimal that round-trips to the source Float32. The importer validates the upstream checksums, the intermediate verifier compares both fields for every source allele, and the indexer requires an identical TSV digest after decompression. The final test compares indexed queries with the upstream data, including first and last row groups. Scores are not clinical classifications.
