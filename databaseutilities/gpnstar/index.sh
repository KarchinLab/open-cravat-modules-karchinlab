#!/usr/bin/env bash
# Input: a verified packed intermediate. Output: compressed data and its Tabix index.
set -euo pipefail
chrom=${1:?chromosome without chr prefix}
packed=${2:?directory with verified .gpn tables}
out=${3:?destination data directory}
root=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out"
name=chr$chrom.tsv.gz
if [[ -e $out/$name || -e $out/$name.tbi ]]; then
    echo "Refusing to replace an existing table or index" >&2
    exit 1
fi
temp=$(mktemp -d "$out"/build.XXXXXXXX)
mkfifo "$temp/stream"
sha256sum <"$temp/stream" > "$temp/before" &
reader=$!
"$root/to_tsv" "$chrom" "$packed/chr$chrom.gpn" | tee "$temp/stream" | bgzip -@ 2 -l 5 -c > "$temp/$name"
wait "$reader"
tabix -s 1 -b 2 -e 2 "$temp/$name"
test "$(tabix -l "$temp/$name")" = "chr$chrom"
bgzip -dc "$temp/$name" | sha256sum > "$temp/after"
cmp "$temp/before" "$temp/after"
mv "$temp/$name" "$temp/$name.tbi" "$out/"
unlink "$temp/stream"
unlink "$temp/before"
unlink "$temp/after"
rmdir "$temp"
